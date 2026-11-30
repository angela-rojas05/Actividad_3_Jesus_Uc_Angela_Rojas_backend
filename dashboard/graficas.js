"use strict";

/*
 * Gráficas (Unidad III, actividad 4): visualización de la información financiera.
 *
 *   Dashboard → consulta GraphQL con Bearer token → el backend valida empresa y
 *   permisos y calcula la serie diaria → Chart.js solo dibuja los puntos.
 *
 * Reglas:
 * - Los puntos salen de accountFinancialSeries / companyFinancialSeries. Aquí no
 *   se descargan movimientos ni se recalculan totales del negocio.
 * - Los importes llegan como texto ("1800.00"). Se convierten a Number SOLO para
 *   que la biblioteca ubique el punto; etiquetas y tooltips usan el texto original.
 *   Las comprobaciones (suma de cierres) se hacen en centavos con BigInt.
 * - El período es el del selector compartido (leerPeriodo() en app.js).
 *
 * Este archivo se carga ANTES de app.js y solo define funciones: usa las utilidades
 * de app.js ($, pedir, formatoImporte, ...) cuando ya están cargadas.
 */

// ---------------------------------------------------------------------------
// Operaciones GraphQL
// ---------------------------------------------------------------------------

const QUERY_GRAFICA_CUENTAS = `
  query CuentasParaGraficas($companyId: ID!) {
    accounts(companyId: $companyId) { id name isActive }
  }`;

// Una sola petición por vista: la serie y los balances de referencia del mismo período.
const QUERY_GRAFICA_CUENTA = `
  query GraficaPorCuenta($accountId: ID!, $from: Date!, $to: Date!) {
    accountFinancialSeries(accountId: $accountId, fromDate: $from, toDate: $to) {
      accountId accountName currency fromDate toDate openingBalance closingBalance
      points { date totalIncome totalExpense net balance }
    }
    accountBalance(accountId: $accountId, fromDate: $from, toDate: $to) {
      openingBalance totalIncome totalExpense profit closingBalance isInRed
    }
    generalBalance(fromDate: $from, toDate: $to) {
      currency fromDate toDate closingBalance
      accounts { accountId accountName isActive openingBalance closingBalance isInRed }
    }
  }`;

const QUERY_GRAFICA_EMPRESA = `
  query GraficaEmpresa($from: Date!, $to: Date!) {
    companyFinancialSeries(fromDate: $from, toDate: $to) {
      companyId currency fromDate toDate openingBalance closingBalance
      points { date totalIncome totalExpense net balance }
    }
    generalBalance(fromDate: $from, toDate: $to) {
      currency openingBalance totalIncome totalExpense profit closingBalance
      isInRed accountsInRed
      accounts { accountName isInRed }
    }
  }`;

const CLAVE_CUENTA_GRAFICA = "sgi.cuentaGrafica";

// Colores con contraste AA sobre blanco. Ingresos y egresos además se distinguen
// por el relleno (liso vs. rayado) y el saldo por ser línea con rombos.
const COLOR = {
  ingreso: "#0b7a75",
  egreso: "#c2410c",
  saldo: "#12233d",
  rojo: "#b3261e",
  inicial: "#7d93b5",
  rejilla: "#e3e8ef",
  cero: "#55627a",
};

const graficas = {
  instancias: {}, // id del canvas -> Chart
  consulta: 0, // descarta respuestas viejas
  cuentas: [], // opciones del selector
};

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

function chartDisponible() {
  return typeof window.Chart === "function";
}

// "−1,200.50" -> -120050n. Solo para comparar y sumar sin float.
function aCentavos(texto) {
  const partes = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(String(texto).trim());
  if (!partes) return 0n;
  const centavos = BigInt(partes[2]) * 100n + BigInt((partes[3] || "0").padEnd(2, "0"));
  return partes[1] ? -centavos : centavos;
}

function centavosATexto(centavos) {
  const negativo = centavos < 0n;
  const abs = negativo ? -centavos : centavos;
  const enteros = abs / 100n;
  const decimales = String(abs % 100n).padStart(2, "0");
  return `${negativo ? "-" : ""}${enteros}.${decimales}`;
}

