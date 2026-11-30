"""Series financieras diarias para las gráficas (Unidad III, Actividad 4).

Una serie es un punto por día del período con los ingresos, los egresos, el
neto y el saldo acumulado al final de ese día.  No se guarda nada: se calcula
en cada consulta a partir de los movimientos, igual que los balances.

Reglas (sección 4.1 de la guía):
- Cada día del período aparece una vez, en orden ascendente, aunque valga 0.
- net = totalIncome - totalExpense.
- El primer saldo parte de openingBalance y cada día suma su net.
- El último saldo coincide con closingBalance de accountBalance/generalBalance.
- Importes con Decimal (nunca float); los movimientos inactivos no cuentan.
- La fecha es transactionDate (UTC); captured_at no se usa.

Dónde se hace cada cosa:
- El período se valida en balances.limites_periodo (fromDate <= toDate) y aquí
  (máximo MAX_DIAS días por consulta).
- Los movimientos se agrupan por día en MySQL: SUM + CASE ... GROUP BY
  DATE(transaction_date), filtrando por empresa (y cuenta) en el WHERE.
- Saldo inicial y final salen de balances.calcular_balances, la misma función
  de accountBalance y generalBalance: la gráfica no puede contar otra historia.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from graphql import GraphQLError
from sqlalchemy import Numeric, and_, case, func, select
from sqlalchemy.orm import Session

from app.balances import CERO, MONEDA, _dinero, calcular_balances, limites_periodo
from app.financial_models import Account, Transaction

# Un año y un día: suficiente para cualquier gráfica diaria legible.
MAX_DIAS = 366


@dataclass
class PuntoFinanciero:
    fecha: date
    ingresos: Decimal
    egresos: Decimal
    neto: Decimal
    saldo: Decimal


@dataclass
class SerieFinanciera:
    company_id: int
    from_date: date
    to_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    account_id: Optional[int] = None
    account_name: Optional[str] = None
    currency: str = MONEDA
    puntos: list[PuntoFinanciero] = field(default_factory=list)


class CuentaNoDisponible(Exception):
    """La cuenta no existe o es de otra empresa (se responde igual en ambos casos)."""


def validar_periodo_serie(from_date: date, to_date: date) -> None:
    limites_periodo(from_date, to_date)  # fromDate <= toDate
    dias = (to_date - from_date).days + 1
    if dias > MAX_DIAS:
        raise GraphQLError(
            f"El período de una gráfica no puede pasar de {MAX_DIAS} días "
            f"(se pidieron {dias})."
        )


def _movimientos_por_dia(
    db: Session,
    company_id: int,
    from_date: date,
    to_date: date,
    account_id: Optional[int],
) -> dict[date, tuple[Decimal, Decimal]]:
    """{día: (ingresos, egresos)} solo de los días que tienen movimientos activos."""
    inicio, fin = limites_periodo(from_date, to_date)
    dia = func.date(Transaction.transaction_date)

    def suma(tipo: str):
        return func.coalesce(
            func.sum(
                case((Transaction.transaction_type == tipo, Transaction.amount), else_=0)
            ),
            0,
        ).cast(Numeric(20, 2))

    stmt = (
        select(dia, suma("INCOME"), suma("EXPENSE"))
        .join(Account, Account.id == Transaction.account_id)
        .where(
            Account.company_id == company_id,
            Transaction.is_active.is_(True),
            and_(
                Transaction.transaction_date >= inicio,
                Transaction.transaction_date < fin,
            ),
        )
        .group_by(dia)
        .order_by(dia)
    )
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)

    resultado: dict[date, tuple[Decimal, Decimal]] = {}
    for valor_dia, ingresos, egresos in db.execute(stmt):
        if isinstance(valor_dia, str):  # algunos drivers devuelven 'YYYY-MM-DD'
            valor_dia = date.fromisoformat(valor_dia)
        resultado[valor_dia] = (_dinero(ingresos), _dinero(egresos))
    return resultado


def _armar_puntos(
    from_date: date,
    to_date: date,
    apertura: Decimal,
    por_dia: dict[date, tuple[Decimal, Decimal]],
) -> list[PuntoFinanciero]:
    """Un punto por día; los días sin movimientos valen 0.00 y conservan el saldo."""
    puntos = []
    saldo = apertura
    dia = from_date
    while dia <= to_date:
        ingresos, egresos = por_dia.get(dia, (CERO, CERO))
        neto = ingresos - egresos
        saldo = saldo + neto
        puntos.append(PuntoFinanciero(dia, ingresos, egresos, neto, saldo))
        dia += timedelta(days=1)
    return puntos


def serie_de_cuenta(
    db: Session, company_id: int, account_id: int, from_date: date, to_date: date
) -> SerieFinanciera:
    validar_periodo_serie(from_date, to_date)
    # La empresa sale del token: una cuenta ajena no aparece en el resultado.
    balances = calcular_balances(db, company_id, from_date, to_date, account_id=account_id)
    if not balances:
        raise CuentaNoDisponible()
    balance = balances[0]

    por_dia = _movimientos_por_dia(db, company_id, from_date, to_date, account_id)
    return SerieFinanciera(
        company_id=company_id,
        account_id=balance.account_id,
        account_name=balance.account_name,
        from_date=from_date,
        to_date=to_date,
        opening_balance=balance.opening_balance,
        closing_balance=balance.closing_balance,
        puntos=_armar_puntos(from_date, to_date, balance.opening_balance, por_dia),
    )


def serie_de_empresa(
    db: Session, company_id: int, from_date: date, to_date: date
) -> SerieFinanciera:
    validar_periodo_serie(from_date, to_date)
    balances = calcular_balances(db, company_id, from_date, to_date)
    apertura = sum((b.opening_balance for b in balances), CERO)
    cierre = sum((b.closing_balance for b in balances), CERO)

    por_dia = _movimientos_por_dia(db, company_id, from_date, to_date, None)
    return SerieFinanciera(
        company_id=company_id,
        from_date=from_date,
        to_date=to_date,
        opening_balance=apertura,
        closing_balance=cierre,
        puntos=_armar_puntos(from_date, to_date, apertura, por_dia),
    )
