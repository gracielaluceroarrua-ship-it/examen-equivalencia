import json
from datetime import datetime
import streamlit as st

st.set_page_config(
    page_title="Coloquio de Equivalencia - Comprensión Lectora en Inglés",
    page_icon="📄",
    layout="wide",
)


@st.cache_data
def cargar_caso(ruta: str) -> dict:
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


caso = cargar_caso("examen_fotografia.json")
meta = caso["metadatos_bibliograficos"]

st.title("Validación de Equivalencia — Eje de Comprensión Lectora (Inglés)")
st.caption("Instrumento autoadministrado con trazabilidad textual y auditoría crítica")

# --- SIDEBAR: DATOS DEL ESTUDIANTE ---
with st.sidebar:
    st.header("Datos del/de la estudiante")
    nombre = st.text_input("Apellido y Nombres")
    dni = st.text_input("DNI / N.º de Registro")
    carrera_origen = st.text_input("Carrera de origen (donde aprobó Inglés)")
    carrera_destino = st.text_input("Carrera de destino actual")
    motivo = st.selectbox(
        "Motivo del coloquio",
        [
            "Cambio de área disciplinar",
            "Más de 5 años desde la aprobación",
            "Ambos motivos",
        ],
    )
    st.divider()
    st.info(
        "Completa todos los bloques y presiona **Finalizar y generar comprobante** "
        "al pie del formulario."
    )

# --- PANEL DE CONTEXTO BIBLIOGRÁFICO Y SITUACIÓN ---
st.subheader("1. Contexto bibliográfico y situación de lectura")

with st.container(border=True):
    col_meta1, col_meta2 = st.columns([2, 1])
    with col_meta1:
        st.markdown(f"**Título del documento:** {meta['titulo_documento']}")
        st.markdown(f"**Institución / Fuente:** {meta['institucion_autora']}")
        st.markdown(f"**Tipo de publicación:** {meta['tipo_fuente']}")
        st.markdown(f"**Dirección de la fuente (URL):** [{meta['url_fuente']}]({meta['url_fuente']})")
    with col_meta2:
        st.markdown(f"**Área de aplicación:** {caso['area_destino']}")
        st.markdown(f"**Acceso / Licencia:** {meta['licencia_acceso']}")
        st.markdown(f"**Propósito:** {meta['proposito_comunicativo']}")

st.warning(f"**Situación y objetivo de lectura:** {caso['situacion_problema']}")

# --- DISPOSICIÓN EN DOS COLUMNAS: TEXTO FIJO A LA IZQUIERDA, CONSIGNAS A LA DERECHA ---
col_texto, col_eval = st.columns([1.05, 1.25], gap="large")

with col_texto:
    st.subheader("2. Texto fuente (Manual técnico)")
    with st.container(border=True):
        for p in caso["parrafos"]:
            st.markdown(f"**[Párrafo {p['numero']}]** {p['texto']}")

with col_eval:
    st.subheader("3. Actividades de evaluación")

    # BLOQUE 1
    st.markdown("#### Bloque 1: Selección y justificación de la fuente")
    resp_b1 = st.radio(
        caso["bloque_1"]["consigna"],
        caso["bloque_1"]["opciones"],
        index=None,
        key="b1",
    )

    st.divider()

    # BLOQUE 2
    st.markdown("#### Bloque 2: Estructura y localización rápida")
    st.write(caso["bloque_2"]["consigna"])
    opciones_parrafos = ["Seleccionar...", "Párrafo 1", "Párrafo 2", "Párrafo 3", "Párrafo 4"]
    resp_b2 = []
    for idx, item in enumerate(caso["bloque_2"]["items"]):
        sel = st.selectbox(
            f"{idx + 1}. {item['enunciado']}",
            opciones_parrafos,
            key=f"b2_{idx}",
        )
        resp_b2.append(sel)

    st.divider()

    # BLOQUE 3
    st.markdown("#### Bloque 3: Estructuras léxico-gramaticales en contexto")
    st.write(caso["bloque_3"]["consigna"])
    resp_b3 = []
    for idx, preg in enumerate(caso["bloque_3"]["preguntas"]):
        st.markdown(f"**{idx + 1}.** *{preg['fragmento']}*")
        r3 = st.radio(
            "Selecciona la interpretación correcta:",
            preg["opciones"],
            index=None,
            key=f"b3_{idx}",
        )
        resp_b3.append(r3)

    st.divider()

    # BLOQUE 4
    st.markdown("#### Bloque 4: Reelaboración de la información al español")
    resp_b4 = st.text_area(
        caso["bloque_4"]["consigna"],
        height=120,
        max_chars=550,
        placeholder="Escribe aquí tu síntesis en español basada estrictamente en el texto...",
    )
    palabras_b4 = len(resp_b4.split()) if resp_b4.strip() else 0
    st.caption(f"Extensión actual: {palabras_b4} palabras (sugerido: hasta 65 palabras).")

    st.divider()

    # BLOQUE 5
    st.markdown("#### Bloque 5: Auditoría crítica de salida automática y valoración contextual")
    b5 = caso["bloque_5"]
    st.info(f"**Traducción automática del Párrafo 4:**\n\n_{b5['traduccion_automatica']}_")
    resp_b5_trad = st.radio(
        b5["pregunta_traduccion"]["consigna"],
        b5["pregunta_traduccion"]["opciones"],
        index=None,
        key="b5_trad",
    )

    st.error(f"**Resumen automático generado por IA:**\n\n_{b5['resumen_ia_defectuoso']}_")
    resp_b5_ia = st.radio(
        b5["pregunta_resumen_ia"]["consigna"],
        b5["pregunta_resumen_ia"]["opciones"],
        index=None,
        key="b5_ia",
    )

    resp_b5_ctx = st.radio(
        b5["pregunta_valoracion_contexto"]["consigna"],
        b5["pregunta_valoracion_contexto"]["opciones"],
        index=None,
        key="b5_ctx",
    )

