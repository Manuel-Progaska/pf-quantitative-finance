from datetime import date, timedelta

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.title("Simulación de carteras")

# 1. Elegir los activos y el período.
st.sidebar.header("Configuración de la cartera")
entrada = st.sidebar.text_input("Tickers separados por comas", "IVV, ILF, SOXX")
tickers = [ticker.strip().upper() for ticker in entrada.split(",")]
entrada_pesos = st.sidebar.text_input(
    "Pesos iniciales en % separados por comas",
    "50, 30, 20",
    help="Ingresa un peso por ticker, en el mismo orden. Usa punto para los decimales.",
)
fecha_inicio = st.sidebar.date_input("Fecha de inicio", date(2024, 1, 1))
fecha_fin = st.sidebar.date_input("Fecha de fin", date.today())

cantidad_simulaciones = st.sidebar.number_input(
    "Número de simulaciones", min_value=1, value=1000, step=1,
)

configuracion = (entrada, entrada_pesos, fecha_inicio, fecha_fin, cantidad_simulaciones)
simular = st.sidebar.button("Simular carteras")
if simular:
    st.session_state.pop("configuracion", None)
elif st.session_state.get("configuracion") != configuracion:
    st.stop()

if "" in tickers or len(tickers) != len(set(tickers)):
    st.warning("Ingresa tickers distintos separados por comas.")
    st.stop()

try:
    pesos_usuario = [float(peso) for peso in entrada_pesos.split(",")]
except ValueError:
    st.warning("Ingresa pesos numéricos separados por comas, por ejemplo 50, 30, 20.")
    st.stop()

if len(pesos_usuario) != len(tickers):
    st.warning("Ingresa un peso por cada ticker.")
    st.stop()

if not all(0 <= peso <= 100 for peso in pesos_usuario):
    st.warning("Cada peso debe estar entre 0 y 100%.")
    st.stop()

total = sum(pesos_usuario)
if not np.isclose(total, 100, rtol=0, atol=1e-8):
    st.warning("Los pesos deben sumar 100%.")
    st.stop()

if fecha_inicio > fecha_fin:
    st.warning("La fecha de inicio debe ser anterior o igual a la fecha de fin.")
    st.stop()

if simular:
    # 2. Descargar precios de cierre. Yahoo Finance excluye la fecha final.
    datos = yf.download(
        tickers,
        start=fecha_inicio,
        end=fecha_fin + timedelta(days=1),
        auto_adjust=False,
        multi_level_index=True,
        progress=False,
    )

    if datos.empty:
        st.warning("No se encontraron precios para el período seleccionado.")
        st.stop()

    precios = datos["Close"].reindex(columns=tickers).dropna()
    if len(precios) < 3:
        st.warning("Se necesitan al menos tres fechas con precios para todos los activos.")
        st.stop()

    # Cada activo comienza en 1 para poder medir cuánto vale la inversión inicial.
    precios_relativos = precios / precios.iloc[0]

    # 3. Crear la cartera del usuario y las carteras aleatorias.
    carteras = [np.array(pesos_usuario) / total]
    for _ in range(cantidad_simulaciones):
        pesos = np.random.random(len(tickers))
        carteras.append(pesos / pesos.sum())

    # 4. Medir todas las carteras del mismo modo.
    resultados = []
    for pesos in carteras:
        # Los pesos se asignan al inicio. Después, el valor cambia con los precios.
        valor = (precios_relativos * pesos).sum(axis=1)
        retornos = valor.pct_change().dropna()

        retorno_anual = retornos.mean() * 252 * 100
        volatilidad_anual = retornos.std() * np.sqrt(252) * 100
        resultados.append([retorno_anual, volatilidad_anual])

    comparacion = pd.DataFrame(resultados, columns=[
        "Retorno promedio anualizado (%)",
        "Volatilidad anualizada (%)",
    ])
    st.session_state.configuracion = configuracion
    st.session_state.resultados = precios, carteras, comparacion

precios, carteras, comparacion = st.session_state.resultados
st.subheader("Precios de cierre")
st.line_chart(precios)

comparacion["Cartera"] = "Aleatoria"
comparacion.loc[0, "Cartera"] = "Tu cartera"

# Elegir el mayor ratio entre las carteras con volatilidad positiva.
con_volatilidad = comparacion[comparacion["Volatilidad anualizada (%)"] > 0]
ratios = (
    con_volatilidad["Retorno promedio anualizado (%)"]
    / con_volatilidad["Volatilidad anualizada (%)"]
)
comparacion["Óptima"] = False
if not ratios.empty:
    indice_optima = ratios.idxmax()
    comparacion.loc[indice_optima, "Óptima"] = True

