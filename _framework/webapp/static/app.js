"use strict";

const FASES_TERMINALES = new Set([
  "bootstrap_ok",
  "bootstrap_error",
  "exploracion_manual_pendiente",
  "exploracion_terminada",
  "exploracion_error",
  "listo",
  "reporte_error",
]);

// ---------- Navegación de pestañas ----------

function mostrarVista(nombre) {
  document.querySelectorAll(".vista").forEach((v) => v.classList.add("oculto"));
  document.getElementById(`vista-${nombre}`).classList.remove("oculto");
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("activo", b.dataset.vista === nombre));
  if (nombre === "excel") cargarProyectosEnSelect("excel-proyecto", onCambioProyectoExcel);
  if (nombre === "ejecutar") cargarProyectosEnSelect("ejecutar-proyecto", onCambioProyectoEjecutar);
  if (nombre === "reporte") cargarProyectosEnSelect("reporte-proyecto");
  if (nombre === "traza") cargarTrazabilidad();
  if (nombre === "cobertura") cargarCobertura();
}

document.querySelectorAll(".tab-btn").forEach((b) => {
  b.addEventListener("click", () => mostrarVista(b.dataset.vista));
});

// ---------- Helpers ----------

async function apiGet(ruta) {
  const res = await fetch(ruta);
  const datos = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(datos.error || `Error ${res.status}`);
  return datos;
}

async function apiPost(ruta, body, esMultipart) {
  const opciones = esMultipart
    ? { method: "POST", body }
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const res = await fetch(ruta, opciones);
  const datos = await res.json().catch(() => ({}));
  if (!res.ok && res.status !== 202) throw new Error(datos.error || `Error ${res.status}`);
  return datos;
}

async function cargarProyectosEnSelect(idSelect, onChange) {
  const select = document.getElementById(idSelect);
  const actual = select.value;
  try {
    const { proyectos } = await apiGet("/api/proyectos");
    select.innerHTML = proyectos.map((p) => `<option value="${p}">${p}</option>`).join("");
    if (proyectos.includes(actual)) select.value = actual;
    if (onChange && select.value) onChange(select.value);
  } catch (e) {
    select.innerHTML = `<option value="">(error cargando proyectos)</option>`;
  }
  if (onChange && !select.dataset.listener) {
    select.addEventListener("change", () => onChange(select.value));
    select.dataset.listener = "1";
  }
}

// ---------- Vista: Nuevo proyecto ----------
// Carga (bootstrap) y exploracion con IA son 2 acciones SEPARADAS -
// subir documentos nunca dispara la exploracion sola, hace falta el
// boton "2. Explorar con IA" aparte, una vez que la carga termino OK.

let proyectoActual = "";

// Checkbox "Es una nueva iteracion" - SIEMPRE pregunta (nunca adivina
// por el nombre), con un desplegable manual de cual es el proyecto
// base. Al tildarlo, carga la lista de proyectos existentes recien en
// ese momento (no de entrada, para no pegarle a /api/proyectos sin
// necesidad).
const checkboxIteracion = document.getElementById("es-iteracion");
const boxProyectoBase = document.getElementById("proyecto-base-box");
const selectProyectoBase = document.getElementById("proyecto-base");
checkboxIteracion.addEventListener("change", async () => {
  if (!checkboxIteracion.checked) {
    boxProyectoBase.classList.add("oculto");
    return;
  }
  boxProyectoBase.classList.remove("oculto");
  selectProyectoBase.innerHTML = `<option value="">Cargando...</option>`;
  try {
    const { proyectos } = await apiGet("/api/proyectos");
    selectProyectoBase.innerHTML = proyectos.length
      ? proyectos.map((p) => `<option value="${p}">${p}</option>`).join("")
      : `<option value="">(no hay proyectos existentes todavía)</option>`;
  } catch (e) {
    selectProyectoBase.innerHTML = `<option value="">(error cargando proyectos: ${e.message})</option>`;
  }
});

