# VaR de una cartera por simulación de Monte Carlo

[Abre la aplicación](https://pf-quantitative-finance-9yt4o62frkltamyk7j7zez.streamlit.app) · [Consulta el código en Python](app.py#L163-L277)

**Si invertimos 100 hoy, ¿qué pérdida superaríamos en el 5 % de los escenarios más desfavorables al cabo de 21 sesiones?** Para responder, simulamos muchos futuros posibles para la misma cartera y examinamos el valor que alcanza en el último día de cada camino.

La aplicación usa dos sorteos distintos. Al pulsar **Simular carteras**, cambia los pesos y compara las carteras con los mismos precios históricos. Al pulsar **Calcular VaR**, conserva los pesos iniciales elegidos y simula cómo podrían evolucionar los precios. Esta guía explica el segundo cálculo.

## 1. Qué mide el VaR

Llamemos $V_0$ al valor inicial de la cartera y $V_T$ a su valor al final de $T$ sesiones. El retorno simple de ese período es

$$
R_p = \frac{V_T}{V_0}-1.
$$

El valor en riesgo (*Value at Risk* o VaR) al 95 % se obtiene a partir del percentil 5 de los retornos finales. Cambiamos el signo para expresar el resultado como pérdida.

$$
\operatorname{VaR}_{95\%}(T) = -Q_{0.05}(R_p).
$$

Por ejemplo, si el percentil 5 de los valores finales es 92 y partimos de 100, el retorno en ese umbral es $92/100-1=-0.08$. El **VaR es 8 %**. Según el modelo, aproximadamente el 5 % de los caminos termina con una pérdida superior al 8 %. Algunos pueden perder mucho más.

Para interpretar el horizonte, imagina un camino que cae a 85 el día 10 y termina en 97 el día 21. Ese camino aporta un retorno de **−3 %** al cálculo del VaR a 21 sesiones. La caída intermedia se ve en el gráfico, pero el cálculo usa el valor final.

## 2. Cómo simulamos los precios

### 2.1. Movimiento browniano geométrico

Modelamos el precio de cada activo mediante un movimiento browniano geométrico (GBM, por sus siglas en inglés). Para un activo, la ecuación es

$$
\frac{dS_t}{S_t}=\mu\,dt+\sigma\,dW_t.
$$

- $S_t$ es el precio en el instante $t$.
- $\mu$ es la tasa de crecimiento instantánea esperada del precio, también llamada *drift*.
- $\sigma$ es la volatilidad del activo.
- $W_t$ es un movimiento browniano. En un intervalo de duración $\Delta t$, su incremento se distribuye como $\sqrt{\Delta t}\,\varepsilon$, con $\varepsilon$ normal estándar.

Al aplicar el lema de Itô al logaritmo del precio aparece la corrección $-\sigma^2/2$. La solución para un intervalo es

$$
S_{t+\Delta t}=S_t\exp\left[
\left(\mu-\frac{\sigma^2}{2}\right)\Delta t
+\sigma\sqrt{\Delta t}\,\varepsilon_t
\right].
$$

La aplicación estima los parámetros con datos **diarios** y avanza una sesión por vez. Por eso $\Delta t=1$. Al tomar el logaritmo del cociente de precios, obtenemos la ecuación que programaremos para cada activo $i$.

$$
r_{i,t}=\ln\left(\frac{S_{i,t}}{S_{i,t-1}}\right)
=\underbrace{\mu_i-\frac{\sigma_i^2}{2}}_{\text{media diaria del log-retorno}}
+\underbrace{\sigma_i\varepsilon_{i,t}}_{\text{variación aleatoria}}.
$$

Un shock de $-1$ sitúa el log-retorno una desviación estándar por debajo de su media. El mismo shock produce una variación mayor en un activo más volátil.

### 2.2. Cómo se relacionan los activos

Si generáramos un shock independiente para cada activo y lo usáramos directamente, perderíamos la relación histórica entre sus movimientos. Para incorporarla, estimamos la matriz de correlaciones $C$ y calculamos su **factor de Cholesky** $L$.

$$
C=LL^\top,\qquad Z\sim\mathcal{N}(0,I),\qquad \varepsilon=LZ.
$$

El vector $Z$ contiene shocks independientes de varianza uno. Al multiplicarlo por $L$, obtenemos shocks cuya matriz de covarianza es la que buscábamos.

$$
\operatorname{Cov}(\varepsilon)=L\operatorname{Cov}(Z)L^\top=LIL^\top=C.
$$

Cholesky introduce la correlación entre activos de una misma sesión. La multiplicación posterior por cada $\sigma_i$ da a los shocks la escala de volatilidad de cada activo. En la sesión siguiente generamos un nuevo vector independiente del anterior.

### 2.3. Del precio de cada activo al valor de la cartera

Los log-retornos se suman en el tiempo. Para cada activo acumulamos los retornos diarios y aplicamos la exponencial para recuperar el factor de crecimiento.

$$
A_{i,t}=\sum_{s=1}^{t}r_{i,s},
\qquad
e^{A_{i,t}}=\frac{S_{i,t}}{S_{i,0}}.
$$

Si invertimos una fracción inicial $w_i$ en cada activo y mantenemos las cantidades compradas, el valor de la cartera en cada camino es

$$
V_t=100\sum_{i=1}^{n}w_i e^{A_{i,t}}.
$$

**El orden importa.** Primero acumulamos los log-retornos de cada activo en el tiempo. Después convertimos esos acumulados en factores de crecimiento y los ponderamos entre activos. Los pesos iniciales suman uno, de modo que todos los caminos parten de 100. A medida que cambian los precios, los pesos efectivos pueden cambiar porque la cartera no se rebalancea.

## 3. Un día de un camino, calculado a mano

Supongamos que tenemos dos activos con correlación 0,60. Los datos del ejemplo son ilustrativos.

| Activo | Peso inicial | Media diaria del log-retorno | Volatilidad diaria |
|---|---:|---:|---:|
| A | 60 % | 0,04 % | 1 % |
| B | 40 % | 0,02 % | 2 % |

Para esta correlación, las matrices son

$$
C=\begin{bmatrix}1&0.6\\0.6&1\end{bmatrix},
\qquad
L=\begin{bmatrix}1&0\\0.6&0.8\end{bmatrix}.
$$

Si el sorteo entrega $Z_1=-1$ y $Z_2=-0.5$, el primer shock correlacionado es $-1$ y el segundo es $0.6(-1)+0.8(-0.5)=-1$. Sustituimos ambos en la ecuación diaria usando las medias de los log-retornos de la tabla.

$$
r_A=0.0004+0.01(-1)=-0.0096,
\qquad
r_B=0.0002+0.02(-1)=-0.0198.
$$

El valor de la cartera al cierre del primer día es

$$
V_1=100\left(0.60e^{-0.0096}+0.40e^{-0.0198}\right)\approx 98.64.
$$

Este punto representa una pérdida de aproximadamente **1,36 % en un camino**. Para obtener el VaR necesitamos repetir el cálculo hasta el horizonte elegido y comparar los resultados finales de todos los caminos.

## 4. Del modelo a Python

Los siguientes fragmentos proceden de [app.py](app.py). Para seguirlos en la aplicación, pulsa **Simular carteras**, elige una cartera en **VaR por simulación** y pulsa **Calcular VaR**. Con los valores iniciales trabajaremos con tres activos, 1.000 caminos y 21 sesiones.

### Paso 1. Elegir qué cartera vamos a simular

```python
opciones = {"Cartera ingresada": carteras[0]}
if not ratios.empty:
    opciones["Cartera óptima"] = carteras[indice_optima]

with st.form("var"):
    cartera = st.radio("Cartera", opciones.keys(), horizontal=True)
    izquierda, derecha = st.columns(2)
    caminos = izquierda.number_input("Caminos aleatorios", 1, 1_000_000, 1_000)
    dias = derecha.number_input(
        "Shocks diarios por camino", 1, 252, 21,
        help="Un shock por sesión. 21 sesiones equivalen aproximadamente a un mes.",
    )
    calcular_var = st.form_submit_button("Calcular VaR")
```

La posición `0` de `carteras` contiene los pesos que ingresó el usuario. La opción óptima aparece cuando se pudo identificar la cartera con mayor retorno anualizado por unidad de volatilidad entre las evaluadas. El formulario separa la cantidad de futuros posibles (`caminos`) de la duración de cada futuro (`dias`).

### Paso 2. Estimar los parámetros diarios

```python
log_retornos = np.log(precios).diff().dropna()
media = log_retornos.mean().to_numpy()
cov = log_retornos.cov().to_numpy()
sigma = np.sqrt(np.diag(cov))
corr = log_retornos.corr().to_numpy()

# La media de los log-retornos estima mu - sigma² / 2.
mu = media + 0.5 * sigma**2
```

| Instrucción | Qué calcula |
|---|---|
| `np.log(precios).diff()` | Resta los logaritmos de dos cierres consecutivos. Equivale a tomar el logaritmo del cociente de precios. |
| `dropna()` | Elimina la primera fila, que carece de un cierre anterior. |
| `mean()` | Calcula la media diaria de cada columna, una por activo. |
| `cov()` | Estima la matriz de varianzas y covarianzas de los log-retornos. |
| `np.sqrt(np.diag(cov))` | Extrae las varianzas de la diagonal y toma su raíz cuadrada para obtener las volatilidades. |
| `corr()` | Estima las correlaciones entre pares de activos. |
| `to_numpy()` | Convierte los valores de Pandas en arreglos de NumPy y conserva el orden de los activos. |

**¿Por qué sumamos media varianza si después la restamos?** La media histórica estima $E[r_i]=\mu_i-\sigma_i^2/2$. Para recuperar el parámetro del GBM despejamos $\mu_i=E[r_i]+\sigma_i^2/2$. Al simular volvemos a la media del log-retorno. Escribir ambos pasos permite reconocer la ecuación teórica y evita descontar la corrección dos veces.

### Paso 3. Calcular Cholesky una vez

```python
if not np.isfinite(corr).all():
    st.warning("Algún activo tiene volatilidad cero. Revisa los activos o amplía el período.")
    st.stop()
try:
    chol = np.linalg.cholesky(corr)
except np.linalg.LinAlgError:
    st.warning("No se pudo aplicar Cholesky. Amplía el período o elimina activos perfectamente correlacionados.")
    st.stop()
```

`chol` es la matriz triangular inferior $L$. La calculamos antes del ciclo porque usamos la misma matriz de correlaciones durante todo el horizonte. La primera comprobación detecta correlaciones indefinidas. La segunda detiene la simulación si la matriz no es definida positiva, algo que puede ocurrir con pocos datos o activos linealmente dependientes.

### Paso 4. Preparar las matrices

```python
rng = np.random.default_rng(42)
pesos = opciones[cartera]
acumulado = np.zeros((caminos, len(tickers)))

# Un archivo temporal permite guardar todos los caminos sin llenar la memoria.
archivo = TemporaryFile()
trayectorias = np.memmap(archivo, dtype="float32", mode="w+", shape=(dias + 1, caminos))
trayectorias[0] = 100
```

La semilla `42` permite repetir los sorteos. `pesos` recupera las ponderaciones de la cartera elegida. Las dos matrices cumplen funciones distintas.

| Matriz | Filas × columnas | Qué guarda | Valor inicial |
|---|---|---|---|
| `acumulado` | 1.000 × 3 | Un log-retorno acumulado por camino y activo | 0 |
| `trayectorias` | 22 × 1.000 | Un valor de cartera por sesión y camino | 100 en la fila 0 |

Hay 22 filas porque se incluye el momento inicial y los 21 cierres. `np.memmap` permite guardar la tabla de trayectorias en un archivo temporal y acceder a ella como a una matriz.

### Paso 5. Simular una sesión para todos los caminos

```python
for dia in range(1, dias + 1):
    # Shocks normales independientes y luego correlacionados.
    Z = rng.normal(size=(caminos, len(tickers)))
    Z_corr = Z @ chol.T

    # Movimiento browniano geométrico con pasos de un día.
    log_retornos_sim = (mu - 0.5 * sigma**2) + sigma * Z_corr
    acumulado += log_retornos_sim

    # Valor de la cartera sin rebalanceo.
    trayectorias[dia] = 100 * (np.exp(acumulado) @ pesos)
```

Este ciclo es el núcleo del modelo. Se ejecuta 21 veces. Cada vuelta actualiza los 1.000 caminos simultáneamente.

1. **Sortear los shocks.** `rng.normal` genera una matriz `Z` de 1.000 filas y 3 columnas. Cada fila contiene un shock independiente para cada activo de un escenario.
2. **Introducir correlación.** En la ecuación usamos vectores columna y escribimos $LZ$. Python guarda cada escenario en una fila, por lo que multiplica por la derecha usando $ZL^\top$. En `Z @ chol.T`, `@` indica multiplicación matricial y `.T` transpone el factor.
3. **Calcular el log-retorno diario.** `mu - 0.5 * sigma**2` aporta la media y `sigma * Z_corr` aporta la variación aleatoria. El operador `*` multiplica cada columna por la volatilidad de su activo.
4. **Avanzar un día.** `acumulado += log_retornos_sim` suma los retornos de hoy a los acumulados hasta ayer. Esa suma enlaza los días de cada camino.
5. **Valorar la cartera.** `np.exp(acumulado)` obtiene los factores de crecimiento. `@ pesos` multiplica cada factor por su peso inicial y suma los productos de cada fila. Al multiplicar por 100 obtenemos los 1.000 valores de cartera que se guardan en la fila del día.

### Paso 6. Dibujar la «sopa de fideos»

```python
for inicio in range(0, caminos, 500):
    valores = trayectorias[:, inicio:inicio + 500].T
    puntos = np.empty((len(valores), dias + 1, 2), dtype=int)
    puntos[:, :, 0] = x
    puntos[:, :, 1] = (maximo - valores) / (maximo - minimo) * (alto - 1)
    capa = Image.new("L", (ancho, alto))
    dibujo = ImageDraw.Draw(capa)
    for camino in puntos:
        dibujo.line(camino.ravel().tolist(), fill=1)
    densidad += np.asarray(capa)
```

Cada columna de `trayectorias` contiene un camino completo. El programa toma grupos de hasta 500 columnas y los transpone para dibujar un camino por fila. Convierte sesiones y valores a coordenadas de la imagen y traza las líneas con `dibujo.line`.

**Se dibujan todos los caminos.** El grupo de 500 solo organiza el dibujo. El azul se intensifica donde coinciden más capas. Es una guía visual de la concentración de trayectorias. Para calcular el VaR utilizamos los retornos finales directamente.

### Paso 7. Calcular el VaR al 95 %

```python
retornos_activos = np.exp(acumulado) - 1
retornos_cartera = retornos_activos @ pesos
percentil_5 = np.percentile(retornos_cartera, 5)
st.metric(f"VaR al 95% · {dias} sesiones", f"{-percentil_5:.2%}")
```

- `np.exp(acumulado) - 1` convierte los log-retornos acumulados en retornos simples por activo.
- `retornos_activos @ pesos` obtiene un retorno final por camino. Es equivalente a calcular $V_T/100-1$ para cada trayectoria.
- `np.percentile(retornos_cartera, 5)` estima el umbral de la cola inferior. Con 1.000 caminos, alrededor de 50 resultados quedan por debajo. NumPy puede interpolar entre dos observaciones.
- `-percentil_5` cambia el signo para expresar el VaR como pérdida. El formato `.2%` muestra el resultado en porcentaje con dos decimales.

## 5. Qué comprobar en clase

Mantén la cartera y los precios históricos fijos. Cambia un parámetro por vez.

| Prueba | Pregunta para discutir |
|---|---|
| Simula 1 sesión y luego 21, con 1.000 caminos. | ¿Cómo cambia la dispersión de los valores finales al ampliar el horizonte? |
| Mantén 21 sesiones y compara 1.000 con 10.000 caminos. | ¿Cuántos resultados quedan en el 5 % inferior en cada caso? ¿Por qué puede cambiar el VaR? |
| Compara la cartera ingresada y la óptima con los mismos parámetros. | ¿La cartera con mayor retorno histórico por unidad de volatilidad tiene también el menor VaR? |

El modelo supone log-retornos normales, shocks independientes entre sesiones y parámetros constantes. Estima esos parámetros a partir de los precios de cierre históricos. Si cambia la volatilidad, aumenta la correlación en una crisis o se producen saltos de precios, el riesgo real puede superar el estimado. Aumentar el número de caminos reduce el error de simulación, pero no corrige esos supuestos.

<!-- FIRMA: _IIw5DfeRfWINkStFsNJtXQvBdxcpLioNhe5RaB--CdKio3lUyBOa9WspbGS25F_4lo37z6fLj-BiYcRYEkI40lYwoO3kaG7OlYO-KWyow== -->