function mxn(texto) {
  return `${formatoImporte(texto)} MXN`;
}

function fechaCorta(iso) {
  const partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso));
  return partes ? `${Number(partes[3])} ${MESES[Number(partes[2]) - 1]}` : String(iso);
}

function textoPeriodo(desde, hasta) {
  return `Período: ${formatoFecha(desde)} – ${formatoFecha(hasta)} · Importes en MXN`;
}

// Relleno rayado para los egresos: se distinguen aunque se impriman en gris.
function patronRayado(color) {
  const lienzo = document.createElement("canvas");
  lienzo.width = 10;
  lienzo.height = 10;
  const ctx = lienzo.getContext("2d");
  ctx.fillStyle = color;
  ctx.fillRect(0, 0, 10, 10);
  ctx.strokeStyle = "rgba(255, 255, 255, 0.55)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-2, 12);
  ctx.lineTo(12, -2);
  ctx.stroke();
  return ctx.createPattern(lienzo, "repeat");
}

function ticksMXN(valor) {
  return new Intl.NumberFormat("es-MX", { maximumFractionDigits: 0 }).format(valor);
}

function destruirGrafica(id) {
  if (graficas.instancias[id]) {
    graficas.instancias[id].destroy();
    delete graficas.instancias[id];
  }
}

function dibujar(id, configuracion) {
  destruirGrafica(id);
  graficas.instancias[id] = new window.Chart($(id), configuracion);
}

// Lo común a todas las gráficas: sin animación, letra grande y tooltips con el
// texto exacto del API (dos decimales) en lugar del número convertido.
function opcionesBase(titulo, subtitulo) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      title: { display: true, text: titulo, font: { size: 19, weight: "bold" }, color: COLOR.saldo },
      subtitle: { display: true, text: subtitulo, font: { size: 15 }, padding: { bottom: 12 } },
      legend: { position: "bottom", labels: { font: { size: 15 }, usePointStyle: true, padding: 18 } },
      tooltip: {
        titleFont: { size: 15 },
        bodyFont: { size: 15 },
        callbacks: {
          label: (ctx) => {
            const textos = ctx.dataset.textos;
            const texto = textos ? textos[ctx.dataIndex] : String(ctx.parsed.y);
            return ` ${ctx.dataset.label}: ${mxn(texto)}`;
          },
        },
      },
    },
  };
}

