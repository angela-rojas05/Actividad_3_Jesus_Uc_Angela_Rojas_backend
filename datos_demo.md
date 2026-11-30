# Datos de demostración — Unidad III, Actividad 4

Dos conjuntos, los dos **ficticios** (no hay información financiera real). Todos los importes son
**MXN** con **dos decimales** y se guardan como `Numeric(14, 2)` / `Decimal`. Todas las fechas son
`transactionDate` en **UTC**.

## Cómo cargarlos y restaurarlos

Desde `ingresos/`, con MySQL levantado (`docker compose up -d`):

```powershell
python scripts/preparar_demo_u3a4.py
```

- Carga **los dos conjuntos** y los deja siempre igual: se puede correr cuantas veces se quiera.
  Para **restaurar** después de una prueba (por ejemplo el movimiento de G10) se vuelve a correr.
- Escribe `variables/u3a4_*.json` (variables de GraphiQL con los IDs de tu base) y
  `ingresos/scripts/ids_demo_u3a4.json` (ignorado por Git).
- `python scripts/preparar_demo_u3a4.py --esperado` imprime las tablas de este documento **sin tocar
  MySQL**: así se regeneran los resultados esperados.

Contraseña de todos los usuarios de demo: `Secreto123!`

---

## 1. Datos de control (los de la actividad de balances)

| Empresa | Usuarios |
|---|---|
| Empresa Balances A7 | `ana@actividad7.com` (ADMINISTRADOR), `pedro@actividad7.com` (CONSULTA), `luis@…` (CONTADOR), `maria@…` y `jose@…` (CAPTURISTA) |
| Empresa Laboratorio A7 | `adminb@actividad7.com` — su cuenta **Cuenta Prueba B** es la "cuenta de otra empresa" de G09 |

Conceptos: `Ingreso A7` (INCOME) y `Egreso A7` (EXPENSE). Cuentas: Banco, Caja y Ahorro.
Todos los movimientos son a las 12:00:00Z.

| Cuenta | Fecha | Tipo | Importe |
|---|---|---|--:|
| Banco | 25 oct 2026 | Ingreso anterior al período | 1,000.00 |
| Banco | 26 oct 2026 | Ingreso | 3,000.00 |
| Banco | 27 oct 2026 | Egreso | 1,200.00 |
| Banco | 28 oct 2026 | Egreso | 1,000.00 |
| Caja | 26 oct 2026 | Ingreso | 500.00 |
| Caja | 29 oct 2026 | Egreso | 700.00 |
| Ahorro | — | Sin movimientos | 0.00 |

Serie esperada del **26 al 30 de octubre de 2026**:

| Fecha | Banco (saldo) | Caja (saldo) | Ahorro (saldo) | Ingresos | Egresos | Net | Saldo general |
|---|--:|--:|--:|--:|--:|--:|--:|
| 26 oct | 4,000.00 | 500.00 | 0.00 | 3,500.00 | 0.00 | 3,500.00 | 4,500.00 |
| 27 oct | 2,800.00 | 500.00 | 0.00 | 0.00 | 1,200.00 | −1,200.00 | 3,300.00 |
| 28 oct | 1,800.00 | 500.00 | 0.00 | 0.00 | 1,000.00 | −1,000.00 | 2,300.00 |
| 29 oct | 1,800.00 | −200.00 | 0.00 | 0.00 | 700.00 | −700.00 | 1,600.00 |
| 30 oct | **1,800.00** | **−200.00** | **0.00** | 0.00 | 0.00 | 0.00 | **1,600.00** |

Saldo inicial general **1,000.00**; saldo final general **1,600.00**; cuenta en rojo: **Caja**.

---

## 2. Datos de visualización

| Elemento | Valor | Mínimo de la guía |
|---|---|---|
| Empresa ficticia | **Comercializadora Demo Gráficas S.A.** | — |
| Usuarios | `gabriela@actividad15.com` (ADMINISTRADOR), `carlos@actividad15.com` (CONSULTA) | — |
| Período principal | **1 al 30 de noviembre de 2026** (30 días) | 30 días consecutivos |
| Cuentas activas | 4: Banco Operativo (Débito), Caja Chica (Efectivo), Tarjeta Crédito (Crédito), Inversiones (Inversión) | 4 |
| Conceptos | Ingreso: Ventas de mostrador, Servicios de consultoría, Rendimientos · Egreso: Renta de local, Nómina, Papelería y suministros | 6 (3 + 3) |
| Movimientos activos en el período | **54** | 40 |
| Días con movimientos | **25** | 20 |
| Movimientos anteriores al período | **6** (25 al 31 de octubre) | 5 |
| Movimiento inactivo | **1**: Banco Operativo, 10 nov, ingreso de 99,999.99 (`is_active = false`) | 1 |

Cómo se generan (`ingresos/scripts/datos_graficas.py`):

