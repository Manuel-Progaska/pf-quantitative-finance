import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import altair as alt
from datetime import date, timedelta

# 1. Título y distribución de la aplicación
st.set_page_config(page_title="Portafolio de inversión", layout="wide")
st.title("Evolución de los activos y del portafolio")

# 2. Ingresar los activos en la barra lateral
st.sidebar.header("Configuración de la cartera")
entrada_tickers = st.sidebar.text_input(
    "Tickers de Yahoo Finance (separados por comas)",
    value="IVV, ILF, SOXX",
)

# Separar los símbolos, quitar espacios y evitar duplicados.
tickers = []
for ticker in entrada_tickers.split(","):
    ticker = ticker.strip().upper()
    if ticker != "" and ticker not in tickers:
        tickers.append(ticker)

# 3. Ingresar los pesos iniciales en el mismo orden que los tickers
entrada_pesos = st.sidebar.text_input(
    "Pesos iniciales en % (separados por comas)",
    value="50, 30, 20",
    help="Un peso inicial por ticker, en el mismo orden. Usa punto para los decimales.",
)

pesos = []
try:
    for peso in entrada_pesos.split(","):
        pesos.append(float(peso.strip()))
except ValueError:
    pesos = []
    st.sidebar.warning("Ingresa pesos numéricos separados por comas, por ejemplo: 50, 30, 20.")

st.sidebar.write("Peso total (%):", round(sum(pesos), 2))

# 4. Seleccionar las fechas y la cantidad de simulaciones
fecha_inicio = st.sidebar.date_input("Fecha de inicio", value=date(2024, 1, 1))
fecha_fin = st.sidebar.date_input("Fecha de fin", value=date.today())
cantidad_simulaciones = st.sidebar.number_input(
    "Cantidad de simulaciones", min_value=1, value=10000, step=1,
)
descargar = st.sidebar.button("Descargar datos")

# 5. Validar las entradas antes de descargar.
# st.stop() termina esta ejecución para no seguir con datos incompletos.
if not descargar:
    st.info("Configura la cartera y selecciona «Descargar datos» para visualizar los precios.")
    st.stop()

if len(tickers) == 0:
    st.warning("Ingresa al menos un ticker.")
    st.stop()
if len(pesos) != len(tickers):
    st.warning("Ingresa un peso por cada ticker, en el mismo orden.")
    st.stop()
if min(pesos) < 0 or max(pesos) > 100:
    st.warning("Cada peso debe estar entre 0 y 100%.")
    st.stop()
if fecha_inicio > fecha_fin:
    st.warning("La fecha de inicio debe ser anterior o igual a la fecha de fin.")
    st.stop()
if round(sum(pesos), 2) != 100.0:
    st.warning("Los pesos deben sumar 100%.")
    st.stop()

# Yahoo Finance excluye la fecha final: sumamos un día para incluirla.
datos = yf.download(
    tickers,
    start=fecha_inicio,
    end=fecha_fin + timedelta(days=1),
    auto_adjust=False,
)
if datos.empty:
    st.warning("No se encontraron datos para las fechas seleccionadas.")
    st.stop()

# Usamos las mismas fechas para todos los activos.
precios = datos["Close"][tickers].dropna()
if precios.empty:
    st.warning("No hay fechas con precios disponibles para todos los activos.")
    st.stop()

# 6. Calcular la evolución de la cartera modelo.
# Los pesos están en %: equivalen a invertir 100 al inicio.
# Las cantidades se mantienen y los pesos cambian con los precios.
precios_relativos = precios / precios.iloc[0]
valores_activos = precios_relativos * pesos
valor_portafolio = valores_activos.sum(axis=1)
retorno_portafolio = (valor_portafolio / valor_portafolio.iloc[0] - 1) * 100

st.subheader("Precios de cierre")
st.line_chart(precios)
st.caption("Los precios están expresados en la moneda de cada activo.")

st.subheader("Retorno acumulado del portafolio (%)")
st.line_chart(retorno_portafolio)
st.caption("Pesos iniciales según la barra lateral, sin compras ni ventas posteriores. Retorno por precios, sin dividendos.")
st.caption("Ambos gráficos usan las fechas con datos para todos los activos.")

retornos_diarios = valor_portafolio.pct_change().dropna()
if len(retornos_diarios) < 2:
    st.warning("Se necesitan al menos 3 fechas con precios para calcular la volatilidad.")
    st.stop()

retorno_anual = retornos_diarios.mean() * 252
volatilidad_anual = retornos_diarios.std() * 252 ** 0.5
st.subheader("Retorno y volatilidad del portafolio original")
st.write("Retorno promedio anualizado (%):", round(retorno_anual * 100, 2))
st.write("Volatilidad anualizada (%):", round(volatilidad_anual * 100, 2))

