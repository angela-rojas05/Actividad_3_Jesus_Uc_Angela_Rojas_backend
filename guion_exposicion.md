# Guion de la exposición — miércoles 2 de diciembre (8 min + 2 de preguntas)

La guía pide **1 minuto de arquitectura, 5 de demostración en vivo y 2 de validación**. Este reparto
da **4 minutos a Jesús y 4 a Ángela**: Jesús habla de 0:00 a 3:00 y de 7:00 a 8:00; Ángela habla de
3:00 a 7:00. Los dos operan el dashboard y responden preguntas. Las frases entre comillas son el
texto para decir en voz alta; las instrucciones «Pantalla» indican qué hacer mientras se habla.
El reporte PDF y las capturas son respaldo de la demostración.

| Integrante | Intervenciones | Total |
|---|---|---:|
| Jesús | Arquitectura 1 min + demo por cuenta 2 min + cierre 1 min | **4 min** |
| Ángela | Demo global y noviembre 3 min + validación de datos y acceso 1 min | **4 min** |

Tarjetas para seguir los clics durante la exposición:
[Jesús](guia_demostracion_jesus.md) · [Ángela](guia_demostracion_angela.md).

## Preparación antes de pasar al frente

1. Abrir Docker Desktop. Desde `ingresos/`, ejecutar `docker compose up -d` y
   `python scripts/preparar_demo_u3a4.py` **antes** de exponer. El segundo comando restaura los datos;
   no ejecutarlo a mitad de la demostración.
2. Desde `ingresos/`, iniciar `uvicorn app.main:app`. Comprobar el dashboard en
   http://127.0.0.1:8000/dashboard/ y GraphiQL en http://127.0.0.1:8000/graphql.
3. Confirmar que Chart.js cargó. Tener abiertos `evidencias/pytest.png`, las capturas G07, G09 y G10,
   y el reporte PDF. Chart.js se obtiene de internet. No contar con que la red del salón funcione.
4. Preparar dos pestañas independientes: Ana con **26/10/2026–30/10/2026, Por cuenta › Banco**;
   Gabriela con **01/11/2026–30/11/2026, Gráficas › Empresa**. Abrir la segunda escribiendo la URL
   en una pestaña nueva, sin duplicar la primera. Iniciar sesión poco antes de exponer: el JWT dura
   30 minutos. Las credenciales de demostración están en el README.

## 0:00–1:00 · Jesús: arquitectura

**Pantalla:** Ana ya inició sesión; mostrar el menú izquierdo sin cambiar aún de sección.

**Jesús dice:** «Buen día. Somos Jesús y Ángela. Les presentamos el Sistema General de Ingresos
con la visualización financiera de esta actividad. Se conserva el mismo sistema de los parciales
anteriores: inicio de sesión con JWT, administración de usuarios y cuentas, movimientos, permisos y
balances. Hay una sola base de datos MySQL. Cuando pedimos una gráfica, el dashboard consulta GraphQL;
el backend valida la empresa y los permisos, agrupa movimientos por fecha y calcula los saldos. Chart.js
recibe esos puntos y los dibuja. Ahora mostraremos que la gráfica y el balance coinciden».

## 1:00–3:00 · Jesús: demostración con datos de control

**1:00–1:45 — Banco. Pantalla:** en la pestaña de Ana, **Gráficas › Por cuenta**, fechas **26/10/2026**
a **30/10/2026**, cuenta **Banco**. Señalar las barras, la línea y «✓ Coinciden».

**Jesús dice:** «Usamos primero datos pequeños, con resultados que podemos comprobar a mano. Banco
empieza con mil pesos. El 26 recibe tres mil, el 27 salen mil doscientos y el 28 salen mil. La línea
termina en mil ochocientos pesos. Abajo se ve que ese último punto coincide con el saldo final que
devuelve `accountBalance`».

**1:45–2:25 — Caja y Ahorro. Pantalla:** abrir el selector **Cuenta**; elegir **Caja** y luego
**Ahorro**. No cambiar las fechas.

**Jesús dice:** «En Caja, un ingreso de quinientos y un egreso de setecientos dejan el saldo en menos
doscientos. La línea pasa bajo cero y se marca en rojo. Ahorro no tiene movimientos en estos cinco
días: cada día aparece con ingresos y egresos en cero y el saldo no cambia».

**2:25–3:00 — Comparación. Pantalla:** bajar a la segunda gráfica, **Comparación de balances**.

**Jesús dice:** «Aquí se comparan los saldos de las tres cuentas. Banco termina en mil ochocientos,
Caja en menos doscientos y Ahorro en cero. La suma es mil seiscientos; la pantalla confirma que
coincide con el cierre general. Ángela les mostrará ese resultado en la gráfica de la empresa».

## 3:00–4:00 · Ángela: empresa y cambio de período

**3:00–3:35 — Gráfica global. Pantalla:** tomar el control y pulsar **Empresa** en el menú izquierdo
de Ana. Las fechas siguen en **26/10/2026–30/10/2026**. Señalar indicadores, línea y «✓ Coinciden».

**Ángela dice:** «Esta vista suma las cuentas de la empresa. El saldo inicial es mil pesos; durante
el período entraron tres mil quinientos y salieron dos mil novecientos. El resultado es mil seiscientos
pesos, exactamente el cierre que acabamos de comprobar por cuenta. Los indicadores también muestran
una cuenta en rojo: Caja».

**3:35–4:00 — Filtro. Pantalla:** cambiar únicamente **Hasta** a **28/10/2026** y pulsar
**Actualizar**. Esperar a que aparezcan tres días y **2,300.00 MXN**.

**Ángela dice:** «Ahora cambio la fecha final al 28. La consulta se vuelve a hacer: la gráfica tiene
tres días y el saldo final pasa a dos mil trescientos. Así comprobamos que las gráficas y los
indicadores responden al período elegido».

## 4:00–6:00 · Ángela: datos de noviembre

**4:00–4:55 — Empresa. Pantalla:** cambiar a la pestaña de **Gabriela**, ya preparada en
**Gráficas › Empresa**, **01/11/2026–30/11/2026**. Señalar la línea y los indicadores.

**Ángela dice:** «El conjunto anterior verificó las cuentas. Para interpretar tendencias preparamos
un mes completo de datos ficticios y reproducibles: cuatro cuentas, seis conceptos y cincuenta y
cuatro movimientos activos repartidos en veinticinco días. La empresa empieza con cincuenta y cinco
mil doscientos cincuenta pesos y termina con cuarenta y ocho mil setecientos ochenta y dos pesos con
treinta y seis centavos. Hay más egresos que ingresos en noviembre, pero el saldo general sigue
siendo positivo».

**4:55–6:00 — Tarjeta Crédito. Pantalla:** en Gabriela pulsar **Por cuenta**; en **Cuenta** elegir
**Tarjeta Crédito**. Señalar el aviso rojo, la línea roja punteada y «✓ Coinciden».

**Ángela dice:** «Sin embargo, el total positivo no cuenta toda la historia. Tarjeta Crédito acaba
en menos treinta y un mil ciento cuarenta y dos pesos con veinticinco centavos. La línea roja muestra
cuándo empeora y la comparación de abajo identifica esa cuenta entre las cuatro. El último punto
coincide con `accountBalance`. Esta gráfica permite detectar un problema que un solo total general
podría ocultar».

## 6:00–7:00 · Ángela: validación de datos y acceso

**Pantalla:** mantener visible Tarjeta Crédito. Si conviene, señalar la comparación de abajo. Las
capturas G07 y G09 están preparadas como respaldo; no abrir GraphiQL durante este minuto.

