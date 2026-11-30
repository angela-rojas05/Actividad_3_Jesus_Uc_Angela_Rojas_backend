import hashlib
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional

import strawberry

from graphql import GraphQLError
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from strawberry.schema.config import StrawberryConfig

from app.database import SessionLocal
from app.models import (
    Company,
    CompanyUser,
    CompanyUserRoleModel,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    User,
)
from app.financial_models import (
    Account,
    AccountConcept,
    Concept,
    IdempotencyKey,
    Transaction,
    utcnow as financial_utcnow,
)
from app.access import leer_actor, validar_acceso
from app.balances import MONEDA, calcular_balances
from app.series import CuentaNoDisponible, serie_de_cuenta, serie_de_empresa
from app.role_config import (
    PermissionResource,
    SetRolePermissionsInput,
    aplicar_plan,
    calcular_plan,
    listar_catalogo,
    validar_propuesta,
)
from app.security import (
    crear_token,
    hash_password,
    verify_password,
)


email_adapter = TypeAdapter(EmailStr)


# =========================================================
# VALIDACIONES
# =========================================================

def normalize_email(value: str) -> str:
    try:
        email = email_adapter.validate_python(value)
        return str(email).lower()

    except ValidationError as exc:
        raise GraphQLError(
            "El correo electrónico no es válido."
        ) from exc


def clean_required_text(
    value: str,
    field_name: str
) -> str:

    value = value.strip()

    if not value:
        raise GraphQLError(
            f"{field_name} es obligatorio."
        )

    return value


CENTAVO = Decimal("0.01")
MONTO_MAXIMO = Decimal("1000000000000")  # Numeric(14, 2): hasta 12 enteros


def normalize_transaction_date(value: Optional[datetime]) -> Optional[datetime]:
    """Normaliza la fecha de operación a UTC (naive, como se guarda en la BD).

    Un valor con zona se convierte a UTC; uno sin zona se toma como UTC.
    """
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def validate_amount(value: Decimal) -> Decimal:
    """Acepta solo montos positivos, finitos y con a lo más dos decimales."""
    if not value.is_finite():
        raise GraphQLError("El monto del movimiento no es válido.")
    if value <= 0:
        raise GraphQLError("El monto del movimiento debe ser mayor que cero.")
    if value != value.quantize(CENTAVO):
        raise GraphQLError("El monto del movimiento admite máximo dos decimales.")
    if value >= MONTO_MAXIMO:
        raise GraphQLError("El monto del movimiento excede el máximo permitido.")
    return value.quantize(CENTAVO)


# =========================================================
# AUTENTICACIÓN
# =========================================================

# =========================================================
# TIPOS GRAPHQL
# =========================================================

@strawberry.type(name="Company")
class CompanyType:
    id: strawberry.ID
    name: str
    legal_name: Optional[str]
    tax_id: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


@strawberry.type(name="User")
class UserType:
    id: strawberry.ID
    name: str
    email: str
    email_verified: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


@strawberry.type(name="MembershipRole")
class MembershipRoleType:
    """Rol activo de una membresía (solo lectura en la Actividad 2 del Parcial III)."""
    id: strawberry.ID
    code: str
    name: str


@strawberry.type(name="CompanyUser")
class CompanyUserType:
    id: strawberry.ID
    company_id: strawberry.ID
    user_id: strawberry.ID
    is_admin: bool
    is_active: bool
    joined_at: datetime
    company: CompanyType
    user: UserType
    # None si la membresía no tiene un rol activo.
    role: Optional[MembershipRoleType] = None


@strawberry.type(name="MyAccess")
class MyAccessType:
    """Lo que el token permite: la empresa, la membresía, su rol y sus permisos."""
    company_user_id: strawberry.ID
    company_id: strawberry.ID
    company_name: str
    user_name: str
    is_admin: bool
    role: Optional[MembershipRoleType]
    permissions: list[str]


@strawberry.type
class AuthUser:
    id: strawberry.ID
    name: str
    email: str


@strawberry.type
class AuthPayload:
    token: str
    token_type: str
    user: AuthUser


@strawberry.enum(name="AccountType")
class AccountTypeEnum(Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
    CASH = "CASH"
    SAVINGS = "SAVINGS"
    INVESTMENT = "INVESTMENT"
    WALLET = "WALLET"
    OTHER = "OTHER"


@strawberry.enum(name="ConceptType")
class ConceptTypeEnum(Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


@strawberry.enum(name="TransactionType")
class TransactionTypeEnum(Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


@strawberry.type(name="Account")
class AccountGraphQL:
    id: strawberry.ID
    company_id: strawberry.ID
    account_type: AccountTypeEnum
    name: str
    bank_name: Optional[str]
    account_number: Optional[str]
    clabe: Optional[str]
    card_last_digits: Optional[str]
    short_description: Optional[str]
    long_description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    company: CompanyType


@strawberry.type(name="Concept")
class ConceptGraphQL:
    id: strawberry.ID
    company_id: strawberry.ID
    concept_type: ConceptTypeEnum
    name: str
    short_description: Optional[str]
    long_description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    company: CompanyType


@strawberry.type(name="AccountConcept")
class AccountConceptGraphQL:
    id: strawberry.ID
    account_id: strawberry.ID
    concept_id: strawberry.ID
    is_active: bool
    created_at: datetime
    account: AccountGraphQL
    concept: ConceptGraphQL


@strawberry.type(name="Transaction")
class TransactionGraphQL:
    id: strawberry.ID
    account_id: strawberry.ID
    concept_id: strawberry.ID
    transaction_type: TransactionTypeEnum
    amount: Decimal
    transaction_date: datetime
    captured_at: datetime
    captured_by: strawberry.ID
    short_description: Optional[str]
    long_description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    account: AccountGraphQL
    concept: ConceptGraphQL
    captured_by_user: UserType


@strawberry.type(name="AccountBalance")
class AccountBalanceType:
    account_id: strawberry.ID
    account_name: str
    is_active: bool
    opening_balance: Decimal
    total_income: Decimal
    total_expense: Decimal
    profit: Decimal
    closing_balance: Decimal
    is_in_red: bool


@strawberry.type(name="GeneralBalance")
class GeneralBalanceType:
    company_id: strawberry.ID
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    total_income: Decimal
    total_expense: Decimal
    profit: Decimal
    closing_balance: Decimal
    is_in_red: bool
    accounts_in_red: int
    accounts: list[AccountBalanceType]


@strawberry.type(name="FinancialPoint")
class FinancialPointType:
    """Un día del período: lo que entró, lo que salió y el saldo al cierre del día."""
    date: date
    total_income: Decimal
    total_expense: Decimal
    net: Decimal
    balance: Decimal


@strawberry.type(name="AccountFinancialSeries")
class AccountFinancialSeriesType:
    account_id: strawberry.ID
    account_name: str
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    points: list[FinancialPointType]


@strawberry.type(name="CompanyFinancialSeries")
class CompanyFinancialSeriesType:
    company_id: strawberry.ID
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    points: list[FinancialPointType]


def points_to_type(serie) -> list[FinancialPointType]:
    return [
        FinancialPointType(
            date=p.fecha,
            total_income=p.ingresos,
            total_expense=p.egresos,
            net=p.neto,
            balance=p.saldo,
        )
        for p in serie.puntos
    ]


def account_balance_to_type(balance) -> AccountBalanceType:
    return AccountBalanceType(
        account_id=strawberry.ID(str(balance.account_id)),
        account_name=balance.account_name,
        is_active=balance.is_active,
        opening_balance=balance.opening_balance,
        total_income=balance.total_income,
        total_expense=balance.total_expense,
        profit=balance.profit,
        closing_balance=balance.closing_balance,
        is_in_red=balance.is_in_red,
    )


@strawberry.type(name="Role")
class RoleType:
    id: strawberry.ID
    code: str
    name: str
    description: Optional[str]
    is_active: bool


@strawberry.type(name="Permission")
class PermissionType:
    id: strawberry.ID
    code: str
    name: str
    description: Optional[str]
    is_active: bool


@strawberry.type(name="RolePermission")
class RolePermissionType:
    id: strawberry.ID
    role: RoleType
    permission: PermissionType
    is_active: bool


@strawberry.type(name="CompanyUserRole")
class CompanyUserRoleType:
    id: strawberry.ID
    company_user: CompanyUserType
    role: RoleType
    is_active: bool


# =========================================================
# INPUTS
# =========================================================

@strawberry.input
class CreateCompanyInput:
    name: str
    legal_name: Optional[str] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


@strawberry.input
class UpdateCompanyInput:
    id: strawberry.ID
    name: Optional[str] = None
    legal_name: Optional[str] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


@strawberry.input
class LoginInput:
    email: str
    password: str
    company_id: Optional[strawberry.ID] = None


@strawberry.input
class CreateCompanyAdminInput:
    company_id: strawberry.ID
    name: str
    email: str
    password: str


@strawberry.input
class CreateCompanyUserInput:
    company_id: strawberry.ID
    name: str
    email: str
    password: str
    role_id: Optional[strawberry.ID] = None


@strawberry.input
class CreateRoleInput:
    code: str
    name: str
    description: Optional[str] = None


@strawberry.input
class CreatePermissionInput:
    code: str
    name: str
    description: Optional[str] = None


@strawberry.input
class AssignPermissionToRoleInput:
    role_id: strawberry.ID
    permission_id: strawberry.ID


@strawberry.input
class AssignRoleInput:
    company_user_id: strawberry.ID
    role_id: strawberry.ID


@strawberry.input
class CreateAccountInput:
    company_id: strawberry.ID
    account_type: AccountTypeEnum
    name: str
    bank_name: Optional[str] = None
    account_number: Optional[str] = None
    clabe: Optional[str] = None
    card_last_digits: Optional[str] = None
    short_description: Optional[str] = None
    long_description: Optional[str] = None


@strawberry.input
class CreateConceptInput:
    company_id: strawberry.ID
    concept_type: ConceptTypeEnum
    name: str
    short_description: Optional[str] = None
    long_description: Optional[str] = None


@strawberry.input
class AssignConceptToAccountInput:
    account_id: strawberry.ID
    concept_id: strawberry.ID


@strawberry.input
class CreateTransactionInput:
    account_id: strawberry.ID
    concept_id: strawberry.ID
    transaction_type: TransactionTypeEnum
    amount: Decimal
    transaction_date: Optional[datetime] = None
    short_description: Optional[str] = None
    long_description: Optional[str] = None
    # Unidad III, Actividad 2: el cliente la genera UNA vez por acción (p. ej.
    # un UUID al pulsar Guardar) y la repite en cada reintento.
    idempotency_key: Optional[str] = None


# =========================================================
# IDEMPOTENCIA (Unidad III, Actividad 2)
# =========================================================

OPERACION_CREATE_TRANSACTION = "createTransaction"
LLAVE_MIN = 8
LLAVE_MAX = 100


def normalize_idempotency_key(value: Optional[str]) -> Optional[str]:
    """Sin llave se conserva el comportamiento anterior (cada envío es nuevo)."""
    if value is None:
        return None
    llave = value.strip()
    if not (LLAVE_MIN <= len(llave) <= LLAVE_MAX):
        raise GraphQLError(
            f"La idempotencyKey debe tener entre {LLAVE_MIN} y {LLAVE_MAX} caracteres."
        )
    return llave


def request_hash_transaction(**campos) -> str:
    """SHA-256 del cuerpo normalizado del movimiento (sin la llave)."""
    cuerpo = {
        clave: (
            str(valor) if isinstance(valor, Decimal)
            else valor.isoformat() if isinstance(valor, datetime)
            else valor
        )
        for clave, valor in campos.items()
    }
    texto = json.dumps(cuerpo, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def movimiento_por_llave(db, company_id: int, llave: str, huella: str) -> Optional[Transaction]:
    """Devuelve el movimiento ya guardado con esa llave, o None si es nueva.

    Si la llave existe pero el cuerpo es otro, no se reutiliza el movimiento.
    """
    registro = db.scalar(
        select(IdempotencyKey).where(
            IdempotencyKey.company_id == company_id,
            IdempotencyKey.operation == OPERACION_CREATE_TRANSACTION,
            IdempotencyKey.idempotency_key == llave,
        )
    )
    if registro is None:
        return None
    if registro.request_hash != huella:
        raise GraphQLError(
            "Esa idempotencyKey ya se usó con otros datos. "
            "Genera una llave nueva para un movimiento distinto."
        )
    return registro.transaction


# =========================================================
# CONVERSIÓN MODELO -> GRAPHQL
# =========================================================

def company_to_type(
    company: Company
) -> CompanyType:

    return CompanyType(
        id=strawberry.ID(str(company.id)),
        name=company.name,
        legal_name=company.legal_name,
        tax_id=company.tax_id,
        email=company.email,
        phone=company.phone,
        is_active=company.is_active,
        created_at=company.created_at,
        updated_at=company.updated_at,
    )


def user_to_type(
    user: User
) -> UserType:

    return UserType(
        id=strawberry.ID(str(user.id)),
        name=user.name,
        email=user.email,
        email_verified=user.email_verified,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def company_user_to_type(
    company_user: CompanyUser
) -> CompanyUserType:

    return CompanyUserType(
        id=strawberry.ID(
            str(company_user.id)
        ),

        company_id=strawberry.ID(
            str(company_user.company_id)
        ),

        user_id=strawberry.ID(
            str(company_user.user_id)
        ),

        is_admin=company_user.is_admin,
        is_active=company_user.is_active,
        joined_at=company_user.joined_at,

        company=company_to_type(
            company_user.company
        ),

        user=user_to_type(
            company_user.user
        ),

        role=rol_activo(company_user),
    )


def rol_activo(company_user: CompanyUser) -> Optional[MembershipRoleType]:
    """El rol que ya guarda company_user_roles; el cliente no lo inventa."""
    for asignacion in company_user.roles:
        if asignacion.is_active:
            return MembershipRoleType(
                id=strawberry.ID(str(asignacion.role.id)),
                code=asignacion.role.code,
                name=asignacion.role.name,
            )
    return None


def permisos_activos(db, company_user: CompanyUser) -> list[str]:
    """Códigos de permiso activos del rol activo de la membresía."""
    stmt = (
        select(PermissionModel.code)
        .join(RolePermissionModel, RolePermissionModel.permission_id == PermissionModel.id)
        .join(CompanyUserRoleModel, CompanyUserRoleModel.role_id == RolePermissionModel.role_id)
        .where(
            CompanyUserRoleModel.company_user_id == company_user.id,
            CompanyUserRoleModel.is_active.is_(True),
            RolePermissionModel.is_active.is_(True),
            PermissionModel.is_active.is_(True),
        )
        .order_by(PermissionModel.code)
    )
    return list(db.scalars(stmt).all())



def account_to_type(account: Account) -> AccountGraphQL:
    return AccountGraphQL(
        id=strawberry.ID(str(account.id)),
        company_id=strawberry.ID(str(account.company_id)),
        account_type=AccountTypeEnum(account.account_type),
        name=account.name,
        bank_name=account.bank_name,
        account_number=account.account_number,
        clabe=account.clabe,
        card_last_digits=account.card_last_digits,
        short_description=account.short_description,
        long_description=account.long_description,
        is_active=account.is_active,
        created_at=account.created_at,
        updated_at=account.updated_at,
        company=company_to_type(account.company),
    )


def concept_to_type(concept: Concept) -> ConceptGraphQL:
    return ConceptGraphQL(
        id=strawberry.ID(str(concept.id)),
        company_id=strawberry.ID(str(concept.company_id)),
        concept_type=ConceptTypeEnum(concept.concept_type),
        name=concept.name,
        short_description=concept.short_description,
        long_description=concept.long_description,
        is_active=concept.is_active,
        created_at=concept.created_at,
        updated_at=concept.updated_at,
        company=company_to_type(concept.company),
    )


def account_concept_to_type(relation: AccountConcept) -> AccountConceptGraphQL:
    return AccountConceptGraphQL(
        id=strawberry.ID(str(relation.id)),
        account_id=strawberry.ID(str(relation.account_id)),
        concept_id=strawberry.ID(str(relation.concept_id)),
        is_active=relation.is_active,
        created_at=relation.created_at,
        account=account_to_type(relation.account),
        concept=concept_to_type(relation.concept),
    )


def transaction_to_type(transaction: Transaction) -> TransactionGraphQL:
    return TransactionGraphQL(
        id=strawberry.ID(str(transaction.id)),
        account_id=strawberry.ID(str(transaction.account_id)),
        concept_id=strawberry.ID(str(transaction.concept_id)),
        transaction_type=TransactionTypeEnum(transaction.transaction_type),
        amount=transaction.amount,
        transaction_date=transaction.transaction_date,
        captured_at=transaction.captured_at,
        captured_by=strawberry.ID(str(transaction.captured_by)),
        short_description=transaction.short_description,
        long_description=transaction.long_description,
        is_active=transaction.is_active,
        created_at=transaction.created_at,
        updated_at=transaction.updated_at,
        account=account_to_type(transaction.account),
        concept=concept_to_type(transaction.concept),
        captured_by_user=user_to_type(transaction.captured_by_user),
    )


def role_to_type(role: RoleModel) -> RoleType:
    return RoleType(
        id=strawberry.ID(str(role.id)),
        code=role.code,
        name=role.name,
        description=role.description,
        is_active=role.is_active,
    )


def permission_to_type(permission: PermissionModel) -> PermissionType:
    return PermissionType(
        id=strawberry.ID(str(permission.id)),
        code=permission.code,
        name=permission.name,
        description=permission.description,
        is_active=permission.is_active,
    )


def role_permission_to_type(relation: RolePermissionModel) -> RolePermissionType:
    return RolePermissionType(
        id=strawberry.ID(str(relation.id)),
        role=role_to_type(relation.role),
        permission=permission_to_type(relation.permission),
        is_active=relation.is_active,
    )


def company_user_role_to_type(relation: CompanyUserRoleModel) -> CompanyUserRoleType:
    return CompanyUserRoleType(
        id=strawberry.ID(str(relation.id)),
        company_user=company_user_to_type(relation.company_user),
        role=role_to_type(relation.role),
        is_active=relation.is_active,
    )


@strawberry.type(name="RolePermissionPlan")
class RolePermissionPlanType:
    role: RoleType
    current: list[PermissionType]
    to_activate: list[PermissionType]
    to_deactivate: list[PermissionType]
    unchanged: list[PermissionType]
    final_count: int


@strawberry.type(name="RolePermissionUpdate")
class RolePermissionUpdateType:
    role: RoleType
    activated: list[PermissionType]
    deactivated: list[PermissionType]
    unchanged: list[PermissionType]
    final_count: int
    changed: bool


# =========================================================
# QUERIES
# =========================================================

@strawberry.type
class Query:

    @strawberry.field
    def companies(
        self,
        active_only: Optional[bool] = None
    ) -> list[CompanyType]:

        with SessionLocal() as db:

            stmt = select(
                Company
            ).order_by(
                Company.id
            )

            if active_only is True:
                stmt = stmt.where(
                    Company.is_active.is_(True)
                )

            companies = db.scalars(
                stmt
            ).all()

            return [
                company_to_type(company)
                for company in companies
            ]


    @strawberry.field
    def company(
        self,
        id: strawberry.ID
    ) -> Optional[CompanyType]:

        with SessionLocal() as db:

            company = db.get(
                Company,
                int(id)
            )

            if company is None:
                return None

            return company_to_type(
                company
            )


    @strawberry.field
    def my_access(
        self,
        info: strawberry.Info,
    ) -> MyAccessType:
        """Solo requiere un token válido.  Todo sale de la BD, no del cliente."""
        with SessionLocal() as db:
            actor = db.get(CompanyUser, leer_actor(db, info))
            return MyAccessType(
                company_user_id=strawberry.ID(str(actor.id)),
                company_id=strawberry.ID(str(actor.company_id)),
                company_name=actor.company.name,
                user_name=actor.user.name,
                is_admin=actor.is_admin,
                role=rol_activo(actor),
                permissions=permisos_activos(db, actor),
            )


    @strawberry.field
    def company_users(
        self,
        info: strawberry.Info,
        company_id: strawberry.ID
    ) -> list[CompanyUserType]:

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(
                db,
                actor_id,
                "company.users.read",
                target_company_id=int(company_id),
            )

            company = db.get(
                Company,
                int(company_id)
            )

            if company is None:
                raise GraphQLError(
                    "La empresa no existe."
                )

            stmt = (
                select(CompanyUser)
                .where(
                    CompanyUser.company_id
                    == int(company_id)
                )
                .order_by(
                    CompanyUser.id
                )
            )

            relations = db.scalars(
                stmt
            ).all()

            return [
                company_user_to_type(relation)
                for relation in relations
            ]


    @strawberry.field
    def accounts(
        self,
        info: strawberry.Info,
        company_id: strawberry.ID,
        account_type: Optional[AccountTypeEnum] = None,
        active_only: Optional[bool] = None,
    ) -> list[AccountGraphQL]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(
                db,
                actor_id,
                "accounts.read",
                target_company_id=int(company_id),
            )

            company = db.get(Company, int(company_id))
            if company is None:
                raise GraphQLError("La empresa no existe.")

            stmt = select(Account).where(Account.company_id == int(company_id))
            if account_type is not None:
                stmt = stmt.where(Account.account_type == account_type.value)
            if active_only is True:
                stmt = stmt.where(Account.is_active.is_(True))
            stmt = stmt.order_by(Account.id)

            return [account_to_type(item) for item in db.scalars(stmt).all()]


    @strawberry.field
    def concepts(
        self,
        info: strawberry.Info,
        company_id: strawberry.ID,
        concept_type: Optional[ConceptTypeEnum] = None,
        active_only: Optional[bool] = None,
    ) -> list[ConceptGraphQL]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(
                db,
                actor_id,
                "concepts.read",
                target_company_id=int(company_id),
            )

            company = db.get(Company, int(company_id))
            if company is None:
                raise GraphQLError("La empresa no existe.")

            stmt = select(Concept).where(Concept.company_id == int(company_id))
            if concept_type is not None:
                stmt = stmt.where(Concept.concept_type == concept_type.value)
            if active_only is True:
                stmt = stmt.where(Concept.is_active.is_(True))
            stmt = stmt.order_by(Concept.id)

            return [concept_to_type(item) for item in db.scalars(stmt).all()]


    @strawberry.field
    def account_concepts(
        self,
        info: strawberry.Info,
        account_id: strawberry.ID,
    ) -> list[AccountConceptGraphQL]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            account = db.get(Account, int(account_id))
            if account is None:
                raise GraphQLError("La cuenta no existe.")

            validar_acceso(
                db,
                actor_id,
                "concepts.read",
                target_company_id=account.company_id,
            )

            stmt = (
                select(AccountConcept)
                .where(AccountConcept.account_id == int(account_id))
                .order_by(AccountConcept.id)
            )
            return [account_concept_to_type(item) for item in db.scalars(stmt).all()]


    @strawberry.field
    def transactions(
        self,
        info: strawberry.Info,
        account_id: Optional[strawberry.ID] = None,
        transaction_type: Optional[TransactionTypeEnum] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> list[TransactionGraphQL]:
        real_limit = 100 if limit is None else limit
        real_offset = 0 if offset is None else offset

        if real_limit <= 0 or real_limit > 100:
            raise GraphQLError("El limit debe estar entre 1 y 100.")
        if real_offset < 0:
            raise GraphQLError("El offset no puede ser negativo.")

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            actor = validar_acceso(
                db,
                actor_id,
                "transactions.read",
            )

            stmt = select(Transaction).join(Account).where(
                Transaction.is_active.is_(True),
                Account.company_id == actor.company_id,
            )
            if account_id is not None:
                account = db.get(Account, int(account_id))
                if account is None:
                    raise GraphQLError("La cuenta no existe.")
                if account.company_id != actor.company_id:
                    raise GraphQLError("La membresía actora no pertenece a la misma empresa del recurso.")
                stmt = stmt.where(Transaction.account_id == int(account_id))
            if transaction_type is not None:
                stmt = stmt.where(Transaction.transaction_type == transaction_type.value)
            stmt = stmt.order_by(Transaction.id).limit(real_limit).offset(real_offset)

            return [transaction_to_type(item) for item in db.scalars(stmt).all()]

    @strawberry.field
    def roles(
        self,
        info: strawberry.Info,
        active_only: Optional[bool] = None,
    ) -> list[RoleType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            stmt = select(RoleModel).order_by(RoleModel.id)
            if active_only is True:
                stmt = stmt.where(RoleModel.is_active.is_(True))
            return [role_to_type(item) for item in db.scalars(stmt).all()]

    @strawberry.field
    def role(
        self,
        info: strawberry.Info,
        id: strawberry.ID,
    ) -> Optional[RoleType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            item = db.get(RoleModel, int(id))
            if item is None:
                return None
            return role_to_type(item)

    @strawberry.field
    def permissions(
        self,
        info: strawberry.Info,
        active_only: Optional[bool] = None,
    ) -> list[PermissionType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            stmt = select(PermissionModel).order_by(PermissionModel.id)
            if active_only is True:
                stmt = stmt.where(PermissionModel.is_active.is_(True))
            return [permission_to_type(item) for item in db.scalars(stmt).all()]

    @strawberry.field
    def role_permissions(
        self,
        info: strawberry.Info,
        role_id: strawberry.ID,
    ) -> list[RolePermissionType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            role_item = db.get(RoleModel, int(role_id))
            if role_item is None:
                raise GraphQLError("El rol no existe.")

            stmt = (
                select(RolePermissionModel)
                .where(
                    RolePermissionModel.role_id == int(role_id),
                    RolePermissionModel.is_active.is_(True),
                )
                .order_by(RolePermissionModel.id)
            )
            return [role_permission_to_type(item) for item in db.scalars(stmt).all()]

    @strawberry.field
    def permission_catalog(
        self,
        info: strawberry.Info,
        resource: Optional[PermissionResource] = None,
    ) -> list[PermissionType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            return [
                permission_to_type(p)
                for p in listar_catalogo(db, resource)
            ]

    @strawberry.field
    def preview_role_permissions(
        self,
        input: SetRolePermissionsInput,
        info: strawberry.Info,
    ) -> Optional[RolePermissionPlanType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.read")
            role, deseados = validar_propuesta(
                db, input.role_id, input.permission_ids
            )
            plan = calcular_plan(db, role, deseados)
            return RolePermissionPlanType(
                role=role_to_type(plan.role),
                current=[permission_to_type(p) for p in plan.current],
                to_activate=[permission_to_type(p) for p in plan.to_activate],
                to_deactivate=[permission_to_type(p) for p in plan.to_deactivate],
                unchanged=[permission_to_type(p) for p in plan.unchanged],
                final_count=plan.final_count,
            )

    # -----------------------------------------------------
    # BALANCES (Actividad 7)
    # -----------------------------------------------------

    @strawberry.field
    def account_balance(
        self,
        info: strawberry.Info,
        account_id: strawberry.ID,
        from_date: date,
        to_date: date,
    ) -> AccountBalanceType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "accounts.read")
            actor = validar_acceso(db, actor_id, "transactions.read")

            try:
                id_cuenta = int(account_id)
            except (TypeError, ValueError):
                raise GraphQLError("Cuenta no disponible.")

            # La empresa sale del token; una cuenta ajena e inexistente
            # responden igual.
            balances = calcular_balances(
                db, actor.company_id, from_date, to_date, account_id=id_cuenta
            )
            if not balances:
                raise GraphQLError("Cuenta no disponible.")
            return account_balance_to_type(balances[0])

    @strawberry.field
    def general_balance(
        self,
        info: strawberry.Info,
        from_date: date,
        to_date: date,
    ) -> GeneralBalanceType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "accounts.read")
            actor = validar_acceso(db, actor_id, "transactions.read")

            balances = calcular_balances(db, actor.company_id, from_date, to_date)
            apertura = sum((b.opening_balance for b in balances), Decimal("0.00"))
            ingresos = sum((b.total_income for b in balances), Decimal("0.00"))
            egresos = sum((b.total_expense for b in balances), Decimal("0.00"))
            cierre = sum((b.closing_balance for b in balances), Decimal("0.00"))
            return GeneralBalanceType(
                company_id=strawberry.ID(str(actor.company_id)),
                currency=MONEDA,
                from_date=from_date,
                to_date=to_date,
                opening_balance=apertura,
                total_income=ingresos,
                total_expense=egresos,
                profit=ingresos - egresos,
                closing_balance=cierre,
                is_in_red=cierre < 0,
                accounts_in_red=sum(1 for b in balances if b.is_in_red),
                accounts=[account_balance_to_type(b) for b in balances],
            )

    # -----------------------------------------------------
    # SERIES PARA GRÁFICAS (Unidad III, Actividad 4)
    # -----------------------------------------------------

    @strawberry.field
    def account_financial_series(
        self,
        info: strawberry.Info,
        account_id: strawberry.ID,
        from_date: date,
        to_date: date,
    ) -> AccountFinancialSeriesType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "accounts.read")
            actor = validar_acceso(db, actor_id, "transactions.read")

            try:
                id_cuenta = int(account_id)
            except (TypeError, ValueError):
                raise GraphQLError("Cuenta no disponible.")

            # Cuenta ajena e inexistente responden igual: sin nombre ni importes.
            try:
                serie = serie_de_cuenta(
                    db, actor.company_id, id_cuenta, from_date, to_date
                )
            except CuentaNoDisponible:
                raise GraphQLError("Cuenta no disponible.")

            return AccountFinancialSeriesType(
                account_id=strawberry.ID(str(serie.account_id)),
                account_name=serie.account_name,
                currency=serie.currency,
                from_date=serie.from_date,
                to_date=serie.to_date,
                opening_balance=serie.opening_balance,
                closing_balance=serie.closing_balance,
                points=points_to_type(serie),
            )

    @strawberry.field
    def company_financial_series(
        self,
        info: strawberry.Info,
        from_date: date,
        to_date: date,
    ) -> CompanyFinancialSeriesType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "accounts.read")
            actor = validar_acceso(db, actor_id, "transactions.read")

            serie = serie_de_empresa(db, actor.company_id, from_date, to_date)
            return CompanyFinancialSeriesType(
                company_id=strawberry.ID(str(serie.company_id)),
                currency=serie.currency,
                from_date=serie.from_date,
                to_date=serie.to_date,
                opening_balance=serie.opening_balance,
                closing_balance=serie.closing_balance,
                points=points_to_type(serie),
            )


# =========================================================
# MUTATIONS
# =========================================================

@strawberry.type
class Mutation:

    # -----------------------------------------------------
    # CREAR EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def create_company(
        self,
        input: CreateCompanyInput
    ) -> CompanyType:

        with SessionLocal() as db:

            email = (
                normalize_email(input.email)
                if input.email
                else None
            )

            tax_id = (
                input.tax_id.strip().upper()
                if input.tax_id
                else None
            )

            if tax_id:

                existing_tax = db.scalar(
                    select(Company).where(
                        Company.tax_id == tax_id
                    )
                )

                if existing_tax:
                    raise GraphQLError(
                        "El taxId ya está registrado."
                    )

            company = Company(
                name=clean_required_text(
                    input.name,
                    "El nombre"
                ),

                legal_name=(
                    input.legal_name.strip()
                    if input.legal_name
                    else None
                ),

                tax_id=tax_id,
                email=email,

                phone=(
                    input.phone.strip()
                    if input.phone
                    else None
                ),
            )

            db.add(company)
            db.commit()
            db.refresh(company)

            return company_to_type(
                company
            )


    # -----------------------------------------------------
    # ACTUALIZAR EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def update_company(
        self,
        input: UpdateCompanyInput
    ) -> CompanyType:

        with SessionLocal() as db:

            company = db.get(
                Company,
                int(input.id)
            )

            if company is None:
                raise GraphQLError(
                    "La empresa no existe."
                )

            if input.name is not None:

                company.name = clean_required_text(
                    input.name,
                    "El nombre"
                )

            if input.legal_name is not None:

                company.legal_name = (
                    input.legal_name.strip()
                    or None
                )

            if input.tax_id is not None:

                new_tax_id = (
                    input.tax_id.strip().upper()
                    or None
                )

                if new_tax_id:

                    existing = db.scalar(
                        select(Company).where(
                            Company.tax_id == new_tax_id,
                            Company.id != company.id
                        )
                    )

                    if existing:
                        raise GraphQLError(
                            "El taxId ya está registrado."
                        )

                company.tax_id = new_tax_id

            if input.email is not None:

                company.email = (
                    normalize_email(input.email)
                    if input.email.strip()
                    else None
                )

            if input.phone is not None:

                company.phone = (
                    input.phone.strip()
                    or None
                )

            if input.is_active is not None:

                company.is_active = (
                    input.is_active
                )

            db.commit()
            db.refresh(company)

            return company_to_type(
                company
            )


    # -----------------------------------------------------
    # DESACTIVAR EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def deactivate_company(
        self,
        id: strawberry.ID
    ) -> CompanyType:

        with SessionLocal() as db:

            company = db.get(
                Company,
                int(id)
            )

            if company is None:
                raise GraphQLError(
                    "La empresa no existe."
                )

            if not company.is_active:
                raise GraphQLError(
                    "La empresa ya está desactivada."
                )

            company.is_active = False

            db.commit()
            db.refresh(company)

            return company_to_type(
                company
            )


    # -----------------------------------------------------
    # CREAR ADMINISTRADOR DE EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def create_company_admin(
        self,
        input: CreateCompanyAdminInput
    ) -> CompanyUserType:

        with SessionLocal() as db:

            company_id = int(
                input.company_id
            )

            company = db.get(
                Company,
                company_id
            )

            if company is None:
                raise GraphQLError(
                    "La empresa no existe."
                )

            if not company.is_active:
                raise GraphQLError(
                    "La empresa está inactiva."
                )

            existing_admin = db.scalar(
                select(CompanyUser).where(
                    CompanyUser.company_id
                    == company_id,

                    CompanyUser.is_admin.is_(
                        True
                    ),

                    CompanyUser.is_active.is_(
                        True
                    ),
                )
            )

            if existing_admin:
                raise GraphQLError(
                    "La empresa ya tiene "
                    "un administrador principal."
                )

            email = normalize_email(
                input.email
            )

            existing_user = db.scalar(
                select(User).where(
                    User.email == email
                )
            )

            if existing_user:
                raise GraphQLError(
                    "El correo electrónico "
                    "ya está registrado."
                )

            try:

                password_hash = hash_password(
                    input.password
                )

            except ValueError as exc:

                raise GraphQLError(
                    str(exc)
                ) from exc

            user = User(
                name=clean_required_text(
                    input.name,
                    "El nombre"
                ),
                email=email,
                password_hash=password_hash,
            )

            db.add(user)
            db.flush()

            company_user = CompanyUser(
                company_id=company_id,
                user_id=user.id,
                is_admin=True,
            )

            db.add(company_user)
            db.flush()

            admin_role = db.scalar(
                select(RoleModel).where(RoleModel.code == "ADMINISTRADOR")
            )

            if not admin_role:
                raise GraphQLError(
                    "El rol ADMINISTRADOR no existe en el sistema."
                )

            company_user_role = CompanyUserRoleModel(
                company_user_id=company_user.id,
                role_id=admin_role.id,
                is_active=True,
            )

            db.add(company_user_role)

            try:

                db.commit()

            except IntegrityError as exc:

                db.rollback()

                raise GraphQLError(
                    "No se pudo crear "
                    "el administrador."
                ) from exc

            db.refresh(company_user)

            return company_user_to_type(
                company_user
            )


    # -----------------------------------------------------
    # CREAR USUARIO DE EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def create_company_user(
        self,
        info: strawberry.Info,
        input: CreateCompanyUserInput
    ) -> CompanyUserType:

        company_id = int(
            input.company_id
        )

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)

            company = db.get(
                Company,
                company_id
            )

            if company is None:
                raise GraphQLError(
                    "La empresa no existe."
                )

            if not company.is_active:
                raise GraphQLError(
                    "La empresa está inactiva."
                )

            validar_acceso(
                db,
                actor_id,
                "company.users.write",
                target_company_id=company_id,
            )

            if input.role_id is not None:
                assigned_role = db.get(
                    RoleModel,
                    int(input.role_id)
                )

                if assigned_role is None:
                    raise GraphQLError(
                        "El rol especificado no existe."
                    )

                if not assigned_role.is_active:
                    raise GraphQLError(
                        "El rol especificado está inactivo."
                    )
            else:
                assigned_role = db.scalar(
                    select(RoleModel).where(
                        RoleModel.code == "CONSULTA"
                    )
                )

                if not assigned_role:
                    raise GraphQLError(
                        "El rol CONSULTA no existe en el sistema."
                    )

            email = normalize_email(
                input.email
            )

            existing_user = db.scalar(
                select(User).where(
                    User.email == email
                )
            )

            if existing_user:
                raise GraphQLError(
                    "El correo electrónico "
                    "ya está registrado."
                )

            try:

                password_hash = hash_password(
                    input.password
                )

            except ValueError as exc:

                raise GraphQLError(
                    str(exc)
                ) from exc

            user = User(
                name=clean_required_text(
                    input.name,
                    "El nombre"
                ),
                email=email,
                password_hash=password_hash,
            )

            db.add(user)
            db.flush()

            company_user = CompanyUser(
                company_id=company_id,
                user_id=user.id,
                is_admin=False,
            )

            db.add(company_user)
            db.flush()

            company_user_role = CompanyUserRoleModel(
                company_user_id=company_user.id,
                role_id=assigned_role.id,
                is_active=True,
            )

            db.add(company_user_role)

            try:

                db.commit()

            except IntegrityError as exc:

                db.rollback()

                raise GraphQLError(
                    "No se pudo registrar "
                    "el usuario."
                ) from exc

            db.refresh(company_user)

            return company_user_to_type(
                company_user
            )


    # -----------------------------------------------------
    # DESACTIVAR USUARIO DE EMPRESA
    # -----------------------------------------------------

    @strawberry.mutation
    def deactivate_company_user(
        self,
        info: strawberry.Info,
        id: strawberry.ID
    ) -> CompanyUserType:

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)

            company_user = db.get(
                CompanyUser,
                int(id)
            )

            if company_user is None:
                raise GraphQLError(
                    "La relación empresa-usuario "
                    "no existe."
                )

            validar_acceso(
                db,
                actor_id,
                "company.users.write",
                target_company_id=company_user.company_id,
            )

            if company_user.is_admin:
                raise GraphQLError(
                    "No se puede desactivar "
                    "al administrador principal "
                    "desde esta operación."
                )

            if not company_user.is_active:
                raise GraphQLError(
                    "El usuario ya está "
                    "desactivado para esta empresa."
                )

            company_user.is_active = False

            db.commit()
            db.refresh(company_user)

            return company_user_to_type(
                company_user
            )


    # -----------------------------------------------------
    # CUENTAS, CONCEPTOS Y RELACIONES
    # -----------------------------------------------------

    @strawberry.mutation
    def create_account(
        self,
        info: strawberry.Info,
        input: CreateAccountInput,
    ) -> AccountGraphQL:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            company_id = int(input.company_id)
            company = db.get(Company, company_id)
            if company is None:
                raise GraphQLError("La empresa no existe.")
            if not company.is_active:
                raise GraphQLError("La empresa está inactiva.")

            validar_acceso(
                db,
                actor_id,
                "accounts.write",
                target_company_id=company_id,
            )

            name = clean_required_text(input.name, "El nombre de la cuenta")
            existing = db.scalar(
                select(Account).where(
                    Account.company_id == company_id,
                    Account.name == name,
                )
            )
            if existing:
                raise GraphQLError("Ya existe una cuenta con ese nombre en la empresa.")

            account = Account(
                company_id=company_id,
                account_type=input.account_type.value,
                name=name,
                bank_name=input.bank_name.strip() if input.bank_name and input.bank_name.strip() else None,
                account_number=input.account_number.strip() if input.account_number and input.account_number.strip() else None,
                clabe=input.clabe.strip() if input.clabe and input.clabe.strip() else None,
                card_last_digits=input.card_last_digits.strip() if input.card_last_digits and input.card_last_digits.strip() else None,
                short_description=input.short_description.strip() if input.short_description and input.short_description.strip() else None,
                long_description=input.long_description.strip() if input.long_description and input.long_description.strip() else None,
            )
            db.add(account)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError("No se pudo crear la cuenta porque el registro está duplicado.") from exc
            db.refresh(account)
            return account_to_type(account)


    @strawberry.mutation
    def create_concept(
        self,
        info: strawberry.Info,
        input: CreateConceptInput,
    ) -> ConceptGraphQL:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            company_id = int(input.company_id)
            company = db.get(Company, company_id)
            if company is None:
                raise GraphQLError("La empresa no existe.")
            if not company.is_active:
                raise GraphQLError("La empresa está inactiva.")

            validar_acceso(
                db,
                actor_id,
                "concepts.write",
                target_company_id=company_id,
            )

            name = clean_required_text(input.name, "El nombre del concepto")
            existing = db.scalar(
                select(Concept).where(
                    Concept.company_id == company_id,
                    Concept.concept_type == input.concept_type.value,
                    Concept.name == name,
                )
            )
            if existing:
                raise GraphQLError("Ya existe ese concepto del mismo tipo en la empresa.")

            concept = Concept(
                company_id=company_id,
                concept_type=input.concept_type.value,
                name=name,
                short_description=input.short_description.strip() if input.short_description and input.short_description.strip() else None,
                long_description=input.long_description.strip() if input.long_description and input.long_description.strip() else None,
            )
            db.add(concept)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError("No se pudo crear el concepto porque el registro está duplicado.") from exc
            db.refresh(concept)
            return concept_to_type(concept)


    @strawberry.mutation
    def assign_concept_to_account(
        self,
        info: strawberry.Info,
        input: AssignConceptToAccountInput,
    ) -> AccountConceptGraphQL:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            account = db.get(Account, int(input.account_id))
            concept = db.get(Concept, int(input.concept_id))

            if account is None:
                raise GraphQLError("La cuenta no existe.")
            if concept is None:
                raise GraphQLError("El concepto no existe.")
            if not account.is_active:
                raise GraphQLError("La cuenta está inactiva.")
            if not concept.is_active:
                raise GraphQLError("El concepto está inactivo.")
            if account.company_id != concept.company_id:
                raise GraphQLError("La cuenta y el concepto deben pertenecer a la misma empresa.")

            validar_acceso(
                db,
                actor_id,
                "concepts.write",
                target_company_id=account.company_id,
            )

            existing = db.scalar(
                select(AccountConcept).where(
                    AccountConcept.account_id == account.id,
                    AccountConcept.concept_id == concept.id,
                )
            )
            if existing:
                if existing.is_active:
                    raise GraphQLError("El concepto ya está asignado a la cuenta.")
                existing.is_active = True
                db.commit()
                db.refresh(existing)
                return account_concept_to_type(existing)

            relation = AccountConcept(account_id=account.id, concept_id=concept.id)
            db.add(relation)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError("La relación cuenta-concepto ya existe.") from exc
            db.refresh(relation)
            return account_concept_to_type(relation)


    @strawberry.mutation
    def remove_concept_from_account(
        self,
        info: strawberry.Info,
        account_id: strawberry.ID,
        concept_id: strawberry.ID,
    ) -> bool:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            account = db.get(Account, int(account_id))
            if account is None:
                raise GraphQLError("La cuenta no existe.")

            validar_acceso(
                db,
                actor_id,
                "concepts.write",
                target_company_id=account.company_id,
            )

            relation = db.scalar(
                select(AccountConcept).where(
                    AccountConcept.account_id == int(account_id),
                    AccountConcept.concept_id == int(concept_id),
                )
            )
            if relation is None:
                raise GraphQLError("La relación cuenta-concepto no existe.")
            if not relation.is_active:
                raise GraphQLError("La relación cuenta-concepto ya está desactivada.")

            relation.is_active = False
            db.commit()
            return True


    # -----------------------------------------------------
    # MOVIMIENTOS FINANCIEROS
    # -----------------------------------------------------

    @strawberry.mutation
    def create_transaction(
        self,
        info: strawberry.Info,
        input: CreateTransactionInput,
    ) -> TransactionGraphQL:
        llave = normalize_idempotency_key(input.idempotency_key)
        amount = validate_amount(Decimal(input.amount))
        transaction_date = normalize_transaction_date(input.transaction_date)
        short_description = input.short_description.strip() if input.short_description and input.short_description.strip() else None
        long_description = input.long_description.strip() if input.long_description and input.long_description.strip() else None

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            account = db.get(Account, int(input.account_id))
            if account is None:
                raise GraphQLError("La cuenta no existe.")

            actor = validar_acceso(
                db,
                actor_id,
                "transactions.write",
                target_company_id=account.company_id,
            )

            # Idempotencia: el reintento se resuelve ANTES de las reglas de
            # negocio, para devolver el mismo movimiento aunque algo haya
            # cambiado después del primer COMMIT.
            huella = None
            if llave is not None:
                huella = request_hash_transaction(
                    account_id=account.id,
                    concept_id=int(input.concept_id),
                    transaction_type=input.transaction_type.value,
                    amount=amount,
                    transaction_date=transaction_date,
                    short_description=short_description,
                    long_description=long_description,
                )
                previo = movimiento_por_llave(db, account.company_id, llave, huella)
                if previo is not None:
                    return transaction_to_type(previo)

            if not account.is_active:
                raise GraphQLError("La cuenta está inactiva.")

            concept = db.get(Concept, int(input.concept_id))
            if concept is None:
                raise GraphQLError("El concepto no existe.")
            if not concept.is_active:
                raise GraphQLError("El concepto está inactivo.")

            if account.company_id != concept.company_id:
                raise GraphQLError("La cuenta y el concepto deben pertenecer a la misma empresa.")

            allowed = db.scalar(
                select(AccountConcept).where(
                    AccountConcept.account_id == account.id,
                    AccountConcept.concept_id == concept.id,
                    AccountConcept.is_active.is_(True),
                )
            )
            if allowed is None:
                raise GraphQLError("El concepto no está permitido para la cuenta seleccionada.")

            if input.transaction_type.value != concept.concept_type:
                raise GraphQLError("El tipo de movimiento no es compatible con el tipo de concepto.")

            now = financial_utcnow()
            transaction = Transaction(
                account_id=account.id,
                concept_id=concept.id,
                transaction_type=input.transaction_type.value,
                amount=amount,
                transaction_date=transaction_date or now,
                captured_at=now,
                captured_by=actor.user_id,
                short_description=short_description,
                long_description=long_description,
            )
            db.add(transaction)

            if llave is not None:
                # Movimiento y llave en la misma sesión: un solo COMMIT.
                db.flush()
                db.add(IdempotencyKey(
                    company_id=account.company_id,
                    operation=OPERACION_CREATE_TRANSACTION,
                    idempotency_key=llave,
                    request_hash=huella,
                    transaction_id=transaction.id,
                ))

            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                if llave is None:
                    raise GraphQLError("No se pudo registrar el movimiento.") from exc
                # Otra petición con la misma llave confirmó primero: el índice
                # único rechazó esta, y su movimiento se deshizo con el rollback.
                previo = movimiento_por_llave(db, account.company_id, llave, huella)
                if previo is None:
                    raise GraphQLError("No se pudo registrar el movimiento.") from exc
                return transaction_to_type(previo)

            db.refresh(transaction)
            return transaction_to_type(transaction)


    @strawberry.mutation
    def delete_transaction(
        self,
        info: strawberry.Info,
        id: strawberry.ID,
    ) -> TransactionGraphQL:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            transaction = db.get(Transaction, int(id))
            if transaction is None:
                raise GraphQLError("El movimiento no existe.")

            validar_acceso(
                db,
                actor_id,
                "transactions.write",
                target_company_id=transaction.account.company_id,
            )

            if not transaction.is_active:
                raise GraphQLError("El movimiento ya está eliminado.")

            transaction.is_active = False
            db.commit()
            db.refresh(transaction)
            return transaction_to_type(transaction)


    # -----------------------------------------------------
    # LOGIN
    # -----------------------------------------------------

    @strawberry.mutation
    def login(
        self,
        input: LoginInput
    ) -> AuthPayload:

        email = normalize_email(
            input.email
        )

        with SessionLocal() as db:

            user = db.scalar(
                select(User).where(
                    User.email == email
                )
            )

            if (
                user is None
                or not user.is_active
                or not verify_password(
                    input.password,
                    user.password_hash
                )
            ):
                raise GraphQLError(
                    "Correo electrónico o "
                    "contraseña incorrectos."
                )

            membresias = db.scalars(
                select(CompanyUser).where(
                    CompanyUser.user_id == user.id,
                    CompanyUser.is_active.is_(True),
                ).order_by(CompanyUser.id)
            ).all()

            if not membresias:
                raise GraphQLError(
                    "El usuario no tiene una membresía activa."
                )

            if input.company_id is not None:
                try:
                    solicitada = int(input.company_id)
                except (TypeError, ValueError) as exc:
                    raise GraphQLError(
                        "El companyId no es válido."
                    ) from exc
                elegida = next(
                    (m for m in membresias if m.company_id == solicitada),
                    None,
                )
                if elegida is None:
                    raise GraphQLError(
                        "El usuario no tiene una membresía activa "
                        "en esa empresa."
                    )
            elif len(membresias) == 1:
                elegida = membresias[0]
            else:
                raise GraphQLError(
                    "El usuario pertenece a varias empresas; "
                    "indica el companyId."
                )

            # El companyId del token sale SIEMPRE de la membresía en BD.
            token = crear_token(elegida.id, elegida.company_id)

            return AuthPayload(
                token=token,
                token_type="bearer",

                user=AuthUser(
                    id=strawberry.ID(
                        str(user.id)
                    ),
                    name=user.name,
                    email=user.email,
                ),
            )

    # -----------------------------------------------------
    # ROLES Y PERMISOS
    # -----------------------------------------------------

    @strawberry.mutation
    def create_role(
        self,
        info: strawberry.Info,
        input: CreateRoleInput,
    ) -> RoleType:
        code = clean_required_text(input.code, "El código del rol").upper()
        name = clean_required_text(input.name, "El nombre del rol")
        description = (
            input.description.strip()
            if input.description and input.description.strip()
            else None
        )

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            existing = db.scalar(
                select(RoleModel).where(RoleModel.code == code)
            )
            if existing:
                raise GraphQLError("El código de rol ya está registrado.")

            role = RoleModel(
                code=code,
                name=name,
                description=description,
                is_active=True,
            )
            db.add(role)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError("El código de rol ya está registrado.") from exc

            db.refresh(role)
            return role_to_type(role)

    @strawberry.mutation
    def deactivate_role(
        self,
        info: strawberry.Info,
        id: strawberry.ID,
    ) -> RoleType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            role = db.get(RoleModel, int(id))
            if role is None:
                raise GraphQLError("El rol no existe.")

            if not role.is_active:
                raise GraphQLError("El rol ya está desactivado.")

            role.is_active = False
            db.commit()
            db.refresh(role)
            return role_to_type(role)

    @strawberry.mutation
    def create_permission(
        self,
        info: strawberry.Info,
        input: CreatePermissionInput,
    ) -> PermissionType:
        code = clean_required_text(input.code, "El código del permiso").lower()
        name = clean_required_text(input.name, "El nombre del permiso")
        description = (
            input.description.strip()
            if input.description and input.description.strip()
            else None
        )

        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            existing = db.scalar(
                select(PermissionModel).where(PermissionModel.code == code)
            )
            if existing:
                raise GraphQLError("El código de permiso ya está registrado.")

            perm = PermissionModel(
                code=code,
                name=name,
                description=description,
                is_active=True,
            )
            db.add(perm)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError(
                    "El código de permiso ya está registrado."
                ) from exc

            db.refresh(perm)
            return permission_to_type(perm)

    @strawberry.mutation
    def assign_permission_to_role(
        self,
        info: strawberry.Info,
        input: AssignPermissionToRoleInput,
    ) -> RolePermissionType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            role_id = int(input.role_id)
            permission_id = int(input.permission_id)

            role = db.get(RoleModel, role_id)
            if role is None:
                raise GraphQLError("El rol no existe.")
            if not role.is_active:
                raise GraphQLError("El rol está inactivo.")

            permission = db.get(PermissionModel, permission_id)
            if permission is None:
                raise GraphQLError("El permiso no existe.")
            if not permission.is_active:
                raise GraphQLError("El permiso está inactivo.")

            existing_rp = db.scalar(
                select(RolePermissionModel).where(
                    RolePermissionModel.role_id == role_id,
                    RolePermissionModel.permission_id == permission_id,
                )
            )

            if existing_rp:
                if existing_rp.is_active:
                    raise GraphQLError(
                        "El permiso ya está asignado y activo para este rol."
                    )
                existing_rp.is_active = True
                db.commit()
                db.refresh(existing_rp)
                return role_permission_to_type(existing_rp)

            rp = RolePermissionModel(
                role_id=role_id,
                permission_id=permission_id,
                is_active=True,
            )
            db.add(rp)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError(
                    "No se pudo asignar el permiso al rol."
                ) from exc

            db.refresh(rp)
            return role_permission_to_type(rp)

    @strawberry.mutation
    def remove_permission_from_role(
        self,
        info: strawberry.Info,
        role_id: strawberry.ID,
        permission_id: strawberry.ID,
    ) -> bool:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            rp = db.scalar(
                select(RolePermissionModel).where(
                    RolePermissionModel.role_id == int(role_id),
                    RolePermissionModel.permission_id == int(permission_id),
                )
            )

            if rp is None or not rp.is_active:
                raise GraphQLError(
                    "El permiso no está asignado activamente a este rol."
                )

            rp.is_active = False
            db.commit()
            return True

    @strawberry.mutation
    def assign_role(
        self,
        info: strawberry.Info,
        input: AssignRoleInput,
    ) -> CompanyUserRoleType:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            company_user_id = int(input.company_user_id)
            role_id = int(input.role_id)

            company_user = db.get(CompanyUser, company_user_id)
            if company_user is None:
                raise GraphQLError("La membresía de usuario no existe.")
            if not company_user.is_active:
                raise GraphQLError("La membresía de usuario está inactiva.")

            validar_acceso(
                db,
                actor_id,
                "roles.write",
                target_company_id=company_user.company_id,
            )

            role = db.get(RoleModel, role_id)
            if role is None:
                raise GraphQLError("El rol no existe.")
            if not role.is_active:
                raise GraphQLError("El rol está inactivo.")

            active_roles = db.scalars(
                select(CompanyUserRoleModel).where(
                    CompanyUserRoleModel.company_user_id == company_user_id,
                    CompanyUserRoleModel.is_active.is_(True),
                )
            ).all()

            for ar in active_roles:
                if ar.role_id != role_id:
                    ar.is_active = False

            target_cur = db.scalar(
                select(CompanyUserRoleModel).where(
                    CompanyUserRoleModel.company_user_id == company_user_id,
                    CompanyUserRoleModel.role_id == role_id,
                )
            )

            if target_cur:
                target_cur.is_active = True
            else:
                target_cur = CompanyUserRoleModel(
                    company_user_id=company_user_id,
                    role_id=role_id,
                    is_active=True,
                )
                db.add(target_cur)

            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError("No se pudo asignar el rol a la membresía.") from exc

            db.refresh(target_cur)
            return company_user_role_to_type(target_cur)

    @strawberry.mutation
    def set_role_permissions(
        self,
        input: SetRolePermissionsInput,
        info: strawberry.Info,
    ) -> Optional[RolePermissionUpdateType]:
        with SessionLocal() as db:
            actor_id = leer_actor(db, info)
            validar_acceso(db, actor_id, "roles.write")

            try:
                role, deseados = validar_propuesta(
                    db, input.role_id, input.permission_ids
                )
                plan = calcular_plan(db, role, deseados)
                aplicar_plan(db, plan)
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise GraphQLError(
                    "No se pudo aplicar la configuración; "
                    "no se guardó ningún cambio."
                ) from exc
            except Exception:
                db.rollback()
                raise

            return RolePermissionUpdateType(
                role=role_to_type(plan.role),
                activated=[permission_to_type(p) for p in plan.to_activate],
                deactivated=[permission_to_type(p) for p in plan.to_deactivate],
                unchanged=[permission_to_type(p) for p in plan.unchanged],
                final_count=plan.final_count,
                changed=plan.changed,
            )



# =========================================================
# SCHEMA
# =========================================================

schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,

    config=StrawberryConfig(
        scalar_map={
            datetime: strawberry.scalar(
                name="DateTime",

                description=(
                    "Fecha y hora en formato ISO-8601. "
                    "Los valores guardados son UTC; sin zona se toman como UTC."
                ),

                serialize=lambda value: (
                    value.isoformat() + "Z"
                    if value.tzinfo is None
                    else value.isoformat()
                ),

                parse_value=lambda value: (
                    datetime.fromisoformat(
                        value
                    )
                ),
            )
        }
    ),
)