- Semilla fija **`20261130`** (`random.Random`): siempre salen los mismos movimientos.
- Los **domingos** (1, 8, 15, 22 y 29 de noviembre) no hay movimientos → 5 días vacíos.
- Los otros 25 días llevan de 1 a 3 movimientos, a una hora entre 09:00 y 18:59 UTC.
- **Inversiones** no se mueve del 8 al 21 de noviembre (subperíodo sin movimientos; de hecho
  su siguiente movimiento es el 28).
- Rangos de importe (se generan en centavos enteros, nunca con float):

  | Cuenta | Ingreso | Egreso |
  |---|--:|--:|
  | Banco Operativo | 4,000.00 – 28,000.00 | 1,500.00 – 16,000.00 |
  | Caja Chica | 150.00 – 3,500.00 | 80.00 – 2,200.00 |
  | Tarjeta Crédito | 300.00 – 1,500.00 | 600.00 – 6,500.00 |
  | Inversiones | 200.00 – 2,500.00 | 1,000.00 – 5,000.00 |

- Reglas válidas: las 4 cuentas y los 6 conceptos son de la misma empresa y cada concepto está
  asignado (`account_concepts`) a cada cuenta; el tipo del movimiento es el tipo del concepto.
- El script comprueba los mínimos de la sección 5.2 (`comprobar_condiciones`) y se detiene si falta alguno.

Condiciones especiales:

- **Cuenta que termina en rojo:** **Tarjeta Crédito** (−31,142.25).
- **Saldo general final positivo:** 48,782.36.
- **Días sin movimientos:** 1, 8, 15, 22 y 29 de noviembre.
- **Día con ingresos y egresos:** por ejemplo el 3, 4 y 11 de noviembre.
- **Movimiento inactivo:** 99,999.99 el 10 de noviembre en Banco Operativo; si contara, el ingreso de
  ese día sería 103,154.50 en vez de 3,154.51.

### Resultados esperados (1 al 30 de noviembre de 2026)

| Cuenta | Saldo inicial | Ingresos | Egresos | Profit | Saldo final | En rojo |
|---|--:|--:|--:|--:|--:|---|
| Banco Operativo | 33,000.00 | 78,626.33 | 49,342.71 | 29,283.62 | 62,283.62 | No |
| Caja Chica | 5,050.00 | 13,566.17 | 17,638.11 | -4,071.94 | 978.06 | No |
| Tarjeta Crédito | -2,800.00 | 4,053.70 | 32,395.95 | -28,342.25 | -31,142.25 | Sí |
| Inversiones | 20,000.00 | 5,393.82 | 8,730.89 | -3,337.07 | 16,662.93 | No |
| **General** | **55,250.00** | **101,640.02** | **108,107.66** | **-6,467.64** | **48,782.36** | No |

- Movimientos activos en el período: 54
- Días con movimientos: 25 de 30
- Días sin movimientos: 01/11, 08/11, 15/11, 22/11, 29/11
- Movimientos anteriores al período: 6
- Movimientos inactivos: 1
- Días con ingreso y egreso: 03/11, 04/11, 05/11, 06/11, 07/11, 10/11, 11/11, 12/11, 17/11, 18/11, 24/11, 28/11
- Cuentas en rojo: 1

Serie global esperada (companyFinancialSeries del 1 al 30 de noviembre):

