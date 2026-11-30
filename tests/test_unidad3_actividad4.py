"""Unidad III, Actividad 4 - Series financieras para las gráficas.

accountFinancialSeries y companyFinancialSeries, siempre con el token en
Authorization.  Los resultados esperados del conjunto de control están
escritos a mano (tabla de la sección 5.1 de la guía); los del conjunto de
visualización salen de scripts/datos_graficas.py, que suma con Decimal sin
usar MySQL ni la API.

Cada corrida crea sus propias empresas y personas (sufijo aleatorio) y las
borra al terminar: no depende de los datos de demo.

Casos automatizados: G01, G02, G03, G04, G05, G06, G07, G08, G09 y G10, más
las reglas de la serie (un punto por día, inactivos fuera, período inválido).
"""
import uuid
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

import datos_graficas as dg
from app.database import Base, SessionLocal, engine
from app.financial_models import Account, AccountConcept, Concept, Transaction
from app.models import Company, CompanyUser, CompanyUserRoleModel, RoleModel, User
from app.schema import schema
from app.security import hash_password
from app.seed import seed_permissions, seed_role_permissions, seed_roles

PASSWORD = "Secreto123!"
PERIODO = {"from": "2026-10-26", "to": "2026-10-30"}

LOGIN = "mutation($input: LoginInput!) { login(input: $input) { token } }"

PUNTOS = "points { date totalIncome totalExpense net balance }"

SERIE_CUENTA = f"""
query($accountId: ID!, $from: Date!, $to: Date!) {{
  accountFinancialSeries(accountId: $accountId, fromDate: $from, toDate: $to) {{
    accountId accountName currency fromDate toDate openingBalance closingBalance
    {PUNTOS}
  }}
  accountBalance(accountId: $accountId, fromDate: $from, toDate: $to) {{
    closingBalance isInRed
  }}
}}
"""

SOLO_SERIE_CUENTA = f"""
query($accountId: ID!, $from: Date!, $to: Date!) {{
  accountFinancialSeries(accountId: $accountId, fromDate: $from, toDate: $to) {{
    accountName openingBalance closingBalance {PUNTOS}
  }}
}}
"""

SERIE_EMPRESA = f"""
query($from: Date!, $to: Date!) {{
  companyFinancialSeries(fromDate: $from, toDate: $to) {{
    companyId currency fromDate toDate openingBalance closingBalance
    {PUNTOS}
  }}
  generalBalance(fromDate: $from, toDate: $to) {{
    openingBalance totalIncome totalExpense closingBalance accountsInRed
    accounts {{ accountId accountName openingBalance closingBalance isInRed }}
  }}
}}
"""

CREATE_TX = """
mutation($input: CreateTransactionInput!) { createTransaction(input: $input) { id } }
"""


class FakeRequest:
    def __init__(self, token=None):
        self.headers = {}
        if token is not None:
            self.headers["authorization"] = f"Bearer {token}"


def ejecutar(query, variables=None, token=None):
    return schema.execute_sync(
        query, variable_values=variables or {}, context_value={"request": FakeRequest(token)}
    )


def token_de(correo):
    res = ejecutar(LOGIN, {"input": {"email": correo, "password": PASSWORD}})
    assert res.errors is None, res.errors
    return res.data["login"]["token"]


def serie_cuenta(token, cuenta_id, desde=PERIODO["from"], hasta=PERIODO["to"]):
    res = ejecutar(SERIE_CUENTA, {"accountId": str(cuenta_id), "from": desde, "to": hasta}, token)
    assert res.errors is None, res.errors
    return res.data["accountFinancialSeries"], res.data["accountBalance"]


def serie_empresa(token, desde=PERIODO["from"], hasta=PERIODO["to"]):
    res = ejecutar(SERIE_EMPRESA, {"from": desde, "to": hasta}, token)
    assert res.errors is None, res.errors
    return res.data["companyFinancialSeries"], res.data["generalBalance"]


def tabla(serie):
    """Los puntos como tuplas (fecha, ingresos, egresos, net, saldo)."""
    return [
        (p["date"], p["totalIncome"], p["totalExpense"], p["net"], p["balance"])
        for p in serie["points"]
    ]


