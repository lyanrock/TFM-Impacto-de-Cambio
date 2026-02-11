import streamlit as st
import json
from recommend_tests import recommend_tests

st.set_page_config(
    page_title="TFM Análisis de Impacto y Test de Recomendación",
    layout="centered"
)

st.title("Análisis de Impacto de Cambios")
st.write(
    "Esta herramienta utiliza un modelo de Machine Learning para "
    "predecir los módulos impactados por un cambio y recomendar "
    "los tests más relevantes."
)

st.subheader("Archivos modificados en el commit")

files_input = st.text_area(
    "Ingrese un archivo por línea:",
    height=100
)

if st.button("Analizar impacto"):
    files = [f.strip() for f in files_input.split("\n") if f.strip()]

    if not files:
        st.warning("Debe ingresar al menos un archivo.")
    else:
        with st.spinner("Analizando impacto..."):
            modules, tests = recommend_tests(files)

        st.success("Análisis completado")

        st.subheader("Módulos impactados")
        if modules:
            for m, s in sorted(modules.items(), key=lambda x: -x[1]):
                st.write(f"**{m}** — score: `{s:.3f}`")
        else:
            st.info("No se detectaron módulos por encima del umbral.")

        st.subheader("Tests recomendados")
        if tests:
            for t, s in tests:
                st.write(f" `{t}` — prioridad: `{s:.3f}`")
        else:
            st.info("No se recomendaron tests para este cambio.")

                # -------- EXPORTAR RESULTADOS --------
        export_data = {
            "files": files,
            "modules": modules,
            "tests": [
                {"name": t, "priority": s} for t, s in tests
            ]
        }

        st.download_button(
            label=" Descargar resultados (JSON)",
            data=json.dumps(export_data, indent=2),
            file_name="impact_analysis_results.json",
            mime="application/json"
        )

