"""Prepara (o restaura) los datos de la Unidad III, Actividad 4 (repetible).

1. Datos de CONTROL: restaura la demo de la Actividad 3 (preparar_demo_u3a3.py),
   que a su vez restaura la de balances: Empresa A con Banco, Caja y Ahorro y
   los 6 movimientos de la guía; Ana (ADMINISTRADOR), Luis (CONTADOR),
   María y José (CAPTURISTA) y Pedro (CONSULTA); Empresa B con "Cuenta Prueba B"
   (la cuenta ajena del caso G09).
2. Datos de VISUALIZACIÓN: empresa ficticia "Comercializadora Demo Gráficas S.A."
   con 4 cuentas, 6 conceptos y los movimientos de scripts/datos_graficas.py
   (semilla fija).  Cada corrida BORRA los movimientos de esa empresa y los
   vuelve a crear iguales.
3. Escribe scripts/ids_demo_u3a4.json (ignorado por Git) y variables/u3a4_*.json
   para GraphiQL.

Uso (desde ingresos/, con MySQL encendido):
    python scripts/preparar_demo_u3a4.py            # carga o restaura todo
    python scripts/preparar_demo_u3a4.py --esperado # solo imprime las tablas
                                                    # esperadas (no toca MySQL)
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import datos_graficas as dg  # noqa: E402

SALIDA = ROOT.parent / "variables"  # variables/ está en la raíz del repositorio
IDS_FILE = ROOT / "scripts" / "ids_demo_u3a4.json"

# Personas de la empresa de visualización (contraseña igual que la demo: Secreto123!).
PERSONAS_GRAFICAS = [
    ("gabriela", "Gabriela", "gabriela@actividad15.com", "ADMINISTRADOR"),
    ("carlos", "Carlos", "carlos@actividad15.com", "CONSULTA"),
]


def escribir(nombre, datos):
    SALIDA.mkdir(exist_ok=True)
    ruta = SALIDA / f"{nombre}.json"
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ruta.relative_to(ROOT.parent)


def m(valor: Decimal) -> str:
    """Importe con separador de miles y dos decimales: 1,234.50 / -200.00"""
    return f"{valor:,.2f}"


def tablas_esperadas() -> str:
    """Markdown con los totales esperados del conjunto de visualización."""
    movs = dg.generar()
    r = dg.comprobar_condiciones(movs)
    lineas = [
        "| Cuenta | Saldo inicial | Ingresos | Egresos | Profit | Saldo final | En rojo |",
        "|---|--:|--:|--:|--:|--:|---|",
    ]
    for cuenta, v in r["por_cuenta"].items():
        lineas.append(
            f"| {cuenta} | {m(v['opening'])} | {m(v['income'])} | {m(v['expense'])} | "
            f"{m(v['profit'])} | {m(v['closing'])} | {'Sí' if v['in_red'] else 'No'} |")
    g = r["general"]
    lineas.append(
        f"| **General** | **{m(g['opening'])}** | **{m(g['income'])}** | **{m(g['expense'])}** | "
        f"**{m(g['profit'])}** | **{m(g['closing'])}** | {'Sí' if g['in_red'] else 'No'} |")
    lineas += [
        "",
        f"- Movimientos activos en el período: {r['activos_en_periodo']}",
        f"- Días con movimientos: {r['dias_con_movimientos']} de 30",
        "- Días sin movimientos: " + ", ".join(d.strftime("%d/%m") for d in r["dias_vacios"]),
        f"- Movimientos anteriores al período: {r['anteriores']}",
        f"- Movimientos inactivos: {r['inactivos']}",
        "- Días con ingreso y egreso: " + ", ".join(d.strftime("%d/%m") for d in r["dias_mixtos"]),
        f"- Cuentas en rojo: {g['accounts_in_red']}",
        "",
        "Serie global esperada (companyFinancialSeries del 1 al 30 de noviembre):",
        "",
        "| Fecha | Ingresos | Egresos | Net | Saldo acumulado |",
        "|---|--:|--:|--:|--:|",
    ]
    for dia, ing, egr, neto, saldo in dg.serie_esperada(movs):
        lineas.append(f"| {dia:%d/%m} | {m(ing)} | {m(egr)} | {m(neto)} | {m(saldo)} |")
    lineas += [
        "",
        "Movimientos generados (activos e inactivo), en orden de fecha:",
        "",
        "| # | Fecha (UTC) | Cuenta | Tipo | Concepto | Importe | Activo |",
        "|--:|---|---|---|---|--:|---|",
    ]
    for i, mov in enumerate(sorted(movs, key=lambda x: x.fecha), 1):
        lineas.append(
            f"| {i} | {mov.fecha:%Y-%m-%d %H:%M} | {mov.cuenta} | "
            f"{'Ingreso' if mov.tipo == 'INCOME' else 'Egreso'} | {mov.concepto} | "
            f"{m(mov.importe)} | {'Sí' if mov.activo else '**No**'} |")
    return "\n".join(lineas)


def cargar_visualizacion(db, demo7):
    """Empresa, personas, cuentas, conceptos y movimientos de visualización."""
    from sqlalchemy import select

    from app.financial_models import Account, Transaction

    empresa = demo7.obtener_empresa(db, dg.EMPRESA)
    personas = {}
    for clave, nombre, correo, rol in PERSONAS_GRAFICAS:
        user, cu = demo7.obtener_persona(db, empresa, nombre, correo, rol)
        personas[clave] = {"nombre": nombre, "correo": correo, "rol": rol,
                           "userId": user.id, "companyUserId": cu.id,
                           "companyId": empresa.id}

    cuentas = {}
    for nombre, tipo in dg.CUENTAS:
        cuenta = demo7.obtener_cuenta(db, empresa, nombre)
        cuenta.account_type = tipo
        cuentas[nombre] = cuenta
    conceptos = {}
    for tipo, nombres in dg.CONCEPTOS.items():
        for nombre in nombres:
            conceptos[nombre] = demo7.obtener_concepto(db, empresa, tipo, nombre)
    # Reglas válidas: cada movimiento usa un concepto asignado a su cuenta.
    for cuenta in cuentas.values():
        for concepto in conceptos.values():
            demo7.vincular(db, cuenta, concepto)

    # Cuentas que no son del conjunto (altas de pruebas en el dashboard): fuera.
    extra = db.scalars(select(Account).where(
        Account.company_id == empresa.id,
        Account.name.not_in([n for n, _ in dg.CUENTAS]))).all()
    ids_cuentas = [c.id for c in cuentas.values()] + [c.id for c in extra]

    # Restaurar: borrar todos los movimientos de la empresa y recrear el conjunto.
    db.query(Transaction).filter(Transaction.account_id.in_(ids_cuentas)).delete(
        synchronize_session=False)
    capturista = personas["gabriela"]["userId"]
    movimientos = dg.generar()
    for mov in movimientos:
        db.add(Transaction(
            account_id=cuentas[mov.cuenta].id,
            concept_id=conceptos[mov.concepto].id,
            transaction_type=mov.tipo,
            amount=mov.importe,
            transaction_date=mov.fecha,
            captured_by=capturista,
            short_description=mov.descripcion,
            is_active=mov.activo,
        ))
    db.flush()
    return empresa, personas, cuentas, conceptos, movimientos


def main():
    if "--esperado" in sys.argv:
        print(tablas_esperadas())
        return

    import preparar_demo_actividad7 as demo7
    import preparar_demo_u3a3 as demo_u3a3

    from app.database import SessionLocal

    # 1. Datos de control (Empresa A) y matriz inicial de roles.
    demo_u3a3.main()
    control = json.loads(demo7.IDS_FILE.read_text("utf-8"))

    # 2. Datos de visualización.
    with SessionLocal() as db:
        empresa, personas, cuentas, conceptos, movimientos = cargar_visualizacion(
            db, demo7)
        db.commit()
        visual = {
            "empresa": {"id": empresa.id, "nombre": empresa.name},
            "personas": personas,
            "cuentas": {n: c.id for n, c in cuentas.items()},
            "conceptos": {n: c.id for n, c in conceptos.items()},
        }

    ids = {"password": control["password"], "control": control, "visualizacion": visual}
    IDS_FILE.write_text(json.dumps(ids, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Variables de GraphiQL (los IDs dependen de cada base de datos).
    c = control["cuentas"]
    periodo = {"fromDate": "2026-10-26", "toDate": "2026-10-30"}
    noviembre = {"fromDate": "2026-11-01", "toDate": "2026-11-30"}
    login = lambda correo: {"input": {"email": correo, "password": control["password"]}}  # noqa: E731
    archivos = [
        escribir("u3a4_login_ana", login(control["personas"]["ana"]["correo"])),
        escribir("u3a4_login_pedro_consulta", login(control["personas"]["pedro"]["correo"])),
        escribir("u3a4_login_gabriela", login(personas["gabriela"]["correo"])),
        escribir("u3a4_login_carlos_consulta", login(personas["carlos"]["correo"])),
        escribir("u3a4_g01_banco", {"accountId": str(c["banco"]), **periodo}),
        escribir("u3a4_g02_caja", {"accountId": str(c["caja"]), **periodo}),
        escribir("u3a4_g03_ahorro", {"accountId": str(c["ahorro"]), **periodo}),
        escribir("u3a4_g04_empresa", periodo),
        escribir("u3a4_g05_otro_periodo", {"fromDate": "2026-10-26", "toDate": "2026-10-28"}),
        escribir("u3a4_g09_cuenta_ajena", {"accountId": str(c["pruebaB"]), **periodo}),
        escribir("u3a4_g10_nuevo_movimiento", {"input": {
            "accountId": str(c["banco"]),
            "conceptId": str(control["conceptos"]["ingresoA"]),
            "transactionType": "INCOME",
            "amount": "500.00",
            "transactionDate": "2026-10-30T12:00:00Z",
            "shortDescription": "Cobro extra (caso G10)",
            "idempotencyKey": "u3a4-g10-ingreso-500",
        }}),
        escribir("u3a4_viz_empresa_noviembre", noviembre),
        escribir("u3a4_viz_tarjeta_noviembre", {
            "accountId": str(visual["cuentas"]["Tarjeta Crédito"]), **noviembre}),
        escribir("u3a4_viz_inversiones_noviembre", {
            "accountId": str(visual["cuentas"]["Inversiones"]), **noviembre}),
    ]

    r = dg.comprobar_condiciones(movimientos)
    g = r["general"]
    print("=" * 70)
    print(" UNIDAD III, ACTIVIDAD 4 - Datos de control y de visualización")
    print("=" * 70)
    print(f" Contraseña de todos : {control['password']}")
    print(f" Control  : Empresa A id {control['empresas']['A']['id']}  "
          "(Banco, Caja, Ahorro; período 26-30 oct)")
    print("            ana@actividad7.com (ADMINISTRADOR), pedro@actividad7.com (CONSULTA)")
    print(f" Visual   : {empresa.name} id {empresa.id}  (período 1-30 nov)")
    for d in personas.values():
        print(f"            {d['correo']} ({d['rol']})")
    print(f" Movimientos activos en noviembre: {r['activos_en_periodo']} en "
          f"{r['dias_con_movimientos']} días; anteriores {r['anteriores']}; "
          f"inactivos {r['inactivos']}")
    print(f" Esperado general nov: inicial {m(g['opening'])}  ingresos {m(g['income'])}  "
          f"egresos {m(g['expense'])}  final {m(g['closing'])}")
    for nombre, v in r["por_cuenta"].items():
        rojo = "  <- EN ROJO" if v["in_red"] else ""
        print(f"   {nombre:<16} final {m(v['closing']):>12}{rojo}")
    print("-" * 70)
    for ruta in archivos:
        print(f" escrito: {ruta}")
    print(f" IDs en {IDS_FILE.relative_to(ROOT.parent)}")
    print("=" * 70)


if __name__ == "__main__":
    main()
