# Reporte técnico — Actividad 15: Visualización gráfica de información financiera

<!-- Fuente del PDF reporte_actividad_15_equipo.pdf (mismo contenido, con capturas). -->

## 1. Portada

| | |
|---|---|
| **Proyecto** | Sistema General de Ingresos |
| **Materia** | Fundamentos de Arquitectura de Software y Desarrollo Backend |
| **Unidad / actividad** | Unidad III, Actividad 4 (Actividad #15) |
| **Integrantes** | Jesús Omar Uc Domínguez · Ángela Yaritzi Rojas Brito |
| **Grupo** | B |
| **Fecha** | 1 de diciembre de 2026 |
| **Repositorio** | https://github.com/angela-rojas05/Actividad_3_Jesus_Uc_Angela_Rojas_backend (rama `actividad4u3`) |

## 2. Implementación de la visualización

**Herramienta:** Chart.js 4.4.1, integrada al mismo dashboard (`dashboard/graficas.js`), cargada desde
jsDelivr. Se eligió porque dibuja gráficas combinadas (barras + línea) con un solo `<script>`, sin
compilar el cliente.

**Flujo:**

```
Dashboard (graficas.js)
  → POST /graphql con Authorization: Bearer <token>
    → Strawberry: accountFinancialSeries / companyFinancialSeries   (app/schema.py)
      → leer_actor + validar_acceso: empresa del token, accounts.read y transactions.read (app/access.py)
        → series.py: balances de referencia (balances.calcular_balances) + agrupación diaria
          → SQLAlchemy: SUM(CASE…) GROUP BY DATE(transaction_date)
            → MySQL
```

- **Qué consulta prepara los datos:** `accountFinancialSeries(accountId, fromDate, toDate)` para la
  vista Por cuenta y `companyFinancialSeries(fromDate, toDate)` para la vista Empresa. Cada vista hace
  una sola petición que trae también `accountBalance` / `generalBalance` del mismo período.
- **Dónde se agrupan los movimientos:** en MySQL, en `series._movimientos_por_dia`: suma de ingresos y
  de egresos por `DATE(transaction_date)`, solo movimientos activos, de la empresa del token (y de la
  cuenta pedida). Python completa los días vacíos con 0.00 y acumula el saldo con `Decimal`.
- **Dónde se valida el período:** `balances.limites_periodo` (fromDate ≤ toDate, días completos en
  UTC) y `series.validar_periodo_serie` (máximo 366 días). En el cliente, `leerPeriodo()` evita llamar
  al API con fechas incompletas o invertidas.
- **Cómo llegan los puntos a la gráfica:** el API devuelve `points { date totalIncome totalExpense net
  balance }` como texto decimal; `graficas.js` los pasa a `Number` solo para ubicarlos y guarda el texto
  original para los tooltips.
- **Qué hace la herramienta:** solo dibujar (ejes, barras, línea, leyenda, tooltips). Saldos, totales y
  la serie diaria los calcula el backend; el cliente no descarga movimientos.

## 3. Datos de prueba

Detalle completo en `datos_demo.md`; script: `ingresos/scripts/preparar_demo_u3a4.py` (semilla fija
20261130).

- **Control:** Empresa Balances A7, cuentas Banco, Caja y Ahorro; 6 movimientos (1 anterior al
  período); período 26–30 oct 2026. Esperado: Banco 1,800.00, Caja −200.00 (en rojo), Ahorro 0.00,
  general 1,000.00 → 1,600.00.
- **Visualización:** Comercializadora Demo Gráficas S.A. (ficticia), 4 cuentas (Banco Operativo, Caja
  Chica, Tarjeta Crédito, Inversiones) y 6 conceptos (3 de ingreso y 3 de egreso); período 1–30 nov
  2026; **54** movimientos activos en **25** días, **6** anteriores al período y **1** inactivo
  (99,999.99 el 10 de noviembre).
- **Condiciones especiales:** Tarjeta Crédito termina en rojo (−31,142.25); 5 días sin movimientos
  (domingos 1, 8, 15, 22 y 29); Inversiones sin movimientos del 8 al 27; 12 días con ingresos y
  egresos.
- **Totales esperados (noviembre):** saldo inicial 55,250.00 · ingresos 101,640.02 · egresos
  108,107.66 · profit −6,467.64 · saldo final 48,782.36 · 1 cuenta en rojo.

## 4. Gráficas e interpretación

### 4.1 Movimientos y saldo acumulado por cuenta

*Captura: evidencias/G01_banco.png y evidencias/V02_tarjeta_noviembre.png*

1. **Pregunta:** ¿cómo se movió la cuenta día a día y cómo cambió su saldo? ¿terminó en rojo?
2. **Datos:** `accountFinancialSeries.points` (barras: `totalIncome`, `totalExpense`; línea: `balance`)
   y `accountBalance.closingBalance` para la comprobación.
3. **Conclusión:** en noviembre, Tarjeta Crédito casi no tiene ingresos y sus egresos la llevan de
   −2,800.00 a −31,142.25: es la cuenta que requiere atención. Banco (control) termina en 1,800.00
   tras un ingreso de 3,000.00 y dos egresos.
4. **Comprobación:** el último punto de la línea se compara en pantalla con `accountBalance.closingBalance`
   («✓ Coinciden») y en `test_g01` / `test_g02`.

### 4.2 Comparación de balances por cuenta

*Captura: evidencias/G06_comparacion.png y evidencias/V03_comparacion_noviembre.png*

1. **Pregunta:** ¿qué cuentas concentran los saldos positivos o negativos?
2. **Datos:** `generalBalance.accounts` (`openingBalance`, `closingBalance`, `isInRed`), ordenadas por nombre.
3. **Conclusión:** en noviembre Banco Operativo concentra el saldo positivo (62,283.62) y Tarjeta
   Crédito el negativo (−31,142.25). Se usan barras horizontales: un pastel no puede mostrar negativos.
4. **Comprobación:** la suma de los cierres por cuenta (en centavos) se compara con
   `generalBalance.closingBalance`: 1,600.00 en control y 48,782.36 en noviembre (`test_g06`).

### 4.3 Gráfica global de la empresa

*Captura: evidencias/G04_empresa.png y evidencias/V01_empresa_noviembre.png*

1. **Pregunta:** ¿cómo se comportó la empresa en conjunto, día por día?
2. **Datos:** `companyFinancialSeries.points` y los 7 indicadores de `generalBalance`.
3. **Conclusión:** en noviembre la empresa gastó más de lo que ingresó (profit −6,467.64), pero sigue
   con saldo positivo. Los ingresos más altos son el 11 (26,280.51) y el 26 (17,008.55); las mayores
   salidas, el 3 (17,489.58) y el 11 (13,301.69). El punto más bajo del saldo es el 4 de noviembre
   (31,062.98).
4. **Comprobación:** la línea parte de `openingBalance` y termina en `closingBalance` (`test_g04` y
   `test_conjunto_de_visualizacion_coincide_con_lo_esperado`, que compara los 30 puntos).

## 5. Validación

| Caso | Esperado | Obtenido | Cómo |
|---|---|---|---|
| G01 | Banco termina en 1,800.00 | 1,800.00 | pytest + captura |
| G02 | Caja −200.00, en rojo | −200.00, `isInRed` | pytest + captura |
| G03 | Ahorro en ceros | 5 puntos en 0.00 + aviso | pytest + captura |
| G04 | Global termina en 1,600.00 | 1,600.00 | pytest + captura |
| G05 | Todo cambia con el período | 26–28 oct: 3 puntos, 2,300.00 | pytest + captura |
| G06 | Suma de cierres = cierre general | 1,600.00 = 1,600.00 | pytest + captura |
| G07 | Consulta lee y no escribe | Lee; mutación rechazada | pytest + captura |
| G08 | Sin token no hay datos | `data = null` | pytest + captura |
| G09 | Cuenta ajena rechazada | «Cuenta no disponible.» | pytest + captura |
| G10 | Barra y saldo cambian | Banco 2,300.00, general 2,100.00 | pytest + captura |

`python -m pytest` → **94 passed** (15 de esta actividad).

**Problemas encontrados y correcciones:**

- La primera versión usaba dos ejes Y (movimientos a la izquierda, saldo a la derecha). Los dos ceros
  no coincidían y un saldo negativo no se veía bajo cero; se pasó a un solo eje con la línea del cero
  marcada.
- Al mover el backend a `ingresos/`, Docker Compose tomaba otro nombre de proyecto y habría creado una
  base vacía; se fijó `name: actividad_5_jesus_uc` en `docker-compose.yml`.
- El selector de período vivía dentro del resumen financiero; se volvió un bloque compartido para que
  el mismo período alimente indicadores, tablas y gráficas.

**Diferencias pendientes:** ninguna entre esperado y obtenido.

## 6. Trabajo del equipo

| Integrante | Aportación verificable |
|---|---|
| Jesús Omar Uc Domínguez | **Query e integración:** `accountFinancialSeries` y `companyFinancialSeries` (`app/series.py`, `app/schema.py`), validación de permisos y del período; pruebas G01–G10 (`tests/test_unidad3_actividad4.py`); reorganización del repositorio y README. |
| Ángela Yaritzi Rojas Brito | **Datos y gráficas:** conjunto de visualización con semilla fija (`scripts/datos_graficas.py`, `preparar_demo_u3a4.py`) y `datos_demo.md`; sección Gráficas del dashboard con Chart.js (`dashboard/graficas.js`); capturas y `evidencias.md`; interpretación de las gráficas. |

## 7. Conclusión

La gráfica que mejor comunica es la **combinada por cuenta** (barras de ingresos y egresos con la línea
de saldo): en una sola imagen muestra cuándo se movió la cuenta, en qué sentido y cuándo cruzó el cero.
**Limitación:** con muchos días o importes muy distintos, las barras pequeñas casi no se ven junto a un
saldo grande, y la biblioteca se carga desde internet. **Antes de usar datos reales** agregaríamos
agrupación semanal o mensual para períodos largos, la biblioteca servida localmente, zona horaria de
la empresa en lugar de UTC fijo y paginación o caché para empresas con muchos movimientos.
