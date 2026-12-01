from datetime import datetime
import json
import os
import time
from fpdf import FPDF
import requests
import streamlit as st

st.set_page_config(
    page_title="Coloquio de Equivalencia — Lectura en Inglés",
    page_icon="📄",
    layout="wide",
)

DURACION_MAX_SEGUNDOS = 60 * 60  # Máximo 1 hora (3600 segundos)
RUTA_FUENTE_TTF = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
RUTA_FUENTE_TTF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


@st.cache_data
def cargar_caso(ruta: str) -> dict:
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def limpiar_ascii(texto: str) -> str:
    reemplazos = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
        "ñ": "n", "Ñ": "N", "ü": "u", "Ü": "U",
        "—": "-", "–": "-", "º": "o", "°": "o",
        "«": '"', "»": '"', "“": '"', "”": '"', "’": "'",
    }
    for orig, dest in reemplazos.items():
        texto = texto.replace(orig, dest)
    return texto


def generar_pdf_comprobante(datos: dict) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    usa_unicode = os.path.exists(RUTA_FUENTE_TTF) and os.path.exists(RUTA_FUENTE_TTF_BOLD)
    if usa_unicode:
        pdf.add_font("DejaVu", "", RUTA_FUENTE_TTF)
        pdf.add_font("DejaVu", "B", RUTA_FUENTE_TTF_BOLD)
        familia = "DejaVu"
    else:
        familia = "Helvetica"

    def txt(valor: str) -> str:
        return valor if usa_unicode else limpiar_ascii(valor)

    def linea_multilinea(texto: str, alto: float = 5.5) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, alto, txt(texto), new_x="LMARGIN", new_y="NEXT")

    # Encabezado institucional
    pdf.set_font(familia, "B", 13)
    linea_multilinea("COMPROBANTE DE EVALUACIÓN — COLOQUIO DE EQUIVALENCIA", alto=8)
    pdf.set_font(familia, "", 9.5)
    linea_multilinea("Eje de Comprensión Lectora en Inglés (UNSL)", alto=6)
    linea_multilinea(f"Fecha y hora de envío: {datos['fecha_hora']}", alto=6)
    pdf.ln(4)

    # 1. Datos del estudiante
    pdf.set_font(familia, "B", 10.5)
    linea_multilinea("1. Datos del/de la estudiante", alto=7)
    pdf.set_font(familia, "", 9.5)
    est = datos["estudiante"]
    linea_multilinea(f"Apellido: {est['apellido']}")
    linea_multilinea(f"Nombre: {est['nombre']}")
    linea_multilinea(f"DNI / N.º de Registro: {est['dni']}")
    pdf.ln(3)

    # 2. Texto y fuente evaluada
    pdf.set_font(familia, "B", 10.5)
    linea_multilinea("2. Texto y fuente bibliográfica evaluada", alto=7)
    pdf.set_font(familia, "", 9.5)
    fuente = datos["fuente_bibliografica"]
    linea_multilinea(f"Documento: {fuente.get('titulo_documento', '')}")
    linea_multilinea(f"Institución / Fuente: {fuente.get('institucion_autora', '')}")
    linea_multilinea(f"URL de origen: {fuente.get('url_fuente', '')}")
    pdf.ln(3)

    # 3. Resultado automático de ítems objetivos
    pdf.set_font(familia, "B", 10.5)
    linea_multilinea("3. Resultado preliminar en ítems objetivos (Bloques 1, 2, 3 y 5)", alto=7)
    pdf.set_font(familia, "", 9.5)
    res = datos["resultado_objetivo"]
    linea_multilinea(
        f"Aciertos registrados: {res['aciertos']} de {res['total']} ({res['porcentaje']} %)"
    )
    pdf.ln(3)

    # 4. Respuesta enviada en Bloque 4
    pdf.set_font(familia, "B", 10.5)
    linea_multilinea("4. Reelaboración al español enviada (Bloque 4)", alto=7)
    pdf.set_font(familia, "", 9.5)
    texto_b4 = datos["respuesta_bloque_4_espanol"].strip() or "(Sin respuesta registrada)"
    linea_multilinea(texto_b4)
    pdf.ln(5)

    # Nota informativa de cierre (sin espacios para completar)
    pdf.set_font(familia, "", 8.5)
    linea_multilinea(
        "Constancia emitida automáticamente por el sistema de evaluación. "
        "El resultado definitivo del coloquio queda sujeto a la valoración docente de la "
        "producción escrita del Bloque 4 y su posterior registro en acta institucional.",
        alto=5,
    )

    return bytes(pdf.output())


def inicializar_estado():
    if "inicio_timestamp" not in st.session_state:
        st.session_state.inicio_timestamp = time.time()
    if "bloque_actual" not in st.session_state:
        st.session_state.bloque_actual = 0
    if "finalizado" not in st.session_state:
        st.session_state.finalizado = False


def segundos_restantes() -> int:
    transcurrido = int(time.time() - st.session_state.inicio_timestamp)
    return max(0, DURACION_MAX_SEGUNDOS - transcurrido)


def formatear_tiempo(seg: int) -> str:
    horas = seg // 3600
    minutos = (seg % 3600) // 60
    segundos = seg % 60
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"


@st.fragment(run_every=1)
def mostrar_cronometro():
    restante = segundos_restantes()
    etiqueta = formatear_tiempo(restante)
    if restante == 0:
        st.error(f"⏱️ Tiempo agotado ({etiqueta}). Se alcanzó el límite de 1 hora.")
    elif restante <= 300:
        st.warning(f"⏱️ Tiempo restante: **{etiqueta}** (5 minutos o menos)")
    else:
        st.info(f"⏱️ Tiempo restante: **{etiqueta}** (máx. 1 hora)")


def render_contexto_y_texto(caso: dict, meta: dict, expandido_texto: bool = True):
    if caso.get("instruccion_general"):
        st.info(caso["instruccion_general"])

    with st.expander("📚 Datos bibliográficos y fuente (clic para ver/ocultar)", expanded=True):
        st.markdown(f"**Documento:** {meta.get('titulo_documento', '')}")
        st.markdown(f"**Institución:** {meta.get('institucion_autora', '')}")
        if meta.get("tipo_fuente"):
            st.markdown(f"**Tipo:** {meta['tipo_fuente']}")
        url = meta.get("url_fuente", "")
        if url:
            st.markdown(f"**URL:** [{url}]({url})")
        st.markdown(f"**Área:** {caso.get('area_destino', '')} | **Acceso:** {meta.get('licencia_acceso', '')}")
        if meta.get("proposito_comunicativo"):
            st.caption(f"Propósito: {meta['proposito_comunicativo']}")

    situacion = meta.get("situacion_problema", caso.get("situacion_problema", ""))
    if situacion:
        st.warning(f"**Situación y objetivo de lectura:** {situacion}")

    if caso.get("instruccion_lectura"):
        st.markdown(caso["instruccion_lectura"])

    with st.expander("📖 Texto fuente completo (clic para ver/ocultar)", expanded=expandido_texto):
        for p in caso["parrafos"]:
            st.markdown(f"**[Párrafo {p['numero']}]** {p['texto']}")


inicializar_estado()
caso = cargar_caso("examen_fotografia.json")
meta = caso["metadatos_bibliograficos"]

# --- ENCABEZADO Y CRONÓMETRO ---
st.title("Equivalencia — Lectura en Inglés")
col_t1, col_t2 = st.columns([2, 1])
with col_t1:
    st.caption("Examen breve autoadministrado · Avance por etapas · Trazable al texto")
with col_t2:
    mostrar_cronometro()