const formAnalizar = document.getElementById("form-analizar");
formAnalizar.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const datosForm = new FormData(formAnalizar);
  const proyecto = datosForm.get("proyecto").trim();
  if (!proyecto) return;
  proyectoActual = proyecto;

  // Si la persona no tildo "Es una nueva iteracion", no mandar
  // proyecto_base aunque el <select> tenga algun valor cargado de un
  // tilde anterior (evita mandar un dato que la persona ya no quiere).
  if (!checkboxIteracion.checked) {
    datosForm.delete("proyecto_base");
  } else if (!datosForm.get("proyecto_base")) {
    alert("Tildaste 'nueva iteración' pero no elegiste un proyecto base.");
    return;
  }

  document.getElementById("analizar-estado").classList.remove("oculto");
  document.getElementById("analizar-fase").textContent = "enviando...";
  document.getElementById("analizar-mensaje").textContent = "";
  document.getElementById("analizar-log").textContent = "";
  document.getElementById("explorar-box").classList.add("oculto");

  try {
    await apiPost("/api/proyectos/analizar", datosForm, true);
    pollearEstadoCarga(proyecto);
  } catch (e) {
    document.getElementById("analizar-fase").textContent = "error";
    document.getElementById("analizar-mensaje").textContent = e.message;
  }
});

function pollearEstadoCarga(proyecto) {
  const tick = async () => {
    let datos;
    try {
      datos = await apiGet(`/api/estado/${encodeURIComponent(proyecto)}`);
    } catch (e) {
      document.getElementById("analizar-mensaje").textContent = `(no se pudo consultar el estado: ${e.message})`;
      setTimeout(tick, 12000);
      return;
    }

    document.getElementById("analizar-fase").textContent = datos.fase || "—";
    document.getElementById("analizar-mensaje").textContent = datos.mensaje || "";
    document.getElementById("analizar-log").textContent = (datos.log || []).join("\n");
    document.getElementById("analizar-log").scrollTop = 1e9;

    if (datos.fase === "bootstrap_ok") {
      document.getElementById("explorar-box").classList.remove("oculto");
      return; // carga lista - esperar al clic de "2. Explorar con IA", no seguir poleando sola
    }

    if (!FASES_TERMINALES.has(datos.fase)) {
      setTimeout(tick, 12000);
    }
  };
  tick();
}

document.getElementById("explorar-boton").addEventListener("click", async () => {
  if (!proyectoActual) return;

  document.getElementById("explorar-estado").classList.remove("oculto");
  document.getElementById("explorar-fase").textContent = "enviando...";
  document.getElementById("explorar-mensaje").textContent = "";
  document.getElementById("explorar-prompt-box").classList.add("oculto");
  document.getElementById("explorar-log").textContent = "";

  try {
    await apiPost(`/api/proyectos/${encodeURIComponent(proyectoActual)}/explorar`, {}, false);
    pollearEstadoExplorar(proyectoActual);
  } catch (e) {
    document.getElementById("explorar-fase").textContent = "error";
    document.getElementById("explorar-mensaje").textContent = e.message;
  }
});

function pollearEstadoExplorar(proyecto) {
  const tick = async () => {
    let datos;
    try {
      datos = await apiGet(`/api/estado/${encodeURIComponent(proyecto)}`);
    } catch (e) {
      document.getElementById("explorar-mensaje").textContent = `(no se pudo consultar el estado: ${e.message})`;
      setTimeout(tick, 12000);
      return;
    }

    document.getElementById("explorar-fase").textContent = datos.fase || "—";
    document.getElementById("explorar-mensaje").textContent = datos.mensaje || "";
    document.getElementById("explorar-log").textContent = (datos.log || []).join("\n");
    document.getElementById("explorar-log").scrollTop = 1e9;

    if (datos.fase === "exploracion_manual_pendiente" && datos.prompt_exploracion) {
      const box = document.getElementById("explorar-prompt-box");
      box.classList.remove("oculto");
      document.getElementById("explorar-prompt-texto").value = datos.prompt_exploracion;
    }

    if (!FASES_TERMINALES.has(datos.fase)) {
      setTimeout(tick, 12000);
    }
  };
  tick();
}