// Barras de ingresos y egresos por día + línea de saldo acumulado.
function configuracionMovimientos(serie, titulo, etiquetaSaldo) {
  const fechas = serie.points.map((p) => fechaCorta(p.date));
  const saldoNegativo = (valor) => valor < 0;
  const opciones = opcionesBase(titulo, textoPeriodo(serie.fromDate, serie.toDate));
  opciones.plugins.tooltip.callbacks.title = (items) =>
    formatoFecha(serie.points[items[0].dataIndex].date);
  opciones.scales = {
    x: {
      title: { display: true, text: "Fecha de operación (UTC)", font: { size: 15, weight: "bold" } },
      ticks: { font: { size: 14 }, maxRotation: 60, autoSkip: true },
      grid: { display: false },
    },
    // Un solo eje para barras y línea: el cero es el mismo para todo y un saldo
    // negativo queda debajo de la línea del cero (marcada más gruesa).
    y: {
      beginAtZero: true,
      // Sin movimientos todo vale 0: se da una escala de 0 a 1,000 para que el eje
      // no muestre marcas fraccionarias redondeadas ("1, 1, 0, 0").
      suggestedMax: serie.points.every((p) => esCero(p.balance)) && sinMovimientos(serie) ? 1000 : undefined,
      title: { display: true, text: "Importe (MXN)", font: { size: 15, weight: "bold" } },
      ticks: { font: { size: 14 }, callback: ticksMXN, precision: 0 },
      grid: {
        color: (ctx) => (ctx.tick && ctx.tick.value === 0 ? COLOR.cero : COLOR.rejilla),
        lineWidth: (ctx) => (ctx.tick && ctx.tick.value === 0 ? 2 : 1),
      },
    },
  };
  return {
    data: {
      labels: fechas,
      datasets: [
        {
          type: "line",
          label: etiquetaSaldo,
          data: serie.points.map((p) => Number(p.balance)),
          textos: serie.points.map((p) => p.balance),
          borderColor: COLOR.saldo,
          borderWidth: 3,
          pointStyle: "rectRot",
          pointRadius: 5,
          pointBackgroundColor: serie.points.map((p) =>
            saldoNegativo(Number(p.balance)) ? COLOR.rojo : COLOR.saldo),
          pointBorderColor: serie.points.map((p) =>
            saldoNegativo(Number(p.balance)) ? COLOR.rojo : COLOR.saldo),
          segment: {
            borderColor: (ctx) =>
              saldoNegativo(ctx.p1.parsed.y) || saldoNegativo(ctx.p0.parsed.y) ? COLOR.rojo : COLOR.saldo,
            borderDash: (ctx) => (saldoNegativo(ctx.p1.parsed.y) ? [8, 4] : undefined),
          },
          tension: 0,
          order: 0,
        },
        {
          type: "bar",
          label: "Ingresos del día",
          data: serie.points.map((p) => Number(p.totalIncome)),
          textos: serie.points.map((p) => p.totalIncome),
          backgroundColor: COLOR.ingreso,
          borderColor: COLOR.ingreso,
          borderWidth: 1,
          pointStyle: "rect",
          order: 1,
        },
        {
          type: "bar",
          label: "Egresos del día",
          data: serie.points.map((p) => Number(p.totalExpense)),
          textos: serie.points.map((p) => p.totalExpense),
          backgroundColor: patronRayado(COLOR.egreso),
          borderColor: COLOR.egreso,
          borderWidth: 1,
          pointStyle: "rect",
          order: 1,
        },
      ],
    },
    options: opciones,
  };
}

function sinMovimientos(serie) {
  return serie.points.every((p) => esCero(p.totalIncome) && esCero(p.totalExpense));
}

// "✓ coinciden" / "✗ no coinciden" entre el último punto y el balance.
function lineaCuadre(elemento, partes, coincide) {
  elemento.replaceChildren();
  const marca = document.createElement("strong");
  marca.className = coincide ? "cuadre-ok" : "cuadre-mal";
  marca.textContent = coincide ? "✓ Coinciden" : "✗ No coinciden";
  elemento.append(marca, ` — ${partes}`);
}

function pintarCargandoGraficas(prefijo, activo) {
  $("estado-carga").hidden = !activo;
  $("btn-actualizar").disabled = activo;
  $(`${prefijo}-resultados`).classList.toggle("cargando", activo);
}

function limpiarGraficas() {
  graficas.consulta += 1;
  for (const id of Object.keys(graficas.instancias)) destruirGrafica(id);
  graficas.cuentas = [];
  for (const prefijo of ["gc", "ge"]) {
    $(`${prefijo}-resultados`).hidden = true;
    mostrarAviso($(`${prefijo}-aviso`), "");
  }
  $("gc-cuenta").replaceChildren();
}

function errorDeGraficas(prefijo, fallo) {
  $(`${prefijo}-resultados`).hidden = true;
  mostrarAviso($(`${prefijo}-aviso`), mensajeDeLectura(fallo, "las gráficas"));
}

// Valida el período compartido; si no sirve, no se llama al API.
function periodoParaGraficas(prefijo) {
  const periodo = leerPeriodo();
  if (periodo.error) {
    $(`${prefijo}-resultados`).hidden = true;
    mostrarAviso($(`${prefijo}-aviso`), periodo.error);
    return null;
  }
  if (!chartDisponible()) {
    mostrarAviso(
      $(`${prefijo}-aviso`),
      "No se cargó la biblioteca de gráficas (Chart.js). Revisa la conexión a internet y recarga."
    );
    return null;
  }
  mostrarAviso($(`${prefijo}-aviso`), "");
  return periodo;
}