# ---------------------------------------------------------------------------
# Datos: control (Empresa A), cuenta ajena (Empresa B) y visualización (Empresa V)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def datos():
    Base.metadata.create_all(engine)
    seed_roles()
    seed_permissions()
    seed_role_permissions()

    suf = uuid.uuid4().hex[:8]
    creados = {"users": [], "cus": [], "companies": []}
    ids = {}

    with SessionLocal() as db:
        roles = {r.code: r.id for r in db.scalars(select(RoleModel)).all()}

        def empresa(nombre):
            e = Company(name=f"{nombre} {suf}", is_active=True)
            db.add(e)
            db.flush()
            creados["companies"].append(e.id)
            return e

        def persona(clave, rol, emp):
            correo = f"{clave}_{suf}@actividad15.com"
            user = User(name=clave, email=correo,
                        password_hash=hash_password(PASSWORD), is_active=True)
            db.add(user)
            db.flush()
            cu = CompanyUser(company_id=emp.id, user_id=user.id,
                             is_admin=(rol == "ADMINISTRADOR"), is_active=True)
            db.add(cu)
            db.flush()
            db.add(CompanyUserRoleModel(company_user_id=cu.id, role_id=roles[rol], is_active=True))
            creados["users"].append(user.id)
            creados["cus"].append(cu.id)
            ids[clave] = {"correo": correo, "userId": user.id}

        def concepto(emp, tipo, nombre):
            c = Concept(company_id=emp.id, concept_type=tipo, name=nombre)
            db.add(c)
            db.flush()
            return c

        def cuenta(emp, nombre, conceptos=(), tipo="DEBIT"):
            c = Account(company_id=emp.id, account_type=tipo, name=nombre)
            db.add(c)
            db.flush()
            for con in conceptos:
                db.add(AccountConcept(account_id=c.id, concept_id=con.id))
            db.flush()
            return c

        def movimiento(c, con, tipo, monto, fecha, activo=True, capturista=None):
            db.add(Transaction(
                account_id=c.id, concept_id=con.id, transaction_type=tipo,
                amount=Decimal(monto), transaction_date=fecha, is_active=activo,
                captured_by=capturista))

        # --- Empresa A: datos de control de la sección 5.1 ---------------
        emp_a = empresa("Empresa U3A4 A")
        persona("ana", "ADMINISTRADOR", emp_a)
        persona("pedro", "CONSULTA", emp_a)
        ing_a = concepto(emp_a, "INCOME", "Ingreso")
        egr_a = concepto(emp_a, "EXPENSE", "Egreso")
        banco = cuenta(emp_a, "Banco", [ing_a, egr_a])
        caja = cuenta(emp_a, "Caja", [ing_a, egr_a])
        ahorro = cuenta(emp_a, "Ahorro")
        ids.update(banco=banco.id, caja=caja.id, ahorro=ahorro.id,
                   ingresoA=ing_a.id, empresaA=emp_a.id)
        ana = ids["ana"]["userId"]
        for c, con, tipo, monto, dia in [
            (banco, ing_a, "INCOME", "1000.00", 25),
            (banco, ing_a, "INCOME", "3000.00", 26),
            (banco, egr_a, "EXPENSE", "1200.00", 27),
            (banco, egr_a, "EXPENSE", "1000.00", 28),
            (caja, ing_a, "INCOME", "500.00", 26),
            (caja, egr_a, "EXPENSE", "700.00", 29),
        ]:
            movimiento(c, con, tipo, monto, datetime(2026, 10, dia, 12), capturista=ana)
        # Inactivo dentro del período: no debe mover ninguna serie.
        movimiento(banco, ing_a, "INCOME", "9999.99", datetime(2026, 10, 27, 15),
                   activo=False, capturista=ana)

        # --- Empresa B: la cuenta ajena (G09) ------------------------------
        emp_b = empresa("Empresa U3A4 B")
        persona("adminb", "ADMINISTRADOR", emp_b)
        ing_b = concepto(emp_b, "INCOME", "Ingreso")
        secreta = cuenta(emp_b, "Cuenta Secreta B", [ing_b])
        ids["ajena"] = secreta.id
        movimiento(secreta, ing_b, "INCOME", "777.77", datetime(2026, 10, 27, 12),
                   capturista=ids["adminb"]["userId"])

        # --- Empresa V: conjunto de visualización (datos_graficas.py) -----
        emp_v = empresa("Empresa U3A4 V")
        persona("gabriela", "ADMINISTRADOR", emp_v)
        conceptos_v = {
            nombre: concepto(emp_v, tipo, nombre)
            for tipo, nombres in dg.CONCEPTOS.items() for nombre in nombres
        }
        cuentas_v = {
            nombre: cuenta(emp_v, nombre, conceptos_v.values(), tipo)
            for nombre, tipo in dg.CUENTAS
        }
        ids["cuentasV"] = {n: c.id for n, c in cuentas_v.items()}
        for mov in dg.generar():
            movimiento(cuentas_v[mov.cuenta], conceptos_v[mov.concepto], mov.tipo,
                       mov.importe, mov.fecha, mov.activo, ids["gabriela"]["userId"])
        db.commit()

    yield ids

    with SessionLocal() as db:
        cuentas = db.scalars(select(Account.id).where(
            Account.company_id.in_(creados["companies"]))).all()
        db.query(Transaction).filter(Transaction.account_id.in_(cuentas)).delete(
            synchronize_session=False)
        db.query(AccountConcept).filter(AccountConcept.account_id.in_(cuentas)).delete(
            synchronize_session=False)
        db.query(Account).filter(Account.id.in_(cuentas)).delete(synchronize_session=False)
        db.query(Concept).filter(Concept.company_id.in_(creados["companies"])).delete(
            synchronize_session=False)
        db.query(CompanyUserRoleModel).filter(
            CompanyUserRoleModel.company_user_id.in_(creados["cus"])).delete(
            synchronize_session=False)
        db.query(CompanyUser).filter(CompanyUser.id.in_(creados["cus"])).delete(
            synchronize_session=False)
        db.query(User).filter(User.id.in_(creados["users"])).delete(synchronize_session=False)
        db.query(Company).filter(Company.id.in_(creados["companies"])).delete(
            synchronize_session=False)
        db.commit()


