# Tarjeta de Ángela — demostración en vivo

**Tu intervención: 3:00–7:00.** El texto completo que debes decir está en
[guion_exposicion.md](guion_exposicion.md). Esta tarjeta es para mirar de reojo mientras haces clic.
Jesús maneja Ana hasta las 3:00; tú continúas en esa pestaña y luego pasas a Gabriela.

## Deja esto listo antes de empezar

- **Pestaña 1, Ana:** `http://127.0.0.1:8000/dashboard/#/graficas/cuenta`, sesión
  `ana@actividad7.com`, fechas **26/10/2026–30/10/2026**. Jesús la usará primero.
- **Pestaña 2, Gabriela:** abrir con `Ctrl+T` y escribir la URL (no duplicar la pestaña de Ana),
  `http://127.0.0.1:8000/dashboard/#/graficas/empresa`, sesión
  `gabriela@actividad15.com`, fechas **01/11/2026–30/11/2026**. Contraseña de demo:
  `Secreto123!`. Verificar **48,782.36 MXN** de saldo final y «✓ Coinciden».
- Tener cerca las capturas [empresa de noviembre](evidencias/V01_empresa_noviembre.png),
  [Tarjeta Crédito](evidencias/V02_tarjeta_noviembre.png) y
  [cambio de período](evidencias/G05b_periodo_26_28.png).
- Los tokens duran **30 minutos**. Iniciar las dos sesiones poco antes de exponer.

## Tus clics y señales

| Reloj | Haz esto | Debe verse |
|---|---|---|
| **3:00** | Toma la pestaña de Ana. Pulsa **Empresa** en el menú izquierdo. | Período 26–30 oct; saldo inicial **1,000.00**, ingresos **3,500.00**, egresos **2,900.00**, final **1,600.00**; una cuenta en rojo: Caja. Señala «✓ Coinciden». |
| **3:35** | En el campo **Hasta**, elige **28/10/2026**. Pulsa **Actualizar**. | Tres días en la gráfica y saldo final **2,300.00**. Si aún ves 1,600, comprueba que pulsaste Actualizar. |
| **4:00** | Cambia a la pestaña de Gabriela, ya abierta en **Empresa**. | Período 1–30 nov; saldo final **48,782.36**; profit **−6,467.64**; una cuenta en rojo. Señala la línea de 30 días. |
| **4:55** | Pulsa **Por cuenta**. En el selector **Cuenta**, elige **Tarjeta Crédito**. | Saldo final **−31,142.25**; aviso rojo; línea roja punteada; «✓ Coinciden». Si hay tiempo, baja a la comparación y muestra la barra roja de Tarjeta Crédito. |
| **6:00** | Deja Tarjeta visible mientras explicas datos y permisos. | Cuatro cuentas, seis conceptos, 54 movimientos activos en 25 días; Consulta lee y no escribe; una cuenta ajena se rechaza. |
| **7:00** | Di «Ahora Jesús cerrará con las pruebas y las correcciones» y cede el control. | Jesús abre la captura de pytest o la tabla G01–G10. |

## Si algo no sale como esperabas

- **La gráfica tarda:** espera unos segundos. Si no carga, pasa a la captura correspondiente; el
  guion sigue igual. Chart.js requiere internet.
- **Te regresa al login:** el token venció. Inicia sesión de nuevo con esa persona y vuelve a su
  período. Evita iniciar las sesiones más de 30 minutos antes.
- **No aparecen los importes esperados:** comprueba la empresa de la esquina superior derecha y las
  dos fechas. Ana usa octubre; Gabriela usa noviembre. Si los datos se alteraron, el script
  `python scripts/preparar_demo_u3a4.py` los restaura, pero se ejecuta **antes** de exponer.
- **Se acaba el tiempo:** a las **5:30**, si sigues en la gráfica global de Gabriela, muestra la
  [captura de Tarjeta Crédito](evidencias/V02_tarjeta_noviembre.png), di la conclusión de
  **−31,142.25** y pasa a tu minuto de validación. No sacrifiques el cierre de Jesús.
- **Piden registrar un movimiento:** devuelve la pestaña de Ana a **Hasta = 30/10/2026** antes de
  G10. El movimiento tiene fecha 30/10; con Hasta = 28/10 quedaría fuera de la gráfica.

## Tus cuatro cifras de memoria

**Control:** cierre general **1,600.00**; con Hasta = 28/10, **2,300.00**.
**Noviembre:** cierre general **48,782.36**; Tarjeta Crédito **−31,142.25**.
