"""Conjunto de VISUALIZACIÓN de la Unidad III, Actividad 4 (sin base de datos).

Este módulo solo arma la lista de movimientos y calcula los resultados
esperados con Decimal.  No toca MySQL: lo usan
- scripts/preparar_demo_u3a4.py, que inserta los movimientos, y
- tests/test_unidad3_actividad4.py, que compara la API contra lo esperado.

Reglas del generador (semilla fija SEMILLA, siempre produce lo mismo):
- Período principal: 1 al 30 de noviembre de 2026 (30 días).
- Los domingos (1, 8, 15, 22 y 29 de nov.) no hay movimientos.
- Los demás días (25) llevan de 1 a 3 movimientos.
- "Inversiones" no se mueve del 8 al 21 de noviembre (subperíodo vacío).
- Importes en centavos enteros -> Decimal con dos decimales, por rangos:
    Banco Operativo   ingreso 4,000.00 a 28,000.00 | egreso 1,500.00 a 16,000.00
    Caja Chica        ingreso   150.00 a  3,500.00 | egreso    80.00 a  2,200.00
    Tarjeta Crédito   ingreso   300.00 a  1,500.00 | egreso   600.00 a  6,500.00
    Inversiones       ingreso   200.00 a  2,500.00 | egreso 1,000.00 a  5,000.00
- Hora de operación entre 09:00 y 18:59 UTC.
- 6 movimientos anteriores al período (25 al 31 de octubre) y 1 movimiento
  INACTIVO dentro del período (no debe aparecer en ninguna gráfica).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

SEMILLA = 20261130
DESDE = date(2026, 11, 1)
HASTA = date(2026, 11, 30)
CENTAVO = Decimal("0.01")
CERO = Decimal("0.00")

EMPRESA = "Comercializadora Demo Gráficas S.A."  # ficticia

# nombre, tipo de cuenta
CUENTAS = [
    ("Banco Operativo", "DEBIT"),
    ("Caja Chica", "CASH"),
    ("Tarjeta Crédito", "CREDIT"),
    ("Inversiones", "INVESTMENT"),
]

CONCEPTOS = {
    "INCOME": ["Ventas de mostrador", "Servicios de consultoría", "Rendimientos"],
    "EXPENSE": ["Renta de local", "Nómina", "Papelería y suministros"],
}

# Probabilidad de que un movimiento de la cuenta sea ingreso.
PROB_INGRESO = {
    "Banco Operativo": 0.60,
    "Caja Chica": 0.50,
    "Tarjeta Crédito": 0.15,
    "Inversiones": 0.70,
}

# Rangos de importe en centavos: (mínimo, máximo).
RANGOS = {
    ("Banco Operativo", "INCOME"): (400_000, 2_800_000),
    ("Banco Operativo", "EXPENSE"): (150_000, 1_600_000),
    ("Caja Chica", "INCOME"): (15_000, 350_000),
    ("Caja Chica", "EXPENSE"): (8_000, 220_000),
    ("Tarjeta Crédito", "INCOME"): (30_000, 150_000),
    ("Tarjeta Crédito", "EXPENSE"): (60_000, 650_000),
    ("Inversiones", "INCOME"): (20_000, 250_000),
    ("Inversiones", "EXPENSE"): (100_000, 500_000),
}

# Peso de cada cuenta al elegir a quién toca el movimiento.
PESOS = {"Banco Operativo": 4, "Caja Chica": 3, "Tarjeta Crédito": 3, "Inversiones": 2}

# Subperíodo sin movimientos de Inversiones.
INVERSIONES_SIN_MOVIMIENTO = (date(2026, 11, 8), date(2026, 11, 21))

# Movimientos anteriores al período (saldo inicial), fijos.
ANTERIORES = [
    ("Banco Operativo", date(2026, 10, 25), "INCOME", "Servicios de consultoría", "45000.00"),
    ("Banco Operativo", date(2026, 10, 30), "EXPENSE", "Renta de local", "12000.00"),
    ("Caja Chica", date(2026, 10, 26), "INCOME", "Ventas de mostrador", "5500.00"),
    ("Tarjeta Crédito", date(2026, 10, 28), "EXPENSE", "Papelería y suministros", "2800.00"),
    ("Inversiones", date(2026, 10, 27), "INCOME", "Rendimientos", "20000.00"),
    ("Caja Chica", date(2026, 10, 31), "EXPENSE", "Papelería y suministros", "450.00"),
]

# Movimiento inactivo dentro del período: si se contara, Banco cambiaría mucho.
INACTIVO = ("Banco Operativo", date(2026, 11, 10), "INCOME", "Ventas de mostrador", "99999.99")


@dataclass(frozen=True)
class Movimiento:
    cuenta: str
    fecha: datetime  # UTC
    tipo: str  # INCOME | EXPENSE
    concepto: str
    importe: Decimal
    activo: bool = True
    descripcion: str = ""


def _dias(desde: date, hasta: date):
    dia = desde
    while dia <= hasta:
        yield dia
        dia += timedelta(days=1)


def generar() -> list[Movimiento]:
    """Lista completa (anteriores + período + inactivo), siempre la misma."""
    rng = random.Random(SEMILLA)
    movimientos: list[Movimiento] = []

    for cuenta, dia, tipo, concepto, importe in ANTERIORES:
        movimientos.append(Movimiento(
            cuenta, datetime.combine(dia, datetime.min.time()).replace(hour=12),
            tipo, concepto, Decimal(importe), True, "Saldo previo al período"))

    for dia in _dias(DESDE, HASTA):
        if dia.weekday() == 6:  # domingo: día sin movimientos
            continue
        cuentas = [c for c, _ in CUENTAS]
        if INVERSIONES_SIN_MOVIMIENTO[0] <= dia <= INVERSIONES_SIN_MOVIMIENTO[1]:
            cuentas.remove("Inversiones")
        pesos = [PESOS[c] for c in cuentas]
        for _ in range(rng.randint(1, 3)):
            cuenta = rng.choices(cuentas, weights=pesos)[0]
            tipo = "INCOME" if rng.random() < PROB_INGRESO[cuenta] else "EXPENSE"
            minimo, maximo = RANGOS[(cuenta, tipo)]
            importe = (Decimal(rng.randint(minimo, maximo)) * CENTAVO).quantize(CENTAVO)
            concepto = rng.choice(CONCEPTOS[tipo])
            hora = datetime.combine(dia, datetime.min.time()).replace(
                hour=rng.randint(9, 18), minute=rng.randint(0, 59))
            movimientos.append(Movimiento(cuenta, hora, tipo, concepto, importe, True, concepto))

    cuenta, dia, tipo, concepto, importe = INACTIVO
    movimientos.append(Movimiento(
        cuenta, datetime.combine(dia, datetime.min.time()).replace(hour=12),
        tipo, concepto, Decimal(importe), False, "Movimiento cancelado (inactivo)"))
    return movimientos


# ---------------------------------------------------------------------------
# Resultados esperados (sumas con Decimal, sin MySQL ni API)
# ---------------------------------------------------------------------------

def _en_periodo(m: Movimiento, desde: date, hasta: date) -> bool:
    return desde <= m.fecha.date() <= hasta


def esperado_por_cuenta(movs, desde: date = DESDE, hasta: date = HASTA) -> dict:
    """{cuenta: dict(opening, income, expense, profit, closing, in_red)}"""
    resultado = {}
    for cuenta, _ in CUENTAS:
        activos = [m for m in movs if m.activo and m.cuenta == cuenta]
        def signo(m):
            return m.importe if m.tipo == "INCOME" else -m.importe
        apertura = sum((signo(m) for m in activos if m.fecha.date() < desde), CERO)
        ingresos = sum((m.importe for m in activos
                        if _en_periodo(m, desde, hasta) and m.tipo == "INCOME"), CERO)
        egresos = sum((m.importe for m in activos
                       if _en_periodo(m, desde, hasta) and m.tipo == "EXPENSE"), CERO)
        cierre = apertura + ingresos - egresos
        resultado[cuenta] = {
            "opening": apertura, "income": ingresos, "expense": egresos,
            "profit": ingresos - egresos, "closing": cierre, "in_red": cierre < 0,
        }
    return resultado


def esperado_general(movs, desde: date = DESDE, hasta: date = HASTA) -> dict:
    por_cuenta = esperado_por_cuenta(movs, desde, hasta)
    total = {k: sum((c[k] for c in por_cuenta.values()), CERO)
             for k in ("opening", "income", "expense", "profit", "closing")}
    total["in_red"] = total["closing"] < 0
    total["accounts_in_red"] = sum(1 for c in por_cuenta.values() if c["in_red"])
    return total


def serie_esperada(movs, desde: date = DESDE, hasta: date = HASTA, cuenta: str | None = None):
    """[(día, ingresos, egresos, neto, saldo)] con un punto por día."""
    activos = [m for m in movs if m.activo and (cuenta is None or m.cuenta == cuenta)]
    saldo = sum(((m.importe if m.tipo == "INCOME" else -m.importe)
                 for m in activos if m.fecha.date() < desde), CERO)
    puntos = []
    for dia in _dias(desde, hasta):
        ing = sum((m.importe for m in activos if m.fecha.date() == dia and m.tipo == "INCOME"), CERO)
        egr = sum((m.importe for m in activos if m.fecha.date() == dia and m.tipo == "EXPENSE"), CERO)
        saldo += ing - egr
        puntos.append((dia, ing, egr, ing - egr, saldo))
    return puntos


def comprobar_condiciones(movs) -> dict:
    """Verifica los mínimos de la sección 5.2; lanza AssertionError si falta algo."""
    en_periodo = [m for m in movs if m.activo and _en_periodo(m, DESDE, HASTA)]
    dias_con_mov = {m.fecha.date() for m in en_periodo}
    dias_vacios = [d for d in _dias(DESDE, HASTA) if d not in dias_con_mov]
    anteriores = [m for m in movs if m.activo and m.fecha.date() < DESDE]
    inactivos = [m for m in movs if not m.activo]
    por_dia_tipos: dict[date, set] = {}
    for m in en_periodo:
        por_dia_tipos.setdefault(m.fecha.date(), set()).add(m.tipo)
    dias_mixtos = sorted(d for d, tipos in por_dia_tipos.items() if len(tipos) == 2)
    por_cuenta = esperado_por_cuenta(movs)
    general = esperado_general(movs)
    conceptos_usados = {t: {m.concepto for m in en_periodo if m.tipo == t}
                        for t in ("INCOME", "EXPENSE")}
    inv_sub = [m for m in en_periodo if m.cuenta == "Inversiones"
               and INVERSIONES_SIN_MOVIMIENTO[0] <= m.fecha.date() <= INVERSIONES_SIN_MOVIMIENTO[1]]

    assert len(en_periodo) >= 40, len(en_periodo)
    assert len(dias_con_mov) >= 20, len(dias_con_mov)
    assert len(dias_vacios) >= 3, dias_vacios
    assert len(anteriores) >= 5
    assert len(inactivos) >= 1
    assert dias_mixtos, "falta un día con ingresos y egresos"
    assert any(c["in_red"] for c in por_cuenta.values()), "ninguna cuenta termina en rojo"
    assert general["closing"] > 0, "el saldo general final debe ser positivo"
    assert not inv_sub, "Inversiones debe quedar sin movimientos en su subperíodo"
    assert {m.cuenta for m in en_periodo} == {c for c, _ in CUENTAS}, "una cuenta sin movimientos"
    assert all(len(v) >= 2 for v in conceptos_usados.values()), conceptos_usados

    return {
        "activos_en_periodo": len(en_periodo),
        "dias_con_movimientos": len(dias_con_mov),
        "dias_vacios": dias_vacios,
        "anteriores": len(anteriores),
        "inactivos": len(inactivos),
        "dias_mixtos": dias_mixtos,
        "por_cuenta": por_cuenta,
        "general": general,
        "conceptos_usados": conceptos_usados,
    }
