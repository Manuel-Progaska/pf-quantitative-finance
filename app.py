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