| Fecha | Ingresos | Egresos | Net | Saldo acumulado |
|---|--:|--:|--:|--:|
| 01/11 | 0.00 | 0.00 | 0.00 | 55,250.00 |
| 02/11 | 1,450.84 | 0.00 | 1,450.84 | 56,700.84 |
| 03/11 | 393.92 | 17,489.58 | -17,095.66 | 39,605.18 |
| 04/11 | 1,237.07 | 9,779.27 | -8,542.20 | 31,062.98 |
| 05/11 | 15,779.36 | 1,169.20 | 14,610.16 | 45,673.14 |
| 06/11 | 577.42 | 11,507.97 | -10,930.55 | 34,742.59 |
| 07/11 | 13,035.26 | 4,647.84 | 8,387.42 | 43,130.01 |
| 08/11 | 0.00 | 0.00 | 0.00 | 43,130.01 |
| 09/11 | 2,993.78 | 0.00 | 2,993.78 | 46,123.79 |
| 10/11 | 3,154.51 | 1,853.21 | 1,301.30 | 47,425.09 |
| 11/11 | 26,280.51 | 13,301.69 | 12,978.82 | 60,403.91 |
| 12/11 | 2,677.62 | 1,250.36 | 1,427.26 | 61,831.17 |
| 13/11 | 0.00 | 8,487.96 | -8,487.96 | 53,343.21 |
| 14/11 | 0.00 | 2,107.34 | -2,107.34 | 51,235.87 |
| 15/11 | 0.00 | 0.00 | 0.00 | 51,235.87 |
| 16/11 | 0.00 | 1,064.56 | -1,064.56 | 50,171.31 |
| 17/11 | 1,407.32 | 965.35 | 441.97 | 50,613.28 |
| 18/11 | 614.62 | 7,081.98 | -6,467.36 | 44,145.92 |
| 19/11 | 981.86 | 0.00 | 981.86 | 45,127.78 |
| 20/11 | 0.00 | 1,002.17 | -1,002.17 | 44,125.61 |
| 21/11 | 0.00 | 5,460.61 | -5,460.61 | 38,665.00 |
| 22/11 | 0.00 | 0.00 | 0.00 | 38,665.00 |
| 23/11 | 0.00 | 730.43 | -730.43 | 37,934.57 |
| 24/11 | 7,451.14 | 4,153.17 | 3,297.97 | 41,232.54 |
| 25/11 | 0.00 | 782.15 | -782.15 | 40,450.39 |
| 26/11 | 17,008.55 | 0.00 | 17,008.55 | 57,458.94 |
| 27/11 | 0.00 | 4,921.45 | -4,921.45 | 52,537.49 |
| 28/11 | 2,359.74 | 10,351.37 | -7,991.63 | 44,545.86 |
| 29/11 | 0.00 | 0.00 | 0.00 | 44,545.86 |
| 30/11 | 4,236.50 | 0.00 | 4,236.50 | 48,782.36 |

Movimientos generados (activos e inactivo), en orden de fecha:

