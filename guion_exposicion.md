# Guion de la exposición — miércoles 2 de diciembre (8 min + 2 de preguntas)

**Antes de entrar:** `docker compose up -d`, `python scripts/preparar_demo_u3a4.py`,
`uvicorn app.main:app` (desde `ingresos/`), abrir http://127.0.0.1:8000/dashboard/ y tener abierta
GraphiQL (http://127.0.0.1:8000/graphql) en otra pestaña. Respaldo: capturas de `evidencias/`.

## 1. Arquitectura y estado (1 min) — [integrante]

- Una sola aplicación: login JWT → Resumen financiero, **Gráficas** (Por cuenta, Empresa) y
  Administración (Usuarios, Cuentas, Conceptos, Roles y permisos).
- Flujo: Dashboard → GraphQL/Strawberry → permisos y balances → SQLAlchemy → MySQL.
- Lo nuevo: `accountFinancialSeries` y `companyFinancialSeries`; Chart.js solo dibuja.

## 2. Demostración en vivo (5 min) — [integrante]

1. Entrar con **ana@actividad7.com**. Período 26/10/2026 – 30/10/2026.
2. **Gráficas › Por cuenta › Banco** (G01): barras del 26, 27 y 28; la línea termina en 1,800.00;
   señalar «✓ Coinciden» con `accountBalance`.
3. Cambiar a **Caja** (G02): el tramo rojo punteado bajo cero, «La cuenta terminó en números rojos».
   **Ahorro** (G03): todo en 0.00 con el aviso de sin movimientos.
4. Bajar a la **comparación** (G06): Caja en rojo, suma de cierres = 1,600.00.
5. **Gráficas › Empresa** (G04): los 7 indicadores y la línea que va de 1,000.00 a 1,600.00.
6. Cambiar Hasta a 28/10 y Actualizar (G05): todo cambia a 2,300.00, también el Resumen financiero.
7. **Registrar movimiento** de 500.00 en Banco el 30/10 (G10): la barra y la línea cambian solas.
8. Cerrar sesión y entrar con **gabriela@actividad15.com**, período noviembre: gráfica global y
   Tarjeta Crédito cayendo a −31,142.25.

## 3. Validación y pendientes (2 min) — [integrante]

- `python -m pytest`: 94 pruebas; G01 a G10 automatizados.
- G07 (Pedro, CONSULTA ve gráficas y no tiene «Registrar movimiento») y G09 en GraphiQL
  («Cuenta no disponible.»).
- Problemas resueltos: un solo eje Y, período compartido, nombre fijo del proyecto de Docker.

## Preguntas que todos deben poder contestar

- **¿De dónde sale un punto?** De `points[i]` de la serie: MySQL suma ingresos y egresos de ese día
  (`GROUP BY DATE(transaction_date)`), Python calcula `net` y el saldo acumulado con `Decimal`.
- **¿Por qué el último saldo coincide con el balance?** El saldo parte del `openingBalance` de
  `calcular_balances` (la misma función de `accountBalance`/`generalBalance`) y suma los `net` de
  todos los días del período, que son exactamente los ingresos menos egresos del período.
- **¿Qué pasa con un día sin movimientos?** Aparece igual, con ingresos y egresos en 0.00 y el mismo
  saldo del día anterior.
- **¿Cómo se impide leer otra empresa?** La empresa sale del token, no de un argumento; la cuenta se
  busca dentro de esa empresa y, si no está, responde «Cuenta no disponible.» igual que si no existiera.
- **¿Qué parte desarrolló cada integrante?** Ver la sección 6 del reporte.
