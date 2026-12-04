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

if not st.sidebar.button("Simular carteras"):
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

st.subheader("Precios de cierre")
st.line_chart(precios)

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