document.getElementById("explorar-copiar").addEventListener("click", () => {
  const texto = document.getElementById("explorar-prompt-texto");
  texto.select();
  navigator.clipboard?.writeText(texto.value).catch(() => document.execCommand("copy"));
});

document.getElementById("ejecutar-copiar").addEventListener("click", () => {
  const texto = document.getElementById("ejecutar-prompt-texto");
  texto.select();
  navigator.clipboard?.writeText(texto.value).catch(() => document.execCommand("copy"));
});

// ---------- Vista: Excel ----------

async function onCambioProyectoExcel(proyecto) {
  const cont = document.getElementById("excel-contenido");
  const descargaBox = document.getElementById("excel-descarga-box");
  if (!proyecto) { cont.innerHTML = ""; descargaBox.classList.add("oculto"); return; }
  cont.innerHTML = "Cargando...";
  try {
    const datos = await apiGet(`/api/matriz/${encodeURIComponent(proyecto)}`);
    cont.innerHTML = renderizarMatrizExcel(datos.casos);
    if (datos.tiene_excel_original) {
      document.getElementById("excel-descarga").href = `/api/documento-excel/${encodeURIComponent(proyecto)}`;
      descargaBox.classList.remove("oculto");
    } else {
      descargaBox.classList.add("oculto");
    }
  } catch (e) {
    cont.innerHTML = `(error cargando la matriz: ${e.message})`;
    descargaBox.classList.add("oculto");
  }
}

function _escapeHtml(texto) {
  const div = document.createElement("div");
  div.textContent = texto == null ? "" : String(texto);
  return div.innerHTML;
}

function _formatearPasos(texto) {
  if (!texto) return "";
  // Un paso por linea independiente, sin importar como venga el texto
  // origen: separa primero por salto de linea real; si algun bloque
  // todavia trae varios pasos pegados en la misma linea (el Excel no
  // siempre trae el salto de linea entre "N. ...Texto." y el siguiente
  // "N+1."), los vuelve a separar buscando el patron "numero + punto"
  // que arranca cada paso.
  const lineas = String(texto).split(/\r?\n/).flatMap((linea) =>
    linea.split(/(?=\d+\.\s)/).map((p) => p.trim()).filter(Boolean)
  );
  return lineas.map((linea) => `<div>${_escapeHtml(linea)}</div>`).join("");
}

function renderizarMatrizExcel(casos) {
  if (!casos.length) return "<p>Este proyecto todavía no tiene casos en su matriz.</p>";
  const filas = casos.map((c) => `
    <tr>
      <td>${_escapeHtml(c.rf)}</td>
      <td>${_escapeHtml(c.cp)}</td>
      <td>${_escapeHtml(c.cu)}</td>
      <td>${_escapeHtml(c.name)}</td>
      <td>${_escapeHtml(c.desc)}</td>
      <td>${_escapeHtml(c.precond)}</td>
      <td>${_escapeHtml(c.datos)}</td>
      <td>${_escapeHtml(c.esperado)}</td>
      <td class="col-pasos">${_formatearPasos(c.pasos)}</td>
    </tr>`).join("");
  return `
    <p><em>${casos.length} caso(s)</em></p>
    <table class="reporte">
      <thead><tr><th>RF</th><th>CP</th><th>CU</th><th>Nombre</th><th>Descripción</th><th>Precondición</th><th>Datos</th><th>Resultado esperado</th><th class="col-pasos">Pasos</th></tr></thead>
      <tbody>${filas}</tbody>
    </table>
  `;
}

// ---------- Vista: Ejecutar pruebas ----------

