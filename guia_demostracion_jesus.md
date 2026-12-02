# Tarjeta de Jesús — demostración en vivo

**Tus intervenciones: 0:00–3:00 y 7:00–8:00; total 4 minutos.** El texto completo para decir está en
[guion_exposicion.md](guion_exposicion.md). Esta tarjeta es para mirar de reojo mientras operas el
dashboard. A las 3:00 entregas a Ángela la pestaña de Ana; a las 7:00 vuelves para cerrar.

## Deja esto listo antes de empezar

- **Pestaña de Ana:** `http://127.0.0.1:8000/dashboard/#/graficas/cuenta`, sesión
  `ana@actividad7.com`, fechas **26/10/2026–30/10/2026**, cuenta **Banco**. Contraseña de demo:
  `Secreto123!`. Verificar **1,800.00 MXN** de saldo final y «✓ Coinciden».
- **Pestaña de Gabriela:** Ángela la preparará con noviembre y la gráfica de Empresa. No cambies
  esa pestaña durante tu intervención.
- Tener cerca las capturas [Banco](evidencias/G01_banco.png), [Caja](evidencias/G02_caja.png),
  [Ahorro](evidencias/G03_ahorro.png), [comparación](evidencias/G06_comparacion.png) y
  [pruebas](evidencias/pytest.png). También está la tabla G01–G10 en [evidencias.md](evidencias.md).
- Iniciar sesión poco antes de exponer: el JWT dura **30 minutos**. Confirmar que Chart.js dibuja
  la gráfica y que Docker, MySQL y la API están funcionando.

## Tus clics y señales

| Reloj | Haz esto | Debe verse |
|---|---|---|
| **0:00** | Deja visible el menú izquierdo mientras explicas la arquitectura. | Una sola aplicación con Resumen financiero, Gráficas y Administración. Señala el flujo dashboard → GraphQL → permisos y balances → MySQL. |
| **1:00** | En Ana, **Gráficas › Por cuenta**, selecciona **Banco** si no está elegido. Señala las barras, la línea y «✓ Coinciden». | Saldo inicial **1,000.00**, ingreso **3,000.00** el 26, egresos **1,200.00** y **1,000.00** los días 27 y 28; saldo final **1,800.00**. |
| **1:45** | En el selector **Cuenta**, elige **Caja** y después **Ahorro**. No cambies las fechas. | Caja termina en **−200.00** y se marca en rojo. Ahorro muestra cinco días en cero y el aviso de que no tuvo movimientos. |
| **2:25** | Baja a la segunda gráfica, **Comparación de balances**. | Banco **1,800.00** + Caja **−200.00** + Ahorro **0.00** = cierre general **1,600.00**; «✓ Coinciden». |
| **3:00** | Di «Ángela les mostrará ese resultado en la gráfica de la empresa» y entrégale el control. | Ella pulsa **Empresa** en esta misma pestaña de Ana; el período todavía debe ser 26–30 oct. |
| **7:00** | Retoma el control. Abre [la captura de pytest](evidencias/pytest.png) o la tabla G01–G10 de [evidencias.md](evidencias.md). | Explica los casos, **94 pruebas aprobadas** en la ejecución documentada, las correcciones y la conclusión. Termina antes de 8:00 para dejar dos minutos de preguntas. |

## Si algo no sale como esperabas

- **Otra cuenta o fecha seleccionada:** vuelve a **Banco**, Desde **26/10/2026** y Hasta
  **30/10/2026**; pulsa **Actualizar**. La empresa debe decir **Empresa Balances A7** arriba a la
  derecha. No toques la pestaña de Gabriela.
- **La gráfica tarda o Chart.js no carga:** muestra la captura del mismo caso y di el resultado
  esperado. Si no hay internet, Chart.js puede faltar aunque el API funcione.
- **El token venció:** inicia sesión de nuevo como Ana y vuelve a la ruta y al período de control.
- **Vas retrasado:** a las **2:15**, si sigues en Caja, explica Ahorro con su
  [captura](evidencias/G03_ahorro.png) y pasa a la comparación. Protege la entrada de Ángela a las
  **3:00**.
- **La captura de pytest no está abierta a las 7:00:** usa la tabla de `evidencias.md` ya preparada.
  Cita G01 (Banco), G04 (empresa), G06 (suma de cuentas) y G09 (cuenta ajena); después menciona las
  correcciones y cierra.
- **Piden G10 en vivo:** primero devuelve la pestaña de Ana a **Hasta = 30/10/2026**. Ángela dejó
  esa pestaña en 28/10; un movimiento del 30 quedaría fuera. Sigue la sección «Si piden G10 en vivo»
  del [guion completo](guion_exposicion.md).

## Tus cifras de memoria

**Banco:** **1,800.00**. **Caja:** **−200.00**. **Ahorro:** **0.00**.
**Cierre general:** **1,600.00**. **Pruebas documentadas:** **94 aprobadas**, **15** de esta actividad.