# ---------------------------------------------------------------------------
# G01 a G04: conjunto de control, 26 al 30 de octubre
# ---------------------------------------------------------------------------

def test_g01_banco_termina_en_1800_y_coincide_con_account_balance(datos):
    serie, balance = serie_cuenta(token_de(datos["ana"]["correo"]), datos["banco"])
    assert serie["accountName"] == "Banco"
    assert serie["currency"] == "MXN"
    assert serie["openingBalance"] == "1000.00"
    assert tabla(serie) == [
        ("2026-10-26", "3000.00", "0.00", "3000.00", "4000.00"),
        ("2026-10-27", "0.00", "1200.00", "-1200.00", "2800.00"),
        ("2026-10-28", "0.00", "1000.00", "-1000.00", "1800.00"),
        ("2026-10-29", "0.00", "0.00", "0.00", "1800.00"),
        ("2026-10-30", "0.00", "0.00", "0.00", "1800.00"),
    ]
    assert serie["points"][-1]["balance"] == serie["closingBalance"] == "1800.00"
    assert balance["closingBalance"] == "1800.00"


def test_g02_caja_termina_en_menos_200_y_en_rojo(datos):
    serie, balance = serie_cuenta(token_de(datos["ana"]["correo"]), datos["caja"])
    assert [p["balance"] for p in serie["points"]] == [
        "500.00", "500.00", "500.00", "-200.00", "-200.00"]
    assert serie["closingBalance"] == balance["closingBalance"] == "-200.00"
    assert balance["isInRed"] is True


def test_g03_ahorro_sin_movimientos_da_ceros_en_cada_dia(datos):
    serie, balance = serie_cuenta(token_de(datos["ana"]["correo"]), datos["ahorro"])
    assert len(serie["points"]) == 5
    assert all(
        (p["totalIncome"], p["totalExpense"], p["net"], p["balance"]) == ("0.00",) * 4
        for p in serie["points"]
    )
    assert serie["closingBalance"] == balance["closingBalance"] == "0.00"