// ===========================================================================
// POR CUENTA (3.1)
// ===========================================================================

async function cargarGraficasCuenta() {
  const periodo = periodoParaGraficas("gc");
  if (!periodo || !acceso) return;
  const miConsulta = ++graficas.consulta;
  pintarCargandoGraficas("gc", true);
  try {
    // Las opciones del selector: cuentas de la empresa de la sesión.
    const datos = await pedir(QUERY_GRAFICA_CUENTAS, { companyId: acceso.companyId });
    if (miConsulta !== graficas.consulta) return;
    graficas.cuentas = datos.accounts;
    pintarSelectorGraficas();
    if (!graficas.cuentas.length) {
      $("gc-resultados").hidden = true;
      mostrarAviso($("gc-aviso"), "La empresa no tiene cuentas registradas: no hay nada que graficar.");
      return;
    }
    await consultarGraficaCuenta(periodo, miConsulta);
  } catch (fallo) {
    if (fallo instanceof SesionTerminada || miConsulta !== graficas.consulta) return;
    errorDeGraficas("gc", fallo);
  } finally {
    if (miConsulta === graficas.consulta) pintarCargandoGraficas("gc", false);
  }
}

function pintarSelectorGraficas() {
  const selector = $("gc-cuenta");
  const guardada = leerSesion(CLAVE_CUENTA_GRAFICA);
  const ordenadas = [...graficas.cuentas].sort(
    (a, b) => a.name.localeCompare(b.name, "es") || Number(a.id) - Number(b.id)
  );
  selector.replaceChildren(
    ...ordenadas.map((c) => new Option(c.isActive ? c.name : `${c.name} (inactiva)`, c.id))
  );
  if (guardada && ordenadas.some((c) => c.id === guardada)) selector.value = guardada;
}

async function cambiarCuentaGrafica() {
  guardarSesion(CLAVE_CUENTA_GRAFICA, $("gc-cuenta").value);
  const periodo = periodoParaGraficas("gc");
  if (!periodo) return;
  const miConsulta = ++graficas.consulta;
  pintarCargandoGraficas("gc", true);
  try {
    await consultarGraficaCuenta(periodo, miConsulta);
  } catch (fallo) {
    if (fallo instanceof SesionTerminada || miConsulta !== graficas.consulta) return;
    errorDeGraficas("gc", fallo);
  } finally {
    if (miConsulta === graficas.consulta) pintarCargandoGraficas("gc", false);
  }
}

async function consultarGraficaCuenta(periodo, miConsulta) {
  const accountId = $("gc-cuenta").value;
  const datos = await pedir(QUERY_GRAFICA_CUENTA, { accountId, ...periodo });
  if (miConsulta !== graficas.consulta) return;
  guardarSesion(CLAVE_PERIODO, JSON.stringify(periodo));

  const serie = datos.accountFinancialSeries;
  const balance = datos.accountBalance;
  const general = datos.generalBalance;
  $("periodo-consultado").textContent =
    `Período: ${formatoFecha(serie.fromDate)} – ${formatoFecha(serie.toDate)}`;

  pintarResumenCuenta(serie, balance);
  $("gc-vacio").hidden = !sinMovimientos(serie);
  $("gc-vacio").textContent =
    `${serie.accountName} no tuvo movimientos en el período: cada día vale 0.00 y el saldo ` +
    `se mantiene en ${mxn(serie.closingBalance)}.`;
  $("gc-resultados").hidden = false;

  dibujar(
    "gc-canvas-movimientos",
    configuracionMovimientos(
      serie,
      `¿Cómo se movió ${serie.accountName} día a día y cómo cambió su saldo?`,
      "Saldo acumulado"
    )
  );
  const ultimo = serie.points.length ? serie.points[serie.points.length - 1].balance : serie.openingBalance;
  lineaCuadre(
    $("gc-cuadre"),
    `último punto de la línea ${mxn(ultimo)} · accountBalance.closingBalance ${mxn(balance.closingBalance)}`,
    aCentavos(ultimo) === aCentavos(balance.closingBalance)
  );

  pintarComparacion(general);
}