**Ángela dice:** «Los movimientos de noviembre se generan con una semilla fija, así que podemos
reconstruir el mismo ejemplo. Hay días sin movimientos que conservan el saldo y un movimiento inactivo
que no se cuenta. Cada punto sale de agrupar los ingresos y egresos de una fecha de operación; si ese
día no tiene movimientos, ambos importes son cero y el saldo se conserva. Los cálculos usan `Decimal`.
También probamos el acceso: una persona con rol Consulta puede ver las gráficas,
pero no registrar movimientos; si pide una cuenta de otra empresa, el servidor responde “Cuenta no
disponible” sin mostrar su nombre ni sus importes. Ahora Jesús cerrará con las pruebas y las
correcciones».

## 7:00–8:00 · Jesús: pruebas, correcciones y cierre

**Pantalla:** mostrar `evidencias/pytest.png` o la tabla de G01–G10 en `evidencias.md`.

**Jesús dice:** «Probamos los diez casos de la guía: saldos por cuenta y de la empresa, cambio de
período, día sin movimientos, permisos y actualización tras registrar un ingreso. La ejecución
documentada terminó con noventa y cuatro pruebas aprobadas; quince son de esta actividad. Corregimos
el eje para que el cero y los saldos negativos se vean bien, y usamos un solo selector de fechas para
los indicadores y las gráficas. La gráfica combinada por cuenta es la que mejor explica cuándo entra
o sale dinero y cuándo el saldo cruza cero. Para períodos más largos, la mejoraríamos con agrupación
semanal o mensual. Gracias».

**G10 queda preparado** si el docente pide ver un movimiento nuevo en vivo. La ruta está al final.

## 8:00–10:00 · Preguntas que ambos deben poder contestar

- **¿De dónde sale un punto?** De `points[i]` de la serie: MySQL suma ingresos y egresos de ese día
  (`GROUP BY DATE(transaction_date)`), Python calcula `net` y el saldo acumulado con `Decimal`.
- **¿Por qué el último saldo coincide con el balance?** El saldo parte del `openingBalance` de
  `calcular_balances` (la misma función de `accountBalance`/`generalBalance`) y suma los `net` de
  todos los días del período, que son exactamente los ingresos menos egresos del período.
- **¿Qué pasa con un día sin movimientos?** Aparece igual, con ingresos y egresos en 0.00 y el mismo
  saldo del día anterior.
- **¿Cómo se impide leer otra empresa?** La empresa sale del token, no de un argumento; la cuenta se
  busca dentro de esa empresa y, si no está, responde «Cuenta no disponible.» igual que si no existiera.
- **¿Qué parte desarrolló cada integrante?** Jesús: consultas, permisos, integración con balances,
  pruebas y organización del proyecto. Ángela: datos reproducibles, gráficas del dashboard, capturas
  e interpretación.

## Si piden G10 en vivo

1. Volver a la pestaña de **Ana** y restablecer **Hasta = 30/10/2026**. El ingreso del 30 no aparecería
   si la vista aún terminara el 28.
2. En **Por cuenta › Banco**, registrar un ingreso de **500.00 MXN** con fecha **30/10/2026** y
   concepto **Ingreso A7**. La barra del 30 aparece y Banco termina en **2,300.00**; Empresa termina
   en **2,100.00**.
3. Para restaurar los datos después, ejecutar desde `ingresos/` `python scripts/preparar_demo_u3a4.py`.

## Respaldo técnico

- Si no carga Chart.js, mostrar `evidencias/G01_banco.png`, `G04_empresa.png`,
  `V01_empresa_noviembre.png` y `V02_tarjeta_noviembre.png` y explicar que son capturas del dashboard
  conectado al API.
- Si fallan MySQL o la API, usar el reporte PDF para las gráficas y `evidencias/pytest.png` para la
  validación. Explicar el flujo y los resultados esperados sin afirmar que la aplicación está corriendo.
- Si vence el JWT, iniciar sesión de nuevo.