def test_g04_serie_global_termina_en_1600_como_la_tabla_de_la_guia(datos):
    serie, general = serie_empresa(token_de(datos["ana"]["correo"]))
    assert serie["companyId"] == str(datos["empresaA"])
    assert serie["openingBalance"] == general["openingBalance"] == "1000.00"
    assert tabla(serie) == [
        ("2026-10-26", "3500.00", "0.00", "3500.00", "4500.00"),
        ("2026-10-27", "0.00", "1200.00", "-1200.00", "3300.00"),
        ("2026-10-28", "0.00", "1000.00", "-1000.00", "2300.00"),
        ("2026-10-29", "0.00", "700.00", "-700.00", "1600.00"),
        ("2026-10-30", "0.00", "0.00", "0.00", "1600.00"),
    ]
    assert serie["closingBalance"] == general["closingBalance"] == "1600.00"


# ---------------------------------------------------------------------------
# G05 y G06
# ---------------------------------------------------------------------------

def test_g05_cambiar_el_periodo_cambia_los_puntos_y_el_cierre(datos):
    token = token_de(datos["ana"]["correo"])
    corto, general = serie_empresa(token, "2026-10-26", "2026-10-28")
    assert [p["date"] for p in corto["points"]] == ["2026-10-26", "2026-10-27", "2026-10-28"]
    assert corto["closingBalance"] == general["closingBalance"] == "2300.00"

    # Empezar el 28 lleva al saldo inicial lo que pasó antes.
    tarde, general = serie_empresa(token, "2026-10-28", "2026-10-30")
    assert tarde["openingBalance"] == general["openingBalance"] == "3300.00"
    assert tarde["points"][-1]["balance"] == "1600.00"


def test_g06_suma_de_cierres_por_cuenta_igual_al_cierre_general(datos):
    _, general = serie_empresa(token_de(datos["ana"]["correo"]))
    nombres = sorted(a["accountName"] for a in general["accounts"])
    assert nombres == ["Ahorro", "Banco", "Caja"]
    suma = sum(Decimal(a["closingBalance"]) for a in general["accounts"])
    assert suma == Decimal(general["closingBalance"]) == Decimal("1600.00")
    en_rojo = [a["accountName"] for a in general["accounts"] if a["isInRed"]]
    assert en_rojo == ["Caja"] and general["accountsInRed"] == 1


# ---------------------------------------------------------------------------
# G07 a G09: acceso
# ---------------------------------------------------------------------------

def test_g07_consulta_ve_las_series_pero_no_registra_movimientos(datos):
    token = token_de(datos["pedro"]["correo"])
    serie, _ = serie_cuenta(token, datos["banco"])
    assert serie["closingBalance"] == "1800.00"
    global_, _ = serie_empresa(token)
    assert global_["closingBalance"] == "1600.00"

    res = ejecutar(CREATE_TX, {"input": {
        "accountId": str(datos["banco"]), "conceptId": str(datos["ingresoA"]),
        "transactionType": "INCOME", "amount": "10.00",
        "transactionDate": "2026-10-30T12:00:00Z"}}, token)
    assert res.errors and "transactions.write" in res.errors[0].message
    serie, _ = serie_cuenta(token, datos["banco"])
    assert serie["closingBalance"] == "1800.00"


@pytest.mark.parametrize("token", [None, "no.es.un.jwt", "Bearer-mal-formado"])
def test_g08_sin_token_o_token_invalido_no_hay_datos(datos, token):
    variables = {"accountId": str(datos["banco"]), **PERIODO}
    for query, vars_ in ((SOLO_SERIE_CUENTA, variables), (SERIE_EMPRESA, PERIODO)):
        res = ejecutar(query, vars_, token)
        assert res.errors
        assert res.data is None
        assert res.errors[0].message in ("Falta el token", "El token no es válido")


def test_g09_cuenta_de_otra_empresa_se_rechaza_sin_revelar_nada(datos):
    token = token_de(datos["ana"]["correo"])
    ajena = ejecutar(SOLO_SERIE_CUENTA, {"accountId": str(datos["ajena"]), **PERIODO}, token)
    inexistente = ejecutar(SOLO_SERIE_CUENTA, {"accountId": "999999999", **PERIODO}, token)
    assert ajena.data is None and inexistente.data is None
    # Mismo mensaje para la ajena y la inexistente: no se sabe si existe.
    assert ajena.errors[0].message == inexistente.errors[0].message == "Cuenta no disponible."
    texto = str(ajena.errors[0].formatted)
    assert "Secreta" not in texto and "777.77" not in texto

    # La serie global de Ana no incluye nada de la Empresa B.
    serie, _ = serie_empresa(token)
    assert serie["closingBalance"] == "1600.00"