function pintarResumenCuenta(serie, balance) {
  const caja = $("gc-resumen");
  const dato = (titulo, valor, clase) => {
    const bloque = document.createElement("div");
    bloque.className = `dato ${clase || ""}`;
    const t = document.createElement("span");
    t.textContent = titulo;
    const v = document.createElement("strong");
    v.textContent = mxn(valor);
    bloque.append(t, v);
    return bloque;
  };
  caja.replaceChildren(
    dato("Saldo inicial", serie.openingBalance),
    dato("Ingresos", balance.totalIncome, "dato-ingreso"),
    dato("Egresos", balance.totalExpense, "dato-egreso"),
    dato("Saldo final", serie.closingBalance, balance.isInRed ? "dato-rojo" : "")
  );
  if (balance.isInRed) {
    caja.append(etiqueta("La cuenta terminó en números rojos", "etiqueta-rojo etiqueta-grande"));
  }
}

// 2.2 Comparación de balances por cuenta: barras horizontales agrupadas.
function pintarComparacion(general) {
  const cuentas = [...general.accounts].sort(
    (a, b) => a.accountName.localeCompare(b.accountName, "es") || Number(a.accountId) - Number(b.accountId)
  );
  // Alto según el número de cuentas para que cada barra se lea al proyectar.
  $("gc-lienzo-comparacion").style.height = `${Math.max(320, 110 + cuentas.length * 78)}px`;

  const etiquetas = cuentas.map((c) => {
    const marcas = [];
    if (c.isInRed) marcas.push("EN ROJO");
    if (!c.isActive) marcas.push("inactiva");
    return marcas.length ? `${c.accountName} (${marcas.join(", ")})` : c.accountName;
  });
  const rayadoRojo = patronRayado(COLOR.rojo);
  const opciones = opcionesBase(
    "¿Qué cuentas concentran los saldos positivos o negativos?",
    textoPeriodo(general.fromDate, general.toDate)
  );
  opciones.indexAxis = "y";
  opciones.interaction = { mode: "nearest", axis: "y", intersect: false };
  opciones.plugins.tooltip.callbacks.label = (ctx) =>
    ` ${ctx.dataset.label}: ${mxn(ctx.dataset.textos[ctx.dataIndex])}`;
  opciones.scales = {
    x: {
      title: { display: true, text: "Saldo (MXN)", font: { size: 15, weight: "bold" } },
      ticks: { font: { size: 14 }, callback: ticksMXN },
      grid: {
        color: (ctx) => (ctx.tick && ctx.tick.value === 0 ? COLOR.cero : COLOR.rejilla),
        lineWidth: (ctx) => (ctx.tick && ctx.tick.value === 0 ? 2 : 1),
      },
    },
    y: {
      title: { display: true, text: "Cuenta", font: { size: 15, weight: "bold" } },
      ticks: {
        font: { size: 15 },
        color: (ctx) => (cuentas[ctx.index] && cuentas[ctx.index].isInRed ? COLOR.rojo : "#16202e"),
      },
    },
  };
  dibujar("gc-canvas-comparacion", {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Saldo inicial",
          data: cuentas.map((c) => Number(c.openingBalance)),
          textos: cuentas.map((c) => c.openingBalance),
          backgroundColor: cuentas.map((c) => (esNegativo(c.openingBalance) ? "#e8a39e" : COLOR.inicial)),
          borderColor: cuentas.map((c) => (esNegativo(c.openingBalance) ? COLOR.rojo : COLOR.inicial)),
          borderWidth: 1,
          pointStyle: "rect",
        },
        {
          label: "Saldo final (rojo rayado = negativo)",
          data: cuentas.map((c) => Number(c.closingBalance)),
          textos: cuentas.map((c) => c.closingBalance),
          backgroundColor: cuentas.map((c) => (c.isInRed ? rayadoRojo : COLOR.saldo)),
          borderColor: cuentas.map((c) => (c.isInRed ? COLOR.rojo : COLOR.saldo)),
          borderWidth: 1,
          pointStyle: "rect",
        },
      ],
    },
    options: opciones,
  });

  // G06: la suma de los cierres por cuenta debe ser el cierre general.
  const suma = cuentas.reduce((total, c) => total + aCentavos(c.closingBalance), 0n);
  lineaCuadre(
    $("gc-cuadre-comparacion"),
    `suma de saldos finales de ${cuentas.length} cuentas ${mxn(centavosATexto(suma))} · ` +
      `generalBalance.closingBalance ${mxn(general.closingBalance)}`,
    suma === aCentavos(general.closingBalance)
  );
}