st.subheader("Retorno y volatilidad de las carteras")
grafico = alt.Chart(comparacion).encode(
    x="Volatilidad anualizada (%)",
    y="Retorno promedio anualizado (%)",
    tooltip=["Cartera", "Volatilidad anualizada (%)", "Retorno promedio anualizado (%)"],
)

# Dibujar primero las simulaciones y encima la cartera del usuario.
simuladas = grafico.transform_filter(alt.datum.Cartera == "Aleatoria").mark_circle(
    color="#60a5fa", size=45, opacity=0.35,
)
rombo = grafico.mark_point(shape="diamond", filled=True, size=240, opacity=1)
tu_cartera = rombo.transform_filter(alt.datum.Cartera == "Tu cartera").encode(
    color=alt.value("#f97316"),
)
optima = rombo.transform_filter(alt.datum["Óptima"]).encode(
    color=alt.value("#22c55e"),
)
st.altair_chart(simuladas + tu_cartera + optima)
if comparacion.loc[0, "Óptima"]:
    st.caption("Tu cartera es la óptima y se muestra en verde.")
else:
    st.caption("Naranja: tu cartera. Verde: cartera con mayor retorno por unidad de volatilidad.")
if ratios.empty:
    st.caption("Todas las carteras tienen volatilidad cero. El ratio queda indefinido.")
st.caption("Cálculos a partir de precios de cierre, usando 252 sesiones por año.")

if not ratios.empty:
    st.subheader("Composición de la cartera óptima")
    composicion = pd.DataFrame({
        "Activo": tickers,
        "Peso inicial (%)": carteras[indice_optima] * 100,
    })
    st.dataframe(composicion.round(2), hide_index=True)


# 5. Calcular el VaR sin volver a sortear las carteras de arriba.
def simular_var():
    st.subheader("VaR por simulación")
    opciones = {"Cartera ingresada": carteras[0]}
    if not ratios.empty:
        opciones["Cartera óptima"] = carteras[indice_optima]

    with st.form("var"):
        cartera = st.radio("Cartera", opciones.keys(), horizontal=True)
        izquierda, derecha = st.columns(2)
        caminos = izquierda.number_input("Caminos aleatorios", 1, 1_000_000, 1_000_000)
        dias = derecha.number_input(
            "Shocks diarios por camino", 1, 252, 21,
            help="Un shock por sesión. 21 sesiones equivalen aproximadamente a un mes.",
        )
        if not st.form_submit_button("Calcular VaR"):
            return

    if (precios <= 0).any().any():
        st.warning("El VaR requiere precios de cierre positivos.")
        return

    # La media de los log-retornos ya incluye el ajuste de deriva del GBM.
    log_retornos = np.log(precios).diff().dropna()
    media = log_retornos.mean().to_numpy()
    cov = log_retornos.cov().to_numpy()
    rng = np.random.default_rng(42)

    # Guardar solo los caminos que se dibujan, con valor inicial 100.
    pesos = opciones[cartera]
    muestra = min(caminos, 100)
    trayectorias = np.full((dias + 1, muestra), 100.0)
    acumulado = np.zeros((caminos, len(tickers)))
    for dia in range(1, dias + 1):
        acumulado += rng.multivariate_normal(media, cov, size=caminos)
        trayectorias[dia] = 100 * (np.exp(acumulado[:muestra]) @ pesos)

    datos_grafico = pd.DataFrame(trayectorias).rename_axis("Sesión").reset_index()
    datos_grafico = datos_grafico.melt("Sesión", var_name="Camino", value_name="Valor")
    grafico = alt.Chart(datos_grafico).mark_line(opacity=0.6, strokeWidth=1.3).encode(
        x=alt.X("Sesión:Q", axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("Valor:Q", title="Valor de la cartera (base 100)", scale=alt.Scale(zero=False)),
        color=alt.Color("Camino:N", legend=None),
    ).properties(height=350)
    st.markdown(f"**Caminos simulados · {cartera}**")
    st.altair_chart(grafico)
    st.caption(f"Se muestran {muestra} de {caminos:,} caminos. El VaR se calcula con todos.".replace(",", "."))

    retornos_cartera = np.expm1(acumulado) @ pesos
    percentil_5 = np.percentile(retornos_cartera, 5)
    st.metric(f"VaR al 95% · {dias} sesiones", f"{-percentil_5:.2%}")
    st.caption(
        f"{cartera} · El 5% de los retornos simulados queda por debajo de "
        f"{percentil_5:.2%}. El VaR se expresa como pérdida."
    )


simular_var()