async function onCambioProyectoEjecutar(proyecto) {
  const cont = document.getElementById("ejecutar-rf-lista");
  cont.innerHTML = "Cargando RF...";
  if (!proyecto) { cont.innerHTML = ""; return; }
  try {
    const { rf } = await apiGet(`/api/rf/${encodeURIComponent(proyecto)}`);
    cont.innerHTML = rf.map((r) => {
      const sinCasos = r.cp_generados === 0;
      return `<label class="rf-item ${sinCasos ? "sin-casos" : ""}">
        <input type="checkbox" value="${r.rf}" ${sinCasos ? "disabled" : ""}>
        ${r.rf} (${r.cp_generados}/${r.cp_total} generados)
      </label>`;
    }).join("");
  } catch (e) {
    cont.innerHTML = `(error cargando RF: ${e.message})`;
  }
}

document.getElementById("ejecutar-boton").addEventListener("click", async () => {
  const proyecto = document.getElementById("ejecutar-proyecto").value;
  if (!proyecto) return;
  const rfSeleccionados = Array.from(document.querySelectorAll("#ejecutar-rf-lista input:checked")).map((c) => c.value);
  if (rfSeleccionados.length === 0) {
    alert("Selecciona al menos un RF con casos generados.");
    return;
  }
  const video = document.getElementById("ejecutar-video").checked;

  document.getElementById("ejecutar-estado").classList.remove("oculto");
  document.getElementById("ejecutar-fase").textContent = "enviando...";
  document.getElementById("ejecutar-mensaje").textContent = "";
  document.getElementById("ejecutar-log").textContent = "";
  document.getElementById("ejecutar-progreso-box").classList.add("oculto");
  document.getElementById("ejecutar-prompt-box").classList.add("oculto");

  try {
    await apiPost(`/api/ejecutar/${encodeURIComponent(proyecto)}`, { rf: rfSeleccionados, video });
    pollearEstadoEjecutar(proyecto);
  } catch (e) {
    document.getElementById("ejecutar-fase").textContent = "error";
    document.getElementById("ejecutar-mensaje").textContent = e.message;
  }
});

function pollearEstadoEjecutar(proyecto) {
  const tick = async () => {
    let datos;
    try {
      datos = await apiGet(`/api/estado/${encodeURIComponent(proyecto)}`);
    } catch (e) {
      document.getElementById("ejecutar-mensaje").textContent = `(no se pudo consultar el estado: ${e.message})`;
      setTimeout(tick, 12000);
      return;
    }

    document.getElementById("ejecutar-fase").textContent = datos.fase || "—";
    document.getElementById("ejecutar-mensaje").textContent = datos.mensaje || "";
    document.getElementById("ejecutar-log").textContent = (datos.log || []).join("\n");
    document.getElementById("ejecutar-log").scrollTop = 1e9;

    const prog = datos.progreso;
    const progBox = document.getElementById("ejecutar-progreso-box");
    if (prog && prog.total) {
      progBox.classList.remove("oculto");
      document.getElementById("ejecutar-progreso").max = prog.total;
      document.getElementById("ejecutar-progreso").value = prog.actual;
      document.getElementById("ejecutar-progreso-texto").textContent = `${prog.actual}/${prog.total} — ${prog.cp_actual || ""}`;
    }

    if (datos.prompt_ejecucion) {
      const box = document.getElementById("ejecutar-prompt-box");
      box.classList.remove("oculto");
      document.getElementById("ejecutar-prompt-texto").value = datos.prompt_ejecucion;
    }

    if (datos.fase === "listo") {
      // Si hubo fallos (prompt_ejecucion presente), nos quedamos en esta
      // vista para que el prompt sea visible - no saltar solos al
      // reporte, que tapa el cuadro de ayuda.
      if (!datos.prompt_ejecucion) {
        mostrarVista("reporte");
        document.getElementById("reporte-proyecto").value = proyecto;
        cargarReporte(proyecto);
      }
      return;
    }
    if (!FASES_TERMINALES.has(datos.fase)) {
      setTimeout(tick, 12000);
    }
  };
  tick();
}

// ---------- Vista: Reporte ----------

document.getElementById("reporte-boton").addEventListener("click", () => {
  const proyecto = document.getElementById("reporte-proyecto").value;
  if (proyecto) cargarReporte(proyecto);
});

const CLASE_ESTADO = { "OK": "estado-OK", "OK PARCIAL": "estado-OKPARCIAL", "FALLIDO": "estado-FALLIDO", "NO OK": "estado-NOOK", "SIN CORRER": "estado-SINCORRER", "DECLINADO": "estado-DECLINADO", "BLOQUEADO": "estado-BLOQUEADO", "EN CONSULTA": "estado-ENCONSULTA" };

async function cargarReporte(proyecto) {
  const cont = document.getElementById("reporte-contenido");
  cont.innerHTML = "Cargando...";
  try {
    const datos = await apiGet(`/api/reporte/${encodeURIComponent(proyecto)}`);
    cont.innerHTML = renderizarReporte(datos);
  } catch (e) {
    cont.innerHTML = `<p>${e.message}</p>`;
  }
}

function renderizarReporte(datos) {
  const filasResumen = datos.resumen.map((r) => `
    <tr>
      <td>${_escapeHtml(r.rf)}</td>
      <td>${_escapeHtml(r.nombre || "")}</td>
      <td>${_escapeHtml(r.ventana || "")}</td>
      <td class="estado-OK">${r.ok}</td>
      <td class="estado-OKPARCIAL">${r.ok_parcial ?? 0}</td>
      <td class="estado-NOOK">${r.no_ok}</td>
      <td class="estado-FALLIDO">${r.fallido}</td>
      <td class="estado-BLOQUEADO">${r.bloqueado ?? 0}</td>
      <td class="estado-ENCONSULTA">${r.en_consulta ?? 0}</td>
      <td class="estado-SINCORRER">${r.sin_correr}</td>
      <td>${r.total}</td>
      <td>${r.pct_ok !== null ? r.pct_ok + "%" : "-"}</td>
    </tr>`).join("");

  const t = datos.total;
  const filaTotal = `
    <tr style="font-weight:bold">
      <td>TOTAL</td>
      <td></td>
      <td></td>
      <td class="estado-OK">${t.ok}</td>
      <td class="estado-OKPARCIAL">${t.ok_parcial ?? 0}</td>
      <td class="estado-NOOK">${t.no_ok}</td>
      <td class="estado-FALLIDO">${t.fallido}</td>
      <td class="estado-BLOQUEADO">${t.bloqueado ?? 0}</td>
      <td class="estado-ENCONSULTA">${t.en_consulta ?? 0}</td>
      <td class="estado-SINCORRER">${t.sin_correr}</td>
      <td>${t.total}</td>
      <td>${t.pct_ok !== null ? t.pct_ok + "%" : "-"}</td>
    </tr>`;

  const infoPorRf = {};
  datos.resumen.forEach((r) => { infoPorRf[r.rf] = r; });

  let rfActual = null;
  const filasDetalle = datos.detalle.map((d) => {
    let encabezado = "";
    if (d.rf !== rfActual) {
      rfActual = d.rf;
      const info = infoPorRf[rfActual] || {};
      const partes = [rfActual];
      if (info.nombre) partes.push(info.nombre);
      if (info.ventana) partes.push(`(ventana: ${info.ventana})`);
      encabezado = `<tr class="rf-header"><td colspan="10">${_escapeHtml(partes.join(" - "))}</td></tr>`;
    }
    const clase = CLASE_ESTADO[d.resultado] || "estado-NOOK";
    const faltaEvidencia = (d.resultado === "OK" || d.resultado === "OK PARCIAL") && (!d.tiene_video || !d.tiene_word);
    const celdaVideo = `<td class="${d.tiene_video ? "evidencia-si" : (d.resultado === "OK" ? "evidencia-falta" : "")}">${d.tiene_video ? "✓" : ""}</td>`;
    const celdaWord = `<td class="${d.tiene_word ? "evidencia-si" : (d.resultado === "OK" ? "evidencia-falta" : "")}">${d.tiene_word ? "✓" : ""}</td>`;
    return `${encabezado}<tr${faltaEvidencia ? ' title="Falta video y/o Word de evidencia"' : ""}>
      <td>${d.cp}</td>
      <td>${d.cu}</td>
      <td>${d.nombre}</td>
      <td class="${clase}">${d.resultado}</td>
      <td>${d.ultima_corrida || ""}</td>
      <td>${d.detalle || ""}</td>
      <td><strong>${d.hallazgos || ""}</strong></td>
      <td>${d.motivo_confirmado || ""}</td>
      ${celdaVideo}
      ${celdaWord}
    </tr>`;
  }).join("");

  return `
    <p><em>Generado: ${new Date(datos.generado).toLocaleString()}</em></p>
    <h3>Resumen por RF</h3>
    <table class="reporte">
      <thead><tr><th>RF</th><th>Nombre</th><th>Ventana</th><th>OK</th><th>OK parcial</th><th>NO OK</th><th>Fallido</th><th>Bloqueado</th><th>En consulta</th><th>Sin correr</th><th>Total</th><th>% OK</th></tr></thead>
      <tbody>${filasResumen}${filaTotal}</tbody>
    </table>
    <h3>Detalle por caso</h3>
    <table class="reporte">
      <thead><tr><th>CP</th><th>CU</th><th>Nombre</th><th>Resultado</th><th>Última corrida</th><th>Detalle</th><th>Hallazgos</th><th>Motivo confirmado</th><th>Video</th><th>Word</th></tr></thead>
      <tbody>${filasDetalle}</tbody>
    </table>
  `;
}