# --- CORRECCIÓN AUTOMÁTICA Y EXPORTACIÓN ---
st.divider()
if st.button("Finalizar y generar comprobante de evaluación", type="primary"):
    if not nombre.strip() or not dni.strip():
        st.error("Por favor, completa tu Apellido, Nombres y DNI en el panel lateral antes de finalizar.")
    else:
        aciertos = 0
        total_objetivos = 11  # 1 (B1) + 4 (B2) + 3 (B3) + 3 (B5)

        # Evaluar B1
        ok_b1 = resp_b1 == caso["bloque_1"]["correcta"]
        if ok_b1:
            aciertos += 1

        # Evaluar B2
        oks_b2 = []
        for idx, item in enumerate(caso["bloque_2"]["items"]):
            ok = resp_b2[idx] == item["correcta"]
            oks_b2.append(ok)
            if ok:
                aciertos += 1

        # Evaluar B3
        oks_b3 = []
        for idx, preg in enumerate(caso["bloque_3"]["preguntas"]):
            ok = resp_b3[idx] == preg["correcta"]
            oks_b3.append(ok)
            if ok:
                aciertos += 1

        # Evaluar B5
        ok_b5_trad = resp_b5_trad == b5["pregunta_traduccion"]["correcta"]
        ok_b5_ia = resp_b5_ia == b5["pregunta_resumen_ia"]["correcta"]
        ok_b5_ctx = resp_b5_ctx == b5["pregunta_valoracion_contexto"]["correcta"]
        aciertos += sum([ok_b5_trad, ok_b5_ia, ok_b5_ctx])

        porcentaje_auto = round((aciertos / total_objetivos) * 100, 1)

        st.success(
            f"Evaluación registrada para **{nombre}** (DNI: {dni}). "
            f"Puntaje automático en ítems objetivos: **{aciertos}/{total_objetivos} ({porcentaje_auto} %)**."
        )

        with st.expander("Ver retroalimentación detallada y trazabilidad textual", expanded=True):
            st.markdown(f"- **Bloque 1:** {'✅ Correcto' if ok_b1 else '❌ Revisar'} — *{caso['bloque_1']['trazabilidad']}*")
            st.markdown(f"- **Bloque 2 (Localización):** {sum(oks_b2)}/4 aciertos.")
            for idx, preg in enumerate(caso["bloque_3"]["preguntas"]):
                st.markdown(
                    f"- **Bloque 3.{idx + 1}:** {'✅ Correcto' if oks_b3[idx] else '❌ Revisar'} — *{preg['trazabilidad']}*"
                )
            st.markdown(
                f"- **Bloque 5 (Auditoría y contexto):** {sum([ok_b5_trad, ok_b5_ia, ok_b5_ctx])}/3 aciertos."
            )
            st.markdown("**Pauta de referencia para la síntesis en español (Bloque 4):**")
            for crit in caso["bloque_4"]["criterios_clave"]:
                st.markdown(f"  - {crit}")

        # Generar paquete de registro descargable
        registro = {
            "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "estudiante": {
                "nombre": nombre,
                "dni": dni,
                "carrera_origen": carrera_origen,
                "carrera_destino": carrera_destino,
                "motivo": motivo,
            },
            "caso_evaluado": caso["id_caso"],
            "fuente_bibliografica": meta,
            "resultado_objetivo": {
                "aciertos": aciertos,
                "total": total_objetivos,
                "porcentaje": porcentaje_auto,
            },
            "respuesta_bloque_4_espanol": resp_b4,
            "criterios_correccion_bloque_4": caso["bloque_4"]["criterios_clave"],
        }

        st.download_button(
            label="Descargar acta / comprobante (.json)",
            data=json.dumps(registro, ensure_ascii=False, indent=2),
            file_name=f"equivalencia_{dni}_{caso['id_caso']}.json",
            mime="application/json",
        )