# ---------------------------------------------------------------------------
# G10: un movimiento nuevo cambia la barra y el saldo
# ---------------------------------------------------------------------------

def test_g10_nuevo_movimiento_cambia_barra_y_saldo(datos):
    token = token_de(datos["ana"]["correo"])
    res = ejecutar(CREATE_TX, {"input": {
        "accountId": str(datos["banco"]), "conceptId": str(datos["ingresoA"]),
        "transactionType": "INCOME", "amount": "500.00",
        "transactionDate": "2026-10-30T12:00:00Z",
        "idempotencyKey": f"g10-{uuid.uuid4().hex}"}}, token)
    assert res.errors is None, res.errors
    try:
        serie, balance = serie_cuenta(token, datos["banco"])
        assert serie["points"][-1]["totalIncome"] == "500.00"
        assert serie["points"][-1]["balance"] == balance["closingBalance"] == "2300.00"
        global_, general = serie_empresa(token)
        assert global_["points"][-1]["totalIncome"] == "500.00"
        assert global_["closingBalance"] == general["closingBalance"] == "2100.00"
    finally:
        with SessionLocal() as db:
            db.query(Transaction).filter(
                Transaction.id == int(res.data["createTransaction"]["id"])).delete()
            db.commit()


# ---------------------------------------------------------------------------
# Reglas de la serie (sección 4.1)
# ---------------------------------------------------------------------------

def test_fechas_invertidas_o_periodo_demasiado_largo_se_rechazan(datos):
    token = token_de(datos["ana"]["correo"])
    invertidas = ejecutar(SERIE_EMPRESA, {"from": "2026-10-30", "to": "2026-10-26"}, token)
    assert invertidas.errors[0].message == "fromDate no puede ser posterior a toDate."
    largo = ejecutar(SERIE_EMPRESA, {"from": "2020-01-01", "to": "2026-10-30"}, token)
    assert "no puede pasar de" in largo.errors[0].message


def test_un_solo_dia_da_un_solo_punto(datos):
    serie, _ = serie_cuenta(token_de(datos["ana"]["correo"]), datos["banco"],
                            "2026-10-27", "2026-10-27")
    assert tabla(serie) == [("2026-10-27", "0.00", "1200.00", "-1200.00", "2800.00")]


def test_conjunto_de_visualizacion_coincide_con_lo_esperado(datos):
    """30 puntos por serie, inactivo excluido y cierres iguales a los balances."""
    token = token_de(datos["gabriela"]["correo"])
    movs = dg.generar()
    desde, hasta = dg.DESDE.isoformat(), dg.HASTA.isoformat()

    serie, general = serie_empresa(token, desde, hasta)
    esperada = [
        (d.isoformat(), f"{i:.2f}", f"{e:.2f}", f"{n:.2f}", f"{s:.2f}")
        for d, i, e, n, s in dg.serie_esperada(movs)
    ]
    assert len(serie["points"]) == 30
    assert tabla(serie) == esperada
    g = dg.esperado_general(movs)
    assert serie["closingBalance"] == general["closingBalance"] == f"{g['closing']:.2f}"
    assert general["accountsInRed"] == g["accounts_in_red"] == 1

    for nombre, cuenta_id in datos["cuentasV"].items():
        serie_c, balance = serie_cuenta(token, cuenta_id, desde, hasta)
        esperado = dg.esperado_por_cuenta(movs)[nombre]
        assert serie_c["points"][-1]["balance"] == balance["closingBalance"] \
            == f"{esperado['closing']:.2f}"
        assert balance["isInRed"] is esperado["in_red"]

    # El movimiento inactivo de 99,999.99 del 10 de noviembre no aparece.
    dia_10 = next(p for p in serie["points"] if p["date"] == "2026-11-10")
    assert Decimal(dia_10["totalIncome"]) < Decimal("99999.99")