// ===========================================================================
// EMPRESA (3.2)
// ===========================================================================

async function cargarGraficasEmpresa() {
  const periodo = periodoParaGraficas("ge");
  if (!periodo) return;
  const miConsulta = ++graficas.consulta;
  pintarCargandoGraficas("ge", true);
  try {
    const datos = await pedir(QUERY_GRAFICA_EMPRESA, periodo);
    if (miConsulta !== graficas.consulta) return;
    guardarSesion(CLAVE_PERIODO, JSON.stringify(periodo));

    const serie = datos.companyFinancialSeries;
    const general = datos.generalBalance;
    $("periodo-consultado").textContent =
      `Período: ${formatoFecha(serie.fromDate)} – ${formatoFecha(serie.toDate)}`;

    pintarIndicadoresEmpresa(general);
    $("ge-vacio").hidden = !sinMovimientos(serie);
    $("ge-vacio").textContent =
      "La empresa no tuvo movimientos en el período: cada día vale 0.00 y el saldo general " +
      `se mantiene en ${mxn(serie.closingBalance)}.`;
    $("ge-resultados").hidden = false;

    dibujar(
      "ge-canvas-movimientos",
      configuracionMovimientos(
        serie,
        "¿Cómo se comportó la empresa en conjunto, día por día?",
        "Saldo general acumulado"
      )
    );
    const ultimo = serie.points.length ? serie.points[serie.points.length - 1].balance : serie.openingBalance;
    lineaCuadre(
      $("ge-cuadre"),
      `la línea parte de openingBalance ${mxn(serie.openingBalance)} y termina en ${mxn(ultimo)} · ` +
        `generalBalance.closingBalance ${mxn(general.closingBalance)}`,
      aCentavos(ultimo) === aCentavos(general.closingBalance) &&
        aCentavos(serie.openingBalance) === aCentavos(general.openingBalance)
    );
  } catch (fallo) {
    if (fallo instanceof SesionTerminada || miConsulta !== graficas.consulta) return;
    errorDeGraficas("ge", fallo);
  } finally {
    if (miConsulta === graficas.consulta) pintarCargandoGraficas("ge", false);
  }
}

function pintarIndicadoresEmpresa(general) {
  const moneda = general.currency;
  ponerImporte($("ge-inicial"), general.openingBalance, moneda);
  ponerImporte($("ge-ingresos"), general.totalIncome, moneda);
  ponerImporte($("ge-egresos"), general.totalExpense, moneda);
  ponerImporte($("ge-profit"), general.profit, moneda);
  ponerImporte($("ge-final"), general.closingBalance, moneda);
  $("ge-profit").classList.toggle("profit-negativo", esNegativo(general.profit));
  $("ge-tarjeta-final").classList.toggle("en-rojo", general.isInRed);

  $("ge-estado").textContent = general.isInRed ? "En rojo" : "Positivo";
  $("ge-tarjeta-estado").classList.toggle("en-rojo", general.isInRed);

  $("ge-rojo").textContent = String(general.accountsInRed);
  $("ge-tarjeta-rojo").classList.toggle("en-rojo", general.accountsInRed > 0);
  const nombres = general.accounts.filter((c) => c.isInRed).map((c) => c.accountName);
  $("ge-rojo-nombres").textContent = nombres.length ? nombres.join(", ") : "Ninguna";
}

function registrarEventosGraficas() {
  $("gc-cuenta").addEventListener("change", cambiarCuentaGrafica);
}