# Preferencia de diseño (amigable para teléfono por defecto)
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
    if caso["bloque_1"].get("instruccion_previa"):
        st.caption(caso["bloque_1"]["instruccion_previa"])
    st.write(caso["bloque_1"]["consigna"])

    preg_gen = caso["bloque_1"]["pregunta_genero"]
    resp_b1_gen = st.radio(
        preg_gen["consigna"],
        preg_gen["opciones"],
        index=None,
        key="b1_gen",
        disabled=(avance > 1 or tiempo_vencido),
    )

    preg_prop = caso["bloque_1"]["pregunta_proposito"]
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
        st.markdown("### Bloque 2: Estructura y localización rápida")
        if caso["bloque_2"].get("instruccion_previa"):
            st.caption(caso["bloque_2"]["instruccion_previa"])
        st.write(caso["bloque_2"]["consigna"])
        opciones_parrafos = [
            "Seleccionar...",
            "Párrafo 1",
            "Párrafo 2",
            "Párrafo 3",
            "Párrafo 4",
        ]
        resp_b2 = []
        for idx, item in enumerate(caso["bloque_2"]["items"]):
            sel = st.selectbox(
                f"{idx + 1}. {item['enunciado']}",
                opciones_parrafos,
                key=f"b2_{idx}",
                disabled=(avance > 2 or tiempo_vencido),
            )
            resp_b2.append(sel)

        if avance == 2 and not tiempo_vencido:
            if st.button("Confirmar Bloque 2 →", type="primary", use_container_width=True):
                if any(x == "Seleccionar..." for x in resp_b2):
                    st.warning("Completa los 4 párrafos antes de continuar.")
                else:
                    st.session_state.bloque_actual = 3
                    st.rerun()

    # --- BLOQUE 3 ---
    if avance >= 3:
        st.divider()
        st.markdown("### Bloque 3: Estructuras léxico-gramaticales en contexto")
        if caso["bloque_3"].get("instruccion_previa"):
            st.caption(caso["bloque_3"]["instruccion_previa"])
        st.write(caso["bloque_3"]["consigna"])
        resp_b3 = []
        for idx, preg in enumerate(caso["bloque_3"]["preguntas"]):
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
                    st.warning("Responde las 3 preguntas antes de continuar.")
                else:
                    st.session_state.bloque_actual = 4
                    st.rerun()

    # --- BLOQUE 4 ---
    if avance >= 4:
        st.divider()
        st.markdown("### Bloque 4: Reelaboración de la información al español")
        if caso["bloque_4"].get("instruccion_previa"):
            st.caption(caso["bloque_4"]["instruccion_previa"])
        resp_b4 = st.text_area(
            caso["bloque_4"]["consigna"],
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
        st.markdown("### Bloque 5: Auditoría de salida automática y valoración")
        b5 = caso["bloque_5"]
        if b5.get("instruccion_previa"):
            st.caption(b5["instruccion_previa"])

        st.info(f"**Traducción automática (Párrafo 4):**\n\n_{b5['traduccion_automatica']}_")
        resp_b5_trad = st.radio(
            b5["pregunta_traduccion"]["consigna"],
            b5["pregunta_traduccion"]["opciones"],
            index=None,
            key="b5_trad",
            disabled=(st.session_state.finalizado or tiempo_vencido),
        )

        st.error(f"**Resumen automático por IA:**\n\n_{b5['resumen_ia_defectuoso']}_")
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
            "Finalizar examen y generar comprobante (.pdf)",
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

    # --- RESULTADOS Y DESCARGA DE COMPROBANTE PDF ---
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
        total_objetivos = 12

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

        porcentaje_auto = round((aciertos / total_objetivos) * 100, 1)

        st.success(
            f"Resultado preliminar en ítems objetivos: **{aciertos}/{total_objetivos} ({porcentaje_auto} %)**."
        )

        with st.expander("Retroalimentación y trazabilidad", expanded=False):
            st.markdown(
                f"- **Bloque 1.1 (Género):** {'✅' if ok_b1_gen else '❌'} "
                f"*{caso['bloque_1']['pregunta_genero']['trazabilidad']}*"
            )
            st.markdown(
                f"- **Bloque 1.2 (Propósito):** {'✅' if ok_b1_prop else '❌'} "
                f"*{caso['bloque_1']['pregunta_proposito']['trazabilidad']}*"
            )
            st.markdown(f"- **Bloque 2:** {sum(oks_b2)}/4 aciertos.")
            for i, preg in enumerate(caso["bloque_3"]["preguntas"]):
                st.markdown(f"- **Bloque 3.{i + 1}:** {'✅' if oks_b3[i] else '❌'} *{preg['trazabilidad']}*")
            st.markdown(f"- **Bloque 5:** {sum([ok_b5_trad, ok_b5_ia, ok_b5_ctx])}/3 aciertos.")
            st.markdown("**Criterios Bloque 4:**")
            for crit in caso["bloque_4"]["criterios_clave"]:
                st.markdown(f"  - {crit}")

        registro = {
            "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "estudiante": {
                "apellido": apellido,
                "nombre": nombre,
                "dni": dni,
            },
            "caso_evaluado": caso["id_caso"],
            "fuente_bibliografica": meta,
            "resultado_objetivo": {
                "aciertos": aciertos,
                "total": total_objetivos,
                "porcentaje": porcentaje_auto,
            },
            "respuesta_bloque_4_espanol": b4_val,
        }

        # Envío opcional a Google Sheets si está configurado en st.secrets
        if not st.session_state.get("enviado_sheets", False):
            webhook_url = st.secrets.get("GSHEET_WEBHOOK_URL", "")
            if webhook_url:
                payload_sheet = {
                    "fecha_hora": registro["fecha_hora"],
                    "apellido": apellido,
                    "nombre": nombre,
                    "dni": dni,
                    "caso": caso["id_caso"],
                    "aciertos": aciertos,
                    "porcentaje": porcentaje_auto,
                    "respuesta_b4": b4_val.strip(),
                }
                try:
                    r = requests.post(webhook_url, json=payload_sheet, timeout=10)
                    if r.status_code == 200:
                        st.session_state.enviado_sheets = True
                        st.toast("Registro enviado a la planilla docente.", icon="✅")
                except Exception:
                    st.warning("No se pudo sincronizar con la planilla en este momento; descarga tu comprobante.")

        pdf_bytes = generar_pdf_comprobante(registro)
        st.download_button(
            label="📥 Descargar comprobante en PDF (.pdf)",
            data=pdf_bytes,
            file_name=f"comprobante_equivalencia_{dni or 'sin_dni'}_{caso['id_caso']}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )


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
