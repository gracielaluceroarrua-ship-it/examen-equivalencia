from datetime import datetime
import json
import time
import requests
import streamlit as st

st.set_page_config(
    page_title="Evaluación de Lectura en Inglés — Fotografía",
    page_icon="📷",
    layout="wide",
)

DURACION_MAX_SEGUNDOS = 60 * 60  # Máximo 1 hora (3600 segundos)
RUTA_JSON = "examen_fotografia.json"


@st.cache_data
def cargar_caso(ruta: str) -> dict:
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def inicializar_estado():
    if "inicio_timestamp" not in st.session_state:
        st.session_state.inicio_timestamp = time.time()
    if "bloque_actual" not in st.session_state:
        st.session_state.bloque_actual = 0
    if "finalizado" not in st.session_state:
        st.session_state.finalizado = False
    if "enviado_sheets" not in st.session_state:
        st.session_state.enviado_sheets = False


def segundos_restantes() -> int:
    transcurrido = int(time.time() - st.session_state.inicio_timestamp)
    return max(0, DURACION_MAX_SEGUNDOS - transcurrido)


def formatear_tiempo(seg: int) -> str:
    horas = seg // 3600
    minutos = (seg % 3600) // 60
    segundos = seg % 60
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"


@st.fragment(run_every=10)
def mostrar_cronometro():
    restante = segundos_restantes()
    etiqueta = formatear_tiempo(restante)
    if restante == 0:
        st.error(f"⏱️ Tiempo agotado ({etiqueta}). Se alcanzó el límite de 1 hora.")
    elif restante <= 300:
        st.warning(f"⏱️ Tiempo restante: **{etiqueta}** (5 minutos o menos)")
    else:
        st.info(f"⏱️ Tiempo restante: **{etiqueta}** (máx. 1 hora)")


def enviar_a_sheets(webhook_url: str, payload: dict, reintentos: int = 2) -> tuple[bool, str]:
    ultimo_error = ""
    for intento in range(reintentos + 1):
        try:
            r = requests.post(webhook_url, json=payload, timeout=20)
            if r.status_code == 200:
                try:
                    resp = r.json()
                except Exception:
                    resp = {}
                if isinstance(resp, dict) and resp.get("status") == "error":
                    return False, f"Error en planilla: {resp.get('message')}"
                return True, ""
            ultimo_error = f"HTTP {r.status_code}"
        except Exception as exc:
            ultimo_error = str(exc)

        if intento < reintentos:
            time.sleep(1.5 * (intento + 1))

    return False, ultimo_error


def render_contexto_y_texto(caso: dict, meta: dict, expandido_texto: bool = True):
    if caso.get("instruccion_general"):
        st.info(caso["instruccion_general"])

    with st.expander("📚 Datos bibliográficos y fuente (clic para ver/ocultar)", expanded=True):
        st.markdown(f"**Documento:** {meta.get('titulo_documento', '')}")
        st.markdown(f"**Autor / Institución:** {meta.get('institucion_autora', '')}")
        url = meta.get("url_fuente", "")
        if url:
            st.markdown(f"**Enlace al recurso:** [{url}]({url})")
        st.markdown(
            f"**Área:** {caso.get('area_destino', '')} | "
            f"**Acceso:** {meta.get('licencia_acceso', '')}"
        )

    situacion = meta.get("situacion_problema", caso.get("situacion_problema", ""))
    if situacion:
        st.warning(f"**Situación y objetivo de lectura:** {situacion}")

    if caso.get("instruccion_lectura"):
        st.markdown(caso["instruccion_lectura"])

    with st.expander("📖 Fragmentos seleccionados del curso (clic para ver/ocultar)", expanded=expandido_texto):
        for p in caso["parrafos"]:
            titulo_p = f" — {p['titulo']}" if p.get("titulo") else ""
            st.markdown(f"**[Fragmento {p['numero']}{titulo_p}]** {p['texto']}")


inicializar_estado()
caso = cargar_caso(RUTA_JSON)
meta = caso["metadatos_bibliograficos"]

# --- ENCABEZADO Y CRONÓMETRO ---
st.title("Lectura en Inglés — Fundamentos de Fotografía")
col_t1, col_t2 = st.columns([2, 1])
with col_t1:
    st.caption("Evaluación autoadministrada · Avance por etapas · Registro automático")
with col_t2:
    mostrar_cronometro()

