# Sistema General de Ingresos — Unidad III, Actividad 4

Visualización gráfica de información financiera (Actividad #15 de la planeación).

**Integrantes:** Jesús Omar Uc Domínguez · Ángela Yaritzi Rojas Brito

Backend en Python (FastAPI + Strawberry GraphQL + SQLAlchemy) sobre **MySQL**, y un cliente web
(`dashboard/`) con login JWT, dashboard financiero, **gráficas** y dashboard administrativo.

## Estructura

```
.
├── ingresos/               # backend (API GraphQL)
│   ├── app/                #   código: schema.py, balances.py, series.py, access.py, ...
│   ├── scripts/            #   datos de demo (preparar_demo_u3a4.py, datos_graficas.py, ...)
│   ├── docker-compose.yml  #   MySQL 8.4 en el puerto 3307
│   ├── requirements.txt
│   └── .env.example        #   copiar a .env
├── dashboard/              # cliente: index.html, app.js, graficas.js, styles.css
├── tests/                  # pruebas automatizadas (pytest)
├── operaciones.graphql     # operaciones para GraphiQL
├── variables/              # variables JSON de cada operación
├── datos_demo.md           # conjuntos de control y de visualización + resultados esperados
├── evidencias.md           # casos G01 a G10
├── evidencias/             # capturas
├── reporte_actividad_15_equipo.md   # borrador del reporte (se exporta a PDF)
├── guion_exposicion.md     # guion de 8 minutos para el miércoles
├── pytest.ini
└── entregas_anteriores/    # evidencias y documentos de las actividades anteriores
```

## Cómo levantar todo

Requisitos: Python 3.11+ y Docker Desktop.

1. **MySQL** (desde `ingresos/`):

   ```powershell
   cd ingresos
   docker compose up -d
   ```

2. **Configuración** (la primera vez): copiar `ingresos/.env.example` a `ingresos/.env` y poner una
   clave en `JWT_SECRET`:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

3. **Dependencias** (la primera vez):

   ```powershell
   pip install -r requirements.txt
   ```

4. **Datos de demostración** (carga o restaura los dos conjuntos; ver [datos_demo.md](datos_demo.md)):

   ```powershell
   python scripts/preparar_demo_u3a4.py
   ```

5. **API** (puerto 8000; GraphiQL en http://127.0.0.1:8000/graphql):

   ```powershell
   uvicorn app.main:app
   ```

6. **Dashboard:** el API lo sirve en http://127.0.0.1:8000/dashboard/ (mismo origen, sin CORS).

| Para qué | Usuario (contraseña `Secreto123!`) | Período |
|---|---|---|
| Datos de control (G01–G06, G09, G10) | `ana@actividad7.com` — ADMINISTRADOR | 26/10/2026 – 30/10/2026 |
| Rol Consulta (G07) | `pedro@actividad7.com` — CONSULTA | 26/10/2026 – 30/10/2026 |
| Datos de visualización | `gabriela@actividad15.com` — ADMINISTRADOR (`carlos@actividad15.com` — CONSULTA) | 01/11/2026 – 30/11/2026 |

## Pruebas

Desde la raíz del repositorio, con MySQL levantado:

```powershell
python -m pytest
```

`pytest.ini` apunta a `tests/` y agrega `ingresos/` al path. Las pruebas crean sus propias empresas y
las borran al terminar. Las de esta actividad están en `tests/test_unidad3_actividad4.py` (G01 a G10).

## Lo nuevo en esta actividad

### Backend: series diarias (`ingresos/app/series.py`)

Dos queries nuevas con el contrato de la guía (sección 4):

```graphql
accountFinancialSeries(accountId: ID!, fromDate: Date!, toDate: Date!): AccountFinancialSeries!
companyFinancialSeries(fromDate: Date!, toDate: Date!): CompanyFinancialSeries!
```

- **Acceso:** validan el JWT, sacan la membresía y la empresa del token y exigen `accounts.read` y
  `transactions.read`. Una cuenta de otra empresa (o inexistente) responde «Cuenta no disponible.»
  sin nombre ni importes.
- **Agrupación:** una consulta en MySQL suma ingresos y egresos con `SUM(CASE …)` y
  `GROUP BY DATE(transaction_date)`, solo movimientos activos de la empresa (y de la cuenta).
- **Serie:** un punto por cada día del período en orden ascendente; los días sin movimientos valen
  0.00 y conservan el saldo; `net = totalIncome − totalExpense`; el saldo parte de `openingBalance`
  y suma el `net` de cada día. Todo con `Decimal`.
- **Misma historia que los balances:** `openingBalance` y `closingBalance` salen de
  `calcular_balances`, la función de `accountBalance` y `generalBalance`; las pruebas comprueban que
  el último punto coincide con el cierre.
- **Período:** `fromDate ≤ toDate` (en `balances.limites_periodo`) y máximo 366 días por gráfica.
- No hay tablas nuevas ni balances guardados: todo se calcula en cada consulta.

### Dashboard: sección Gráficas (`dashboard/graficas.js`)

- **Biblioteca:** [Chart.js 4.4.1](https://www.chartjs.org/) desde jsDelivr
  (`https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js`). Solo dibuja: los puntos ya
  vienen calculados por el API. Requiere internet en el navegador; sin él la sección muestra un aviso.
- **Menú:** Financiero › Resumen financiero · **Gráficas › Por cuenta, Empresa** · Administración.
  Se dibujan solo con `accounts.read` y `transactions.read`.
- **Un solo período:** el selector Desde/Hasta, el botón Actualizar y «Registrar movimiento» son
  compartidos por el resumen y las gráficas (`leerPeriodo()` en `app.js`).
- **Por cuenta:** selector de cuenta (de `accounts` de la empresa de la sesión), gráfica combinada
  (barras de ingresos lisas, barras de egresos rayadas, línea de saldo con rombos; tramos bajo cero
  en rojo punteado) y comparación de saldo inicial/final por cuenta en barras horizontales
  (sin pastel; negativos en rojo rayado y marcados «EN ROJO»).
- **Empresa:** los 7 indicadores de la actividad 1 y la gráfica global.
- **Comprobación visible:** debajo de cada gráfica, «✓ Coinciden» entre el último punto y
  `closingBalance`, y entre la suma de cierres por cuenta y el cierre general (sumas en centavos con
  `BigInt`, sin float).
- Títulos con la pregunta que responde cada gráfica, período visible, leyenda, ejes con nombre,
  MXN, tooltips con el texto exacto del API (dos decimales), estados de carga, vacío y error, sin
  animaciones y con letra grande para proyectar.

## Historial

Las evidencias y guías de las actividades anteriores (Parcial II, actividades 4 a 7, y Parcial III,
actividades 1 a 3) están en [entregas_anteriores/](entregas_anteriores/README.md).
