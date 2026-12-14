from pathlib import Path
import joblib
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Predicción de Consumo Eléctrico",
    page_icon="⚡",
    layout="centered",
)

RUTA_MODELO = Path(__file__).resolve().parent / "models" / "modelo_energia.joblib"


@st.cache_resource
def cargar_artefacto():
    return joblib.load(RUTA_MODELO)


artefacto = cargar_artefacto()
modelo = artefacto["modelo"]
rangos = artefacto["rangos_entrenamiento"]
metricas = artefacto["metricas_prueba"]
cod_ac = artefacto["codificacion_has_ac"]

st.title("⚡ Predicción de Consumo Eléctrico Residencial")
st.caption("Modelo de Regresión Lineal Múltiple — Demo de inferencia en Docker")

with st.form("formulario_prediccion"):
    col1, col2 = st.columns(2)
    with col1:
        tamano = st.slider(
            "Personas en el hogar",
            min_value=int(rangos["Household_Size"]["min"]),
            max_value=int(rangos["Household_Size"]["max"]),
            value=3,
            step=1,
        )
        tiene_ac = st.selectbox("¿Tiene aire acondicionado?", options=["Sí", "No"])
    with col2:
        temperatura = st.number_input(
            "Temperatura media diaria (°C)",
            min_value=float(rangos["Avg_Temperature_C"]["min"]),
            max_value=float(rangos["Avg_Temperature_C"]["max"]),
            value=17.5,
            step=0.1,
            format="%.1f",
        )

    enviar = st.form_submit_button("Predecir consumo diario", use_container_width=True)

if enviar:
    entrada = pd.DataFrame([{
        "Household_Size": int(tamano),
        "Avg_Temperature_C": float(temperatura),
        "Has_AC": cod_ac["Yes"] if tiene_ac == "Sí" else cod_ac["No"],
    }])[artefacto["columnas_entrada"]]

    prediccion = float(modelo.predict(entrada)[0])
    rmse = float(metricas["rmse_kwh"])
    limite_inf = max(0.0, prediccion - rmse)
    limite_sup = prediccion + rmse

    res1, res2 = st.columns(2)
    with res1:
        st.metric("Consumo diario estimado", f"{prediccion:.2f} kWh")
    with res2:
        st.metric(
            "Rango esperado (± RMSE)",
            f"{limite_inf:.2f} – {limite_sup:.2f} kWh",
        )

    tope = float(rangos["tope_objetivo_kwh"])
    if prediccion >= tope:
        st.warning(
            f"La estimación alcanza o supera el tope de {tope:.0f} kWh presente en el "
            "dataset de entrenamiento. Como la regresión lineal no impone techos, el valor "
            "extrapola la tendencia lineal."
        )

with st.expander("Ficha técnica y métricas del modelo"):
    st.write(f"**Configuración ganadora:** {artefacto['configuracion_ganadora']}")
    m1, m2, m3 = st.columns(3)
    m1.metric("R² (Prueba)", f"{metricas['r2']:.4f}")
    m2.metric("RMSE (Prueba)", f"{metricas['rmse_kwh']:.2f} kWh")
    m3.metric("MAE (Prueba)", f"{metricas['mae_kwh']:.2f} kWh")
    st.caption(
        "Entorno serializado: "
        + " | ".join(f"{k} {v}" for k, v in artefacto["versiones"].items())
    )