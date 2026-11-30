# Evidencias — Unidad III, Actividad 4 (Visualización gráfica)

Sistema General de Ingresos · Jesús Omar Uc Domínguez · Ángela Yaritzi Rojas Brito

**Preparación (antes de cada captura):** desde `ingresos/`, `python scripts/preparar_demo_u3a4.py`
(restaura los datos) y `uvicorn app.main:app`. Dashboard: http://127.0.0.1:8000/dashboard/.
Contraseña de todos: `Secreto123!`. Datos y resultados esperados: [datos_demo.md](datos_demo.md).

**Pruebas automatizadas:** `python -m pytest tests/test_unidad3_actividad4.py -v` desde la raíz →
**15 passed** (todas las del proyecto: **94 passed**). Están automatizados los diez casos, no solo
G01, G04, G06 y G09.

| Caso | Comprobación | Resultado esperado | Obtenido | Prueba automatizada |
|---|---|---|---|---|
| G01 | Banco del 26 al 30 | La línea termina en 1,800.00 | 1,800.00 = `accountBalance.closingBalance` | `test_g01_banco_termina_en_1800_y_coincide_con_account_balance` |
| G02 | Caja del 26 al 30 | Termina en −200.00 y se marca en rojo | −200.00, `isInRed = true`, línea roja punteada bajo cero | `test_g02_caja_termina_en_menos_200_y_en_rojo` |
| G03 | Ahorro sin movimientos | Fechas con cero o estado vacío; final 0.00 | 5 puntos en 0.00 + aviso "no tuvo movimientos" | `test_g03_ahorro_sin_movimientos_da_ceros_en_cada_dia` |
| G04 | Empresa completa | La línea global termina en 1,600.00 | Parte de 1,000.00 y termina en 1,600.00 | `test_g04_serie_global_termina_en_1600_como_la_tabla_de_la_guia` |
| G05 | Cambiar el período | Cambian consulta, etiquetas, indicadores y gráficas | 26–28 oct: 3 puntos, cierre 2,300.00 | `test_g05_cambiar_el_periodo_cambia_los_puntos_y_el_cierre` |
| G06 | Comparar cuentas | Suma de cierres = cierre general | 1,800.00 − 200.00 + 0.00 = 1,600.00 | `test_g06_suma_de_cierres_por_cuenta_igual_al_cierre_general` |
| G07 | Rol Consulta | Ve gráficas, no escribe movimientos | Ve ambas series; `createTransaction` → "El rol no tiene el permiso transactions.write" | `test_g07_consulta_ve_las_series_pero_no_registra_movimientos` |
| G08 | Sin token / token inválido | No se muestran datos | `data = null`, "Falta el token" / "El token no es válido" | `test_g08_sin_token_o_token_invalido_no_hay_datos` (3 variantes) |
| G09 | Cuenta de otra empresa | Se rechaza sin revelar información | "Cuenta no disponible." (igual que una cuenta inexistente) | `test_g09_cuenta_de_otra_empresa_se_rechaza_sin_revelar_nada` |
| G10 | Nuevo movimiento válido | Al actualizar cambian barra y saldo | Ingreso de 500.00 el 30 oct: Banco 2,300.00, general 2,100.00 | `test_g10_nuevo_movimiento_cambia_barra_y_saldo` |

Además: `test_fechas_invertidas_o_periodo_demasiado_largo_se_rechazan`, `test_un_solo_dia_da_un_solo_punto`
y `test_conjunto_de_visualizacion_coincide_con_lo_esperado` (los 30 puntos de noviembre contra
`datos_graficas.py`, el inactivo excluido y los cierres de las 4 cuentas).

---

Capturas tomadas el 30 de noviembre de 2026 con Microsoft Edge (1440 px de ancho) contra el API
local, con los datos recién restaurados. En las de GraphiQL el token va en la pestaña **Headers**
(`Authorization: Bearer …`); la captura muestra la pestaña **Variables** para no publicar un token
vigente.

## G01 — Banco del 26 al 30 de octubre
Ana → **Gráficas › Por cuenta** → Desde 26/10/2026, Hasta 30/10/2026 → cuenta **Banco**.
Se ve: barras de 3,000.00 (26), 1,200.00 (27) y 1,000.00 (28); la línea baja 4,000 → 2,800 → 1,800 y
se queda en 1,800.00. Debajo: «✓ Coinciden — último punto de la línea 1,800.00 MXN ·
accountBalance.closingBalance 1,800.00 MXN».

![G01 Banco](evidencias/G01_banco.png)

## G02 — Caja del 26 al 30 de octubre
Misma pantalla, cuenta **Caja**. La línea pasa de 500.00 a −200.00 el 29: el tramo y los rombos bajo
cero son rojos y punteados, el resumen muestra «La cuenta terminó en números rojos» y en la
comparación «Caja (EN ROJO)» con barra roja rayada.