// ---------- Arranque ----------

mostrarVista("nuevo");


// ---------- Trazabilidad ----------

let trazaFilas = [];

function esc(t) {
  return String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

async function cargarTrazabilidad() {
  try {
    trazaFilas = (await apiGet("/api/trazabilidad")).filas;
  } catch (e) {
    document.getElementById("traza-contenido").textContent = `Error: ${e.message}`;
    return;
  }
  const selRol = document.getElementById("traza-rol");
  const actual = selRol.value;
  const roles = [...new Set(trazaFilas.flatMap((f) => f.roles))].sort();
  selRol.innerHTML = `<option value="">(todos)</option>` + roles.map((r) => `<option>${esc(r)}</option>`).join("");
  selRol.value = roles.includes(actual) ? actual : "";
  renderTrazabilidad();
}

function trazaIncompleta(f) {
  return !f.ventana || !f.roles.length || !f.ventanas_asociadas.length;
}

function renderTrazabilidad() {
  const texto = document.getElementById("traza-texto").value.trim().toLowerCase();
  const rol = document.getElementById("traza-rol").value;
  const soloInc = document.getElementById("traza-solo-incompletos").checked;
  const modo = document.getElementById("traza-modo").value;
  const filas = trazaFilas.filter((f) => {
    if (rol && !f.roles.includes(rol)) return false;
    if (soloInc && !trazaIncompleta(f)) return false;
    if (!texto) return true;
    const hay = [f.proyecto, f.rf, f.rf_nombre, f.ventana, ...f.ventanas_asociadas, ...f.roles].join(" ").toLowerCase();
    return hay.includes(texto);
  });
  const sinVentana = trazaFilas.filter((f) => !f.ventana).length;
  const sinRol = trazaFilas.filter((f) => !f.roles.length).length;
  const sinAsoc = trazaFilas.filter((f) => !f.ventanas_asociadas.length).length;
  document.getElementById("traza-resumen").textContent =
    `${filas.length} de ${trazaFilas.length} filas — sin ventana: ${sinVentana}, sin rol: ${sinRol}, sin ventana asociada: ${sinAsoc}`;
  document.getElementById("traza-contenido").innerHTML = modo === "rol" ? tablaPorRol(filas) : modo === "ventana" ? tablaPorVentana(filas) : tablaPorProyecto(filas);
  document.querySelectorAll(".traza-editar").forEach((b) => b.addEventListener("click", () => editarTraza(b.dataset.i)));
}

function celdaLista(items, vacio) {
  return items.length ? items.map((x) => `<span class="chip">${esc(x)}</span>`).join(" ") : `<span class="vacio">${vacio}</span>`;
}

function tablaPorProyecto(filas) {
  const filasHtml = filas.map((f) => {
    const i = trazaFilas.indexOf(f);
    const origen = f.ventana_origen === "sin_detectar" ? "" : ` <small class="vacio">(${esc(f.ventana_origen)})</small>`;
    return `<tr>
      <td>${esc(f.proyecto)}</td>
      <td>${esc(f.rf)}${f.rf_nombre ? `<br><small>${esc(f.rf_nombre)}</small>` : ""}</td>
      <td>${f.ventana ? esc(f.ventana) + origen : '<span class="vacio">sin detectar</span>'}</td>
      <td>${celdaLista(f.ventanas_asociadas, "pendiente de completar")}</td>
      <td>${celdaLista(f.roles, "sin rol en la matriz")}</td>
      <td>${f.cps}</td>
      <td><button type="button" class="traza-editar" data-i="${i}">Editar</button></td>
    </tr>`;
  }).join("");
  return `<table class="tabla"><thead><tr><th>Proyecto</th><th>RF</th><th>Ventana</th><th>Ventana asociada</th><th>Rol</th><th>CP</th><th></th></tr></thead><tbody>${filasHtml}</tbody></table>`;
}

function tablaPorVentana(filas) {
  const grupos = {};
  for (const f of filas) {
    (grupos[f.ventana || "(sin detectar)"] = grupos[f.ventana || "(sin detectar)"] || []).push(f);
  }
  const html = Object.keys(grupos).sort().map((v) => {
    const items = grupos[v];
    const asoc = [...new Set(items.flatMap((f) => f.ventanas_asociadas))];
    const roles = [...new Set(items.flatMap((f) => f.roles))].sort();
    const usos = [...new Set(items.map((f) => `${f.proyecto} (${f.rf})`))];
    const i = trazaFilas.indexOf(items[0]);
    return `<tr><td><strong>${esc(v)}</strong></td><td>${celdaLista(asoc, "pendiente de completar")}</td><td>${celdaLista(roles, "sin rol en la matriz")}</td><td>${celdaLista(usos, "—")}</td><td><button type="button" class="traza-editar" data-i="${i}" title="Edita el primer proyecto/RF del grupo">Editar</button></td></tr>`;
  }).join("");
  return `<table class="tabla"><thead><tr><th>Ventana</th><th>Ventana asociada</th><th>Rol</th><th>Proyecto (RF)</th><th></th></tr></thead><tbody>${html}</tbody></table>`;
}

function tablaPorRol(filas) {
  const porRol = {};
  for (const f of filas) {
    for (const r of f.roles.length ? f.roles : ["(sin rol)"]) {
      (porRol[r] = porRol[r] || []).push(f);
    }
  }
  const html = Object.keys(porRol).sort().map((r) => {
    const items = porRol[r];
    const ventanas = [...new Set(items.flatMap((f) => [f.ventana, ...f.ventanas_asociadas]).filter(Boolean))];
    const proyectos = [...new Set(items.map((f) => `${f.proyecto} (${f.rf})`))];
    return `<tr><td><strong>${esc(r)}</strong></td><td>${celdaLista(ventanas, "—")}</td><td>${celdaLista(proyectos, "—")}</td></tr>`;
  }).join("");
  return `<table class="tabla"><thead><tr><th>Rol</th><th>Ventanas (y asociadas)</th><th>Proyecto (RF)</th></tr></thead><tbody>${html}</tbody></table>`;
}

function editarTraza(i) {
  const f = trazaFilas[i];
  const ventana = prompt(`Ventana principal de ${f.proyecto} ${f.rf} (vacío = usar la detectada):`, f.ventana_origen === "manual" ? f.ventana : "");
  if (ventana === null) return;
  const asoc = prompt("Ventanas asociadas (separadas por ';'):", f.ventanas_asociadas.join("; "));
  if (asoc === null) return;
  const roles = prompt("Roles EXTRA a sumar a los detectados (separados por ';'):", "");
  if (roles === null) return;
  apiPost("/api/trazabilidad/manual", {
    proyecto: f.proyecto, rf: f.rf, ventana,
    ventanas_asociadas: asoc.split(";"), roles: roles.split(";"),
  }).then(cargarTrazabilidad).catch((e) => alert(e.message));
}

["traza-texto", "traza-rol", "traza-solo-incompletos", "traza-modo"].forEach((id) => {
  document.getElementById(id).addEventListener("input", renderTrazabilidad);
});


// ---------- Cobertura de pantallas ----------

let cobDatos = null;

async function cargarCobertura() {
  try {
    cobDatos = await apiGet("/api/cobertura");
  } catch (e) {
    document.getElementById("cob-contenido").textContent = `Error: ${e.message}`;
    return;
  }
  const r = cobDatos.resumen;
  document.getElementById("cob-cuentas").textContent = cobDatos.cuentas.length
    ? "Menú volcado de: " + cobDatos.cuentas.map((c) => `${c.cuenta} (${c.total} pantallas, ${c.fecha})`).join("; ")
    : "No hay menú volcado todavía: correr _framework/volcar_menu_real.py";
  const pct = (n) => (r.total ? Math.round((100 * n) / r.total) : 0);
  document.getElementById("cob-barra").innerHTML =
    `<span class="b-ok" style="width:${pct(r.cubierta)}%">${r.cubierta} cubiertas (${pct(r.cubierta)}%)</span>` +
    `<span class="b-pos" style="width:${pct(r.posible)}%"></span>` +
    `<span class="b-no" style="width:${pct(r.sin_probar)}%">${r.sin_probar} sin probar</span>`;
  const sel = document.getElementById("cob-nivel");
  const actual = sel.value;
  const niveles = [...new Set(cobDatos.filas.map((f) => f.primer_nivel))].sort();
  sel.innerHTML = `<option value="">(todos)</option>` + niveles.map((n) => `<option>${esc(n)}</option>`).join("");
  sel.value = niveles.includes(actual) ? actual : "";
  renderCobertura();
}

function renderCobertura() {
  if (!cobDatos) return;
  const texto = document.getElementById("cob-texto").value.trim().toLowerCase();
  const nivel = document.getElementById("cob-nivel").value;
  const estado = document.getElementById("cob-estado").value;
  const filas = cobDatos.filas.filter((f) =>
    (!nivel || f.primer_nivel === nivel) && (!estado || f.estado === estado) &&
    (!texto || f.ruta.toLowerCase().includes(texto)));
  document.getElementById("cob-resumen").textContent = `${filas.length} de ${cobDatos.filas.length} pantallas`;
  const etq = { cubierta: "Cubierta", posible: "Posible", sin_probar: "Sin probar" };
  document.getElementById("cob-contenido").innerHTML =
    `<table class="tabla"><thead><tr><th>Ruta de menú</th><th>Estado</th><th>Proyecto (RF)</th></tr></thead><tbody>` +
    filas.map((f) => `<tr><td>${esc(f.ruta)}</td><td><span class="est est-${f.estado}">${etq[f.estado]}</span></td><td>${celdaLista(f.proyectos, "—")}</td></tr>`).join("") +
    `</tbody></table>`;
  const h = cobDatos.huerfanas;
  document.getElementById("cob-huerfanas").innerHTML = h.length
    ? `<h3>En el Excel pero no en el menú volcado (${h.length})</h3><p class="nota">La cuenta usada no las ve o se renombraron.</p>` +
      `<ul>${h.map((x) => `<li>${esc(x.primer_nivel)} &gt; ${esc(x.pantalla)} — ${esc(x.proyecto)} ${esc(x.rf)}</li>`).join("")}</ul>`
    : "";
}

["cob-texto", "cob-nivel", "cob-estado"].forEach((id) => {
  document.getElementById(id).addEventListener("input", renderCobertura);
});