| # | Fecha (UTC) | Cuenta | Tipo | Concepto | Importe | Activo |
|--:|---|---|---|---|--:|---|
| 1 | 2026-10-25 12:00 | Banco Operativo | Ingreso | Servicios de consultoría | 45,000.00 | Sí |
| 2 | 2026-10-26 12:00 | Caja Chica | Ingreso | Ventas de mostrador | 5,500.00 | Sí |
| 3 | 2026-10-27 12:00 | Inversiones | Ingreso | Rendimientos | 20,000.00 | Sí |
| 4 | 2026-10-28 12:00 | Tarjeta Crédito | Egreso | Papelería y suministros | 2,800.00 | Sí |
| 5 | 2026-10-30 12:00 | Banco Operativo | Egreso | Renta de local | 12,000.00 | Sí |
| 6 | 2026-10-31 12:00 | Caja Chica | Egreso | Papelería y suministros | 450.00 | Sí |
| 7 | 2026-11-02 13:05 | Tarjeta Crédito | Ingreso | Servicios de consultoría | 1,450.84 | Sí |
| 8 | 2026-11-03 09:42 | Tarjeta Crédito | Egreso | Nómina | 2,376.42 | Sí |
| 9 | 2026-11-03 14:40 | Banco Operativo | Egreso | Renta de local | 15,113.16 | Sí |
| 10 | 2026-11-03 17:36 | Inversiones | Ingreso | Rendimientos | 393.92 | Sí |
| 11 | 2026-11-04 10:16 | Banco Operativo | Egreso | Nómina | 5,696.22 | Sí |
| 12 | 2026-11-04 12:11 | Inversiones | Ingreso | Servicios de consultoría | 1,237.07 | Sí |
| 13 | 2026-11-04 13:17 | Inversiones | Egreso | Papelería y suministros | 4,083.05 | Sí |
| 14 | 2026-11-05 11:56 | Caja Chica | Egreso | Papelería y suministros | 1,169.20 | Sí |
| 15 | 2026-11-05 14:03 | Inversiones | Ingreso | Rendimientos | 310.37 | Sí |
| 16 | 2026-11-05 17:20 | Banco Operativo | Ingreso | Servicios de consultoría | 15,468.99 | Sí |
| 17 | 2026-11-06 10:00 | Banco Operativo | Egreso | Renta de local | 10,245.38 | Sí |
| 18 | 2026-11-06 15:30 | Tarjeta Crédito | Egreso | Papelería y suministros | 1,262.59 | Sí |
| 19 | 2026-11-06 16:21 | Tarjeta Crédito | Ingreso | Rendimientos | 577.42 | Sí |
| 20 | 2026-11-07 09:27 | Tarjeta Crédito | Ingreso | Servicios de consultoría | 618.12 | Sí |
| 21 | 2026-11-07 09:52 | Banco Operativo | Ingreso | Ventas de mostrador | 12,417.14 | Sí |
| 22 | 2026-11-07 12:31 | Inversiones | Egreso | Nómina | 4,647.84 | Sí |
| 23 | 2026-11-09 16:31 | Caja Chica | Ingreso | Rendimientos | 2,416.19 | Sí |
| 24 | 2026-11-09 17:19 | Caja Chica | Ingreso | Servicios de consultoría | 577.59 | Sí |
| 25 | 2026-11-10 12:00 | Banco Operativo | Ingreso | Ventas de mostrador | 99,999.99 | **No** |
| 26 | 2026-11-10 13:50 | Caja Chica | Ingreso | Servicios de consultoría | 3,154.51 | Sí |
| 27 | 2026-11-10 14:57 | Caja Chica | Egreso | Nómina | 1,534.45 | Sí |
| 28 | 2026-11-10 14:58 | Caja Chica | Egreso | Nómina | 318.76 | Sí |
| 29 | 2026-11-11 11:17 | Banco Operativo | Ingreso | Servicios de consultoría | 26,280.51 | Sí |
| 30 | 2026-11-11 12:13 | Caja Chica | Egreso | Renta de local | 2,095.72 | Sí |
| 31 | 2026-11-11 14:12 | Banco Operativo | Egreso | Papelería y suministros | 11,205.97 | Sí |
| 32 | 2026-11-12 12:02 | Caja Chica | Ingreso | Ventas de mostrador | 268.36 | Sí |
| 33 | 2026-11-12 14:04 | Tarjeta Crédito | Egreso | Renta de local | 1,250.36 | Sí |
| 34 | 2026-11-12 18:26 | Caja Chica | Ingreso | Servicios de consultoría | 2,409.26 | Sí |
| 35 | 2026-11-13 09:27 | Caja Chica | Egreso | Papelería y suministros | 1,388.01 | Sí |
| 36 | 2026-11-13 15:21 | Caja Chica | Egreso | Papelería y suministros | 2,135.66 | Sí |
| 37 | 2026-11-13 17:25 | Tarjeta Crédito | Egreso | Renta de local | 4,964.29 | Sí |
| 38 | 2026-11-14 10:18 | Caja Chica | Egreso | Nómina | 2,107.34 | Sí |
| 39 | 2026-11-16 13:01 | Tarjeta Crédito | Egreso | Renta de local | 1,064.56 | Sí |
| 40 | 2026-11-17 15:37 | Tarjeta Crédito | Ingreso | Servicios de consultoría | 1,407.32 | Sí |
| 41 | 2026-11-17 18:00 | Caja Chica | Egreso | Nómina | 965.35 | Sí |
| 42 | 2026-11-18 11:22 | Caja Chica | Ingreso | Ventas de mostrador | 614.62 | Sí |
| 43 | 2026-11-18 17:47 | Banco Operativo | Egreso | Nómina | 7,081.98 | Sí |
| 44 | 2026-11-19 10:51 | Caja Chica | Ingreso | Servicios de consultoría | 981.86 | Sí |
| 45 | 2026-11-20 11:08 | Caja Chica | Egreso | Renta de local | 218.46 | Sí |
| 46 | 2026-11-20 12:14 | Caja Chica | Egreso | Papelería y suministros | 783.71 | Sí |
| 47 | 2026-11-21 11:35 | Tarjeta Crédito | Egreso | Nómina | 5,460.61 | Sí |
| 48 | 2026-11-23 13:03 | Tarjeta Crédito | Egreso | Papelería y suministros | 730.43 | Sí |
| 49 | 2026-11-24 09:36 | Tarjeta Crédito | Egreso | Papelería y suministros | 4,153.17 | Sí |
| 50 | 2026-11-24 15:25 | Banco Operativo | Ingreso | Servicios de consultoría | 7,451.14 | Sí |
| 51 | 2026-11-25 11:00 | Tarjeta Crédito | Egreso | Nómina | 782.15 | Sí |
| 52 | 2026-11-26 10:08 | Banco Operativo | Ingreso | Rendimientos | 8,274.91 | Sí |
| 53 | 2026-11-26 11:19 | Banco Operativo | Ingreso | Rendimientos | 8,733.64 | Sí |
| 54 | 2026-11-27 09:19 | Caja Chica | Egreso | Nómina | 1,642.67 | Sí |
| 55 | 2026-11-27 10:20 | Caja Chica | Egreso | Nómina | 1,949.79 | Sí |
| 56 | 2026-11-27 11:42 | Caja Chica | Egreso | Nómina | 1,328.99 | Sí |
| 57 | 2026-11-28 10:14 | Tarjeta Crédito | Egreso | Papelería y suministros | 6,459.78 | Sí |
| 58 | 2026-11-28 13:40 | Tarjeta Crédito | Egreso | Nómina | 3,891.59 | Sí |
| 59 | 2026-11-28 18:14 | Inversiones | Ingreso | Ventas de mostrador | 2,359.74 | Sí |
| 60 | 2026-11-30 09:50 | Caja Chica | Ingreso | Ventas de mostrador | 3,143.78 | Sí |
| 61 | 2026-11-30 16:22 | Inversiones | Ingreso | Servicios de consultoría | 1,092.72 | Sí |