![G02 Caja](evidencias/G02_caja.png)

## G03 — Ahorro sin movimientos
Cuenta **Ahorro**: cinco días con barras en 0 y línea plana en 0.00, más el aviso «Ahorro no tuvo
movimientos en el período: cada día vale 0.00 y el saldo se mantiene en 0.00 MXN».

![G03 Ahorro](evidencias/G03_ahorro.png)

## G04 — Empresa completa
**Gráficas › Empresa**, mismo período. Los 7 indicadores (1,000.00 · 3,500.00 · 2,900.00 · 600.00 ·
1,600.00 · Positivo · 1 cuenta en rojo: Caja) y la línea global 4,500 → 3,300 → 2,300 → 1,600 → 1,600.
«✓ Coinciden — la línea parte de openingBalance 1,000.00 MXN y termina en 1,600.00 MXN».

![G04 Empresa](evidencias/G04_empresa.png)

## G05 — Cambiar el período
En **Empresa**, cambiar Hasta a 28/10/2026 y pulsar **Actualizar**: el encabezado dice
«Período: 26 oct 2026 – 28 oct 2026», la gráfica tiene 3 días y termina en 2,300.00, y el
indicador Saldo final dice 2,300.00. Volver a **Resumen financiero**: los mismos números con el mismo
período (un solo selector para todo).

![G05 antes](evidencias/G05a_periodo_26_30.png)
![G05 después](evidencias/G05b_periodo_26_28.png)
![G05 resumen financiero con el mismo período](evidencias/G05c_resumen_26_28.png)

## G06 — Comparar cuentas
**Por cuenta**, segunda gráfica: barras horizontales de saldo inicial y final por cuenta (orden por
nombre). «✓ Coinciden — suma de saldos finales de 3 cuentas 1,600.00 MXN ·
generalBalance.closingBalance 1,600.00 MXN».

![G06 Comparación](evidencias/G06_comparacion.png)

## G07 — Rol Consulta
Entrar con `pedro@actividad7.com`: el menú muestra **Por cuenta** y **Empresa** y las gráficas cargan;
**no** aparece «Registrar movimiento». En GraphiQL, la mutación `NuevoMovimientoG10` con el token de
Pedro responde «El rol no tiene el permiso transactions.write».

![G07 Consulta ve gráficas](evidencias/G07a_consulta_graficas.png)
![G07 Consulta no escribe](evidencias/G07b_consulta_no_escribe.png)

## G08 — Sin token o token inválido
GraphiQL: `SerieEmpresa` sin encabezado → «Falta el token»; con `Authorization: Bearer abc` →
«El token no es válido»; `data` es `null`. En el dashboard, cambiar `sgi.token` en sessionStorage y
pulsar Actualizar: vuelve al login con «Tu sesión expiró o el token no es válido».

![G08 GraphiQL](evidencias/G08a_sin_token.png)
![G08 Dashboard](evidencias/G08b_token_invalido_dashboard.png)

## G09 — Cuenta de otra empresa
GraphiQL con el token de Ana y `variables/u3a4_g09_cuenta_ajena.json` (Cuenta Prueba B, de la Empresa
Laboratorio A7): «Cuenta no disponible.», sin nombre ni importes. Con un id que no existe (`999999`)
el mensaje es el mismo.

![G09 Cuenta ajena](evidencias/G09_cuenta_ajena.png)

## G10 — Nuevo movimiento válido
Con Ana en **Por cuenta › Banco** (26–30 oct): **Registrar movimiento** → Banco, Ingreso A7, 500.00,
fecha 30/10/2026 → Guardar. La gráfica se vuelve a consultar sola: aparece una barra de ingreso de
500.00 el 30 y la línea termina en 2,300.00 (Empresa: 2,100.00). Restaurar con
`python scripts/preparar_demo_u3a4.py`.

![G10 Antes](evidencias/G10a_antes.png)
![G10 Después](evidencias/G10b_despues.png)

Las gráficas de G10 sí cambian solas: después de Guardar, el dashboard vuelve a consultar la vista
abierta (el mensaje verde dice el id del movimiento). La comparación también se mueve: la suma de
cierres pasa a 2,100.00.

## Gráficas con el conjunto de visualización (para el reporte)
Entrar con `gabriela@actividad15.com`, período 01/11/2026 – 30/11/2026.

![Empresa noviembre](evidencias/V01_empresa_noviembre.png)
![Tarjeta Crédito noviembre](evidencias/V02_tarjeta_noviembre.png)
![Comparación noviembre](evidencias/V03_comparacion_noviembre.png)
![pytest](evidencias/pytest.png)
