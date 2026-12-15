# Indicadores de cartera de FinPlus

Borrador para revisar con el equipo de negocio, ETL y dashboard. El [notebook de EDA](../notebooks/03_eda_kpis.ipynb) calcula estos indicadores a partir de los CSV originales. Se volverán a comprobar con el dataset analítico del ETL antes de incorporarlos al dashboard.

## Preguntas de negocio

- ¿Cuántos clientes observamos y cómo se distribuyen por tipo de producto registrado?
- ¿Qué proporción tiene una etiqueta de incumplimiento y cómo varía entre segmentos de producto?
- ¿Qué parte de la cartera cuenta con historial de comportamiento y qué segmentos tienen menor cobertura?
- ¿Qué proporción figura como digital entre los clientes con clasificación conocida?

## Definiciones propuestas

La unidad de análisis es el cliente (`CLIENT_ID`). Cada indicador se calcula sobre la cartera seleccionada por los filtros de cliente. Los porcentajes se muestran junto con sus recuentos y, si el denominador es cero, se muestran como «Sin datos».

| Indicador | Fuente y campos | Cálculo | Tratamiento e interpretación |
| --- | --- | --- | --- |
| Clientes observados | `CLIENTS.CLIENT_ID` | Recuento de identificadores únicos válidos. | Detectar y registrar identificadores nulos o duplicados antes de agregar. Mide el tamaño de la cartera observada en el fichero. |
| Tasa de incumplimiento observado | `CLIENTS.CLIENT_ID`, `CLIENTS.NON_COMPLIANT_CONTRACT` | Clientes con etiqueta `1` / clientes con etiqueta válida (`0` o `1`) × 100. | Mostrar el número de clientes sin etiqueta válida. Es una proporción descriptiva de la etiqueta registrada. |
| Cobertura de comportamiento | `CLIENTS.CLIENT_ID`, `BEHAVIOURAL.CLIENT_ID` | Clientes de la cartera con al menos un registro de comportamiento / clientes observados × 100. | Contar cada cliente una vez, aunque tenga varios contratos o fechas. Un cliente sin registros cuenta en el denominador. La definición base usa todo el historial disponible. |
| Proporción de clientes digitales | `CLIENTS.CLIENT_ID`, `CLIENTS.DIGITAL_CLIENT` | Clientes con código `1` / clientes con código válido (`0` o `1`) × 100. | El diccionario define `1` como digital y `0` como otros clientes. Informar cuántos clientes quedan fuera del denominador por clasificación desconocida. |

## Datos que necesita el análisis

- Una tabla de cartera con una fila por `CLIENT_ID` y los campos `NAME_PRODUCT_TYPE`, `NON_COMPLIANT_CONTRACT` y `DIGITAL_CLIENT`. Mostrar los tipos de producto ausentes como «Sin informar» al segmentar.
- Una marca de disponibilidad de historial por cliente, calculada a partir de `BEHAVIOURAL`. La unión debe conservar el número de clientes de la tabla de cartera.
- Si se analiza la actividad por fecha, conservar una tabla con su granularidad temporal y el campo `DATE`. Un filtro de fechas de comportamiento solo se aplica a los indicadores definidos para ese periodo.

## Primera exploración

1. Reconciliar tamaño de cartera, etiquetas y cobertura con el [informe de calidad](reports/data_quality_report.md). Si hay diferencias, registrar el filtro o la transformación que las explica.
2. Comparar por tipo de producto el tamaño de cada segmento, la proporción de incumplimiento observado y la cobertura de comportamiento. Mostrar la base de cada porcentaje para identificar comparaciones con pocos clientes.
3. Revisar la distribución de `DIGITAL_CLIENT` y documentar los valores desconocidos por producto.

El informe inicial registra 162.977 clientes, 13.236 con etiqueta de incumplimiento y 46.046 con historial de comportamiento. Estas cifras son referencias para la comprobación inicial. El análisis deberá recalcularlas y documentar el alcance de cualquier diferencia.