modo_vista = st.radio(
    "Formato de visualización",
    ["📱 Celular / Una columna", "💻 Escritorio / Dos columnas"],
    horizontal=True,
    index=0,
)
es_dos_columnas = modo_vista.startswith("💻")

# --- PASO 0: DATOS DEL ESTUDIANTE ---
with st.expander("👤 Datos del/de la estudiante", expanded=(st.session_state.bloque_actual == 0)):
    apellido = st.text_input("Apellido", key="est_apellido")
    nombre = st.text_input("Nombre", key="est_nombre")
    dni = st.text_input("DNI / N.º de Registro", key="est_dni")

    if st.session_state.bloque_actual == 0:
        if st.button("Comenzar evaluación →", type="primary", use_container_width=True):
            if not apellido.strip() or not nombre.strip() or not dni.strip():
                st.error("Completa Apellido, Nombre y DNI para iniciar.")
            else:
                st.session_state.bloque_actual = 1
                st.rerun()

if st.session_state.bloque_actual == 0:
    render_contexto_y_texto(caso, meta, expandido_texto=True)
    st.stop()

tiempo_vencido = segundos_restantes() == 0


def render_actividades():
    avance = st.session_state.bloque_actual

    progreso_val = min(1.0, (avance - 1) / 5.0)
    st.progress(progreso_val, text=f"Etapa {min(avance, 5)} de 5")

    # --- BLOQUE 1 ---
    st.markdown("### Bloque 1: Género discursivo y propósito comunicativo")
    b1 = caso["bloque_1"]
    if b1.get("instruccion_previa"):
        st.caption(b1["instruccion_previa"])
    st.write(b1["consigna"])

    preg_gen = b1["pregunta_genero"]
    resp_b1_gen = st.radio(
        preg_gen["consigna"],
        preg_gen["opciones"],
        index=None,
        key="b1_gen",
        disabled=(avance > 1 or tiempo_vencido),
    )

    preg_prop = b1["pregunta_proposito"]
    resp_b1_prop = st.radio(
        preg_prop["consigna"],
        preg_prop["opciones"],
        index=None,
        key="b1_prop",
        disabled=(avance > 1 or tiempo_vencido),
    )

    if avance == 1 and not tiempo_vencido:
        if st.button("Confirmar Bloque 1 →", type="primary", use_container_width=True):
            if resp_b1_gen is None or resp_b1_prop is None:
                st.warning("Responde ambas preguntas del Bloque 1 antes de continuar.")
            else:
                st.session_state.bloque_actual = 2
                st.rerun()

    # --- BLOQUE 2 ---
    if avance >= 2:
        st.divider()
        st.markdown("### Bloque 2: Localización temática en los fragmentos")
        b2 = caso["bloque_2"]
        if b2.get("instruccion_previa"):
            st.caption(b2["instruccion_previa"])
        st.write(b2["consigna"])

        opciones_frag = ["Seleccionar..."] + [
            f"Fragmento {p['numero']}" for p in caso["parrafos"]
        ]
        resp_b2 = []
        for idx, item in enumerate(b2["items"]):
            sel = st.selectbox(
                f"{idx + 1}. {item['enunciado']}",
                opciones_frag,
                key=f"b2_{idx}",
                disabled=(avance > 2 or tiempo_vencido),
            )
            resp_b2.append(sel)

        if avance == 2 and not tiempo_vencido:
            if st.button("Confirmar Bloque 2 →", type="primary", use_container_width=True):
                if any(x == "Seleccionar..." for x in resp_b2):
                    st.warning("Selecciona un fragmento para cada enunciado antes de continuar.")
                else:
                    st.session_state.bloque_actual = 3
                    st.rerun()

    # --- BLOQUE 3 ---
    if avance >= 3:
        st.divider()
        st.markdown("### Bloque 3: Relaciones lógicas y conceptos técnicos en contexto")
        b3 = caso["bloque_3"]
        if b3.get("instruccion_previa"):
            st.caption(b3["instruccion_previa"])
        st.write(b3["consigna"])

        resp_b3 = []
        for idx, preg in enumerate(b3["preguntas"]):
            st.markdown(f"**{idx + 1}.** *{preg['fragmento']}*")
            r3 = st.radio(
                "Interpretación:",
                preg["opciones"],
                index=None,
                key=f"b3_{idx}",
                disabled=(avance > 3 or tiempo_vencido),
            )
            resp_b3.append(r3)

        if avance == 3 and not tiempo_vencido:
            if st.button("Confirmar Bloque 3 →", type="primary", use_container_width=True):
                if any(x is None for x in resp_b3):
                    st.warning("Responde las preguntas del Bloque 3 antes de continuar.")
                else:
                    st.session_state.bloque_actual = 4
                    st.rerun()

    # --- BLOQUE 4 ---
    if avance >= 4:
        st.divider()
        st.markdown("### Bloque 4: Reelaboración de la información al español")
        b4 = caso["bloque_4"]
        if b4.get("instruccion_previa"):
            st.caption(b4["instruccion_previa"])

        resp_b4 = st.text_area(
            b4["consigna"],
            height=130,
            max_chars=550,
            key="b4_texto",
            disabled=(avance > 4 or tiempo_vencido),
            placeholder="Escribe tu síntesis en español basada solo en el texto...",
        )
        palabras_b4 = len(resp_b4.split()) if resp_b4.strip() else 0
        st.caption(f"Palabras: {palabras_b4} (sugerido: hasta 65).")

        if avance == 4 and not tiempo_vencido:
            if st.button("Confirmar Bloque 4 →", type="primary", use_container_width=True):
                if not resp_b4.strip():
                    st.warning("Escribe tu síntesis en español antes de continuar.")
                else:
                    st.session_state.bloque_actual = 5
                    st.rerun()

    # --- BLOQUE 5 ---
    if avance >= 5:
        st.divider()
        st.markdown("### Bloque 5: Auditoría de traducción y síntesis")
        b5 = caso["bloque_5"]
        if b5.get("instruccion_previa"):
            st.caption(b5["instruccion_previa"])

        st.info(f"**Traducción de referencia:**\n\n_{b5['traduccion_automatica']}_")
        resp_b5_trad = st.radio(
            b5["pregunta_traduccion"]["consigna"],
            b5["pregunta_traduccion"]["opciones"],
            index=None,
            key="b5_trad",
            disabled=(st.session_state.finalizado or tiempo_vencido),
        )

        st.error(f"**Síntesis defectuosa para auditar:**\n\n_{b5['resumen_ia_defectuoso']}_")
        resp_b5_ia = st.radio(
            b5["pregunta_resumen_ia"]["consigna"],
            b5["pregunta_resumen_ia"]["opciones"],
            index=None,
            key="b5_ia",
            disabled=(st.session_state.finalizado or tiempo_vencido),
        )

        resp_b5_ctx = st.radio(
            b5["pregunta_valoracion_contexto"]["consigna"],
            b5["pregunta_valoracion_contexto"]["opciones"],
            index=None,
            key="b5_ctx",
            disabled=(st.session_state.finalizado or tiempo_vencido),
        )

        st.divider()
        if st.button(
            "Finalizar y enviar respuestas",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.finalizado,
        ):
            if not apellido.strip() or not nombre.strip() or not dni.strip():
                st.error("Verifica que Apellido, Nombre y DNI estén completos.")
            elif None in (resp_b5_trad, resp_b5_ia, resp_b5_ctx) and not tiempo_vencido:
                st.warning("Completa las tres preguntas del Bloque 5 antes de finalizar.")
            else:
                st.session_state.finalizado = True
                st.rerun()

    # --- RESUMEN Y CONFIRMACIÓN DE ENVÍO ---
    if st.session_state.finalizado or tiempo_vencido:
        st.divider()
        b1_gen_val = st.session_state.get("b1_gen")
        b1_prop_val = st.session_state.get("b1_prop")
        b2_vals = [st.session_state.get(f"b2_{i}") for i in range(len(caso["bloque_2"]["items"]))]
        b3_vals = [st.session_state.get(f"b3_{i}") for i in range(len(caso["bloque_3"]["preguntas"]))]
        b4_val = st.session_state.get("b4_texto", "")
        b5_trad_val = st.session_state.get("b5_trad")
        b5_ia_val = st.session_state.get("b5_ia")
        b5_ctx_val = st.session_state.get("b5_ctx")

        aciertos = 0
        total_objetivos = (
            2
            + len(caso["bloque_2"]["items"])
            + len(caso["bloque_3"]["preguntas"])
            + 3
        )

        ok_b1_gen = b1_gen_val == caso["bloque_1"]["pregunta_genero"]["correcta"]
        ok_b1_prop = b1_prop_val == caso["bloque_1"]["pregunta_proposito"]["correcta"]
        aciertos += int(ok_b1_gen) + int(ok_b1_prop)

        oks_b2 = [b2_vals[i] == item["correcta"] for i, item in enumerate(caso["bloque_2"]["items"])]
        aciertos += sum(oks_b2)

        oks_b3 = [b3_vals[i] == preg["correcta"] for i, preg in enumerate(caso["bloque_3"]["preguntas"])]
        aciertos += sum(oks_b3)

        b5 = caso["bloque_5"]
        ok_b5_trad = b5_trad_val == b5["pregunta_traduccion"]["correcta"]
        ok_b5_ia = b5_ia_val == b5["pregunta_resumen_ia"]["correcta"]
        ok_b5_ctx = b5_ctx_val == b5["pregunta_valoracion_contexto"]["correcta"]
        aciertos += sum([ok_b5_trad, ok_b5_ia, ok_b5_ctx])

        porcentaje_auto = round((aciertos / total_objetivos) * 100, 1) if total_objetivos else 0.0
        fecha_envio = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        payload_sheet = {
            "fecha_hora": fecha_envio,
            "apellido": apellido.strip(),
            "nombre": nombre.strip(),
            "dni": dni.strip(),
            "caso": caso["id_caso"],
            "aciertos": aciertos,
            "porcentaje": porcentaje_auto,
            "respuesta_b4": b4_val.strip(),
        }

        webhook_url = st.secrets.get("GSHEET_WEBHOOK_URL", "")
        if not st.session_state.enviado_sheets and webhook_url:
            with st.spinner("Registrando respuestas..."):
                ok_envio, detalle_error = enviar_a_sheets(webhook_url, payload_sheet, reintentos=2)
            if ok_envio:
                st.session_state.enviado_sheets = True

        if st.session_state.enviado_sheets:
            st.success(
                f"✅ **Envío confirmado** ({fecha_envio}) para **{apellido.strip()}, {nombre.strip()}** "
                f"(DNI: {dni.strip()}). Ítems objetivos: **{aciertos}/{total_objetivos} ({porcentaje_auto} %)**."
            )
        elif webhook_url:
            st.error(
                f"⚠️ No se pudo confirmar el envío automático ({detalle_error}). "
                "Toma una captura de este resumen y avisa al equipo docente."
            )
        else:
            st.info("Webhook no configurado en Secrets; se muestra únicamente el resumen local.")

        st.markdown("### Resumen de respuestas")
        st.markdown(f"- **Bloque 1.1 (Género):** {'✅ Correcta' if ok_b1_gen else '❌ Incorrecta'}")
        st.markdown(f"- **Bloque 1.2 (Propósito):** {'✅ Correcta' if ok_b1_prop else '❌ Incorrecta'}")
        st.markdown(f"- **Bloque 2 (Localización):** **{sum(oks_b2)}/{len(oks_b2)}** correctas.")
        st.markdown(f"- **Bloque 3 (Estructuras):** **{sum(oks_b3)}/{len(oks_b3)}** correctas.")
        st.markdown(
            f"- **Bloque 5 (Auditoría):** **{sum([ok_b5_trad, ok_b5_ia, ok_b5_ctx])}/3** correctas."
        )
        st.markdown("- **Bloque 4 (Síntesis en español — sujeta a revisión docente):**")
        st.write(b4_val.strip() or "_(Sin respuesta registrada)_")

        with st.expander("Criterios de referencia y trazabilidad", expanded=False):
            st.markdown(f"- **Bloque 1.1:** *{caso['bloque_1']['pregunta_genero']['trazabilidad']}*")
            st.markdown(f"- **Bloque 1.2:** *{caso['bloque_1']['pregunta_proposito']['trazabilidad']}*")
            for i, preg in enumerate(caso["bloque_3"]["preguntas"]):
                st.markdown(f"- **Bloque 3.{i + 1}:** *{preg['trazabilidad']}*")
            st.markdown("**Criterios Bloque 4:**")
            for crit in caso["bloque_4"]["criterios_clave"]:
                st.markdown(f"  - {crit}")


if es_dos_columnas:
    col_izq, col_der = st.columns([1.0, 1.25], gap="large")
    with col_izq:
        render_contexto_y_texto(caso, meta, expandido_texto=True)
    with col_der:
        render_actividades()
else:
    render_contexto_y_texto(caso, meta, expandido_texto=True)
    st.divider()
    render_actividades()