# 7. Simular carteras con pesos iniciales que suman 100%.
# Guardamos los resultados y los pesos en el mismo orden.
resultados = []
pesos_carteras = []
with st.spinner("Simulando carteras…"):
    for i in range(cantidad_simulaciones):
        pesos_simulados = np.random.random(len(tickers))
        pesos_simulados = pesos_simulados / pesos_simulados.sum() * 100
        pesos_carteras.append(pesos_simulados)

        valores_simulados = precios_relativos * pesos_simulados
        valor_simulado = valores_simulados.sum(axis=1)
        retornos_simulados = valor_simulado.pct_change().dropna()
        retorno_simulado = retornos_simulados.mean() * 252
        volatilidad_simulada = retornos_simulados.std() * 252 ** 0.5
        resultados.append([volatilidad_simulada * 100, retorno_simulado * 100, "Simulado"])

# Agregar la cartera modelo a la comparación.
resultados.append([volatilidad_anual * 100, retorno_anual * 100, "Original"])
pesos_carteras.append(pesos)
df_resultados = pd.DataFrame(resultados, columns=[
    "Volatilidad anual (%)", "Retorno promedio anual (%)", "Portafolio",
])
df_resultados["Retorno / volatilidad"] = (
    df_resultados["Retorno promedio anual (%)"]
    / df_resultados["Volatilidad anual (%)"].replace(0, np.nan)
)

# 8. Identificar la mejor cartera y preparar la tabla de pesos iniciales.
# Si hay empate, idxmax() selecciona la primera.
hay_optimo = df_resultados["Retorno / volatilidad"].notna().any()
df_resultados["Óptima"] = False
tabla_pesos = pd.DataFrame(index=tickers)
tabla_pesos.index.name = "Activo"
tabla_pesos["Cartera modelo (%)"] = pesos
tabla_pesos["Cartera óptima (%)"] = np.nan
if hay_optimo:
    indice_optimo = df_resultados["Retorno / volatilidad"].idxmax()
    df_resultados.loc[indice_optimo, "Óptima"] = True
    mejor_ratio = df_resultados.loc[indice_optimo, "Retorno / volatilidad"]
    pesos_optimos = pesos_carteras[indice_optimo]
    tabla_pesos["Cartera óptima (%)"] = pesos_optimos

# 9. Comparar retorno y volatilidad; el color representa su ratio.
st.subheader("Comparación de portafolios")
grafico = alt.Chart(df_resultados).mark_point(size=100, filled=True).encode(
    x="Volatilidad anual (%)",
    y="Retorno promedio anual (%)",
    color=alt.condition(
        alt.datum["Volatilidad anual (%)"] > 0,
        alt.Color("Retorno / volatilidad:Q", scale=alt.Scale(scheme="viridis")),
        alt.value("gray"),
    ),
    shape=alt.Shape("Portafolio", scale=alt.Scale(
        domain=["Simulado", "Original"], range=["circle", "diamond"],
    )),
    tooltip=["Portafolio", "Volatilidad anual (%)", "Retorno promedio anual (%)", "Retorno / volatilidad"],
)
original = grafico.transform_filter(alt.datum.Portafolio == "Original").mark_point(
    size=400, filled=True, stroke="red", strokeWidth=3, opacity=1,
)
grafico_final = grafico + original
if hay_optimo:
    mejor = grafico.transform_filter(alt.datum["Óptima"]).mark_point(
        size=400, filled=True, stroke="orange", strokeWidth=3, opacity=1,
    ).encode(shape=alt.value("diamond"))
    grafico_final = grafico_final + mejor

st.altair_chart(grafico_final, width="stretch")
st.caption("Círculos: carteras simuladas. Rombo rojo: cartera modelo. Rombo naranja: cartera óptima.")
st.caption("Color: retorno / volatilidad. Amarillo indica un ratio mayor; morado, uno menor. Gris: volatilidad cero, ratio no definido.")
st.caption("Los pesos se asignan al inicio y cambian con los precios, sin compras ni ventas. El retorno promedio y la volatilidad se anualizan con 252 sesiones; el retorno promedio no es el retorno acumulado.")

# 10. Mostrar la tabla debajo del gráfico.
st.subheader("Pesos iniciales de las carteras")
st.dataframe(tabla_pesos.round(2), width="stretch")
if not hay_optimo:
    st.info("No se identifica una cartera óptima porque los ratios no están definidos.")
    st.stop()
st.caption(f"La cartera óptima tiene el mayor ratio entre las carteras comparadas ({mejor_ratio:.3f}). En caso de empate, se muestra la primera.")

# 11. Comparar el retorno acumulado usando los pesos iniciales exactos.
valores_optimos = precios_relativos * pesos_optimos
valor_optimo = valores_optimos.sum(axis=1)
retorno_optimo = (valor_optimo / valor_optimo.iloc[0] - 1) * 100
comparacion_retornos = pd.DataFrame({
    "Cartera modelo": retorno_portafolio,
    "Cartera óptima": retorno_optimo,
})
st.subheader("Retorno acumulado de ambas carteras (%)")
st.line_chart(comparacion_retornos)
