# Indicadores de cartera de FinPlus

## Objetivo

Los KPIs resumen el tamaño, el resultado observado, la cobertura de información y el comportamiento de la cartera. Todas las definiciones utilizan denominadores explícitos para evitar que un porcentaje pueda interpretarse sin conocer su base.

La unidad principal es el cliente. El dataset analítico debe contener una fila por **CLIENT_ID** válido y único.

## KPIs principales

| Indicador | Cálculo | Resultado global | Interpretación |
| --- | --- | ---: | --- |
| Clientes observados | Recuento de CLIENT_ID únicos | 162.977 | Tamaño de la cartera analizada |
| Incumplimientos observados | Clientes con NON_COMPLIANT_CONTRACT igual a 1 | 13.236 | Casos positivos registrados |
| Tasa de incumplimiento | Incumplimientos / etiquetas válidas | 8,12 % | Proporción descriptiva, no probabilidad futura |
| Clientes con comportamiento | Clientes con HAS_BEHAVIOUR igual a 1 | 46.046 | Clientes con algún registro temporal |
| Cobertura de comportamiento | Clientes con comportamiento / clientes observados | 28,25 % | Disponibilidad de historial, no nivel de actividad |
| Clientes digitales | DIGITAL_CLIENT igual a 1 | 9.145 | Clasificación digital registrada |
| Proporción digital | Clientes digitales / clasificación válida | 5,61 % | Peso de clientes digitales sobre la cartera conocida |
| Clientes sin comportamiento | HAS_BEHAVIOUR igual a 0 | 116.931 | Casos sin registros de tarjeta disponibles |

## Definiciones detalladas

### Clientes observados

~~~text
COUNT(DISTINCT CLIENT_ID)
~~~

Se exige que **CLIENT_ID** no sea nulo y que no existan duplicados. Después del ETL, el recuento debe coincidir con las filas del dataset analítico.

### Tasa de incumplimiento observado

~~~text
clientes con NON_COMPLIANT_CONTRACT = 1
------------------------------------------------ x 100
clientes con NON_COMPLIANT_CONTRACT en {0, 1}
~~~

La etiqueta describe un resultado registrado en los datos. No debe interpretarse como una probabilidad estimada ni como una tasa futura.

### Cobertura de comportamiento

~~~text
clientes con al menos un registro en BEHAVIOURAL
------------------------------------------------ x 100
clientes observados en CLIENTS
~~~

Cada cliente cuenta una sola vez, independientemente del número de contratos o fechas. Un cliente sin registros permanece en el denominador.

La ausencia de historial no demuestra inactividad. Puede responder a falta de cobertura, a un producto sin tarjeta o a otra causa no incluida en los archivos.

### Proporción de clientes digitales

~~~text
clientes con DIGITAL_CLIENT = 1
------------------------------------------- x 100
clientes con DIGITAL_CLIENT en {0, 1}
~~~

Los valores no válidos o desconocidos deben informarse fuera del denominador. En la ejecución validada, la variable está disponible para el cálculo global.

## Segmentación por producto

Los KPIs principales se calculan tanto para la cartera completa como para cada valor de **NAME_PRODUCT_TYPE**.

Al comparar productos se muestran conjuntamente:

- Número de clientes.
- Tasa de incumplimiento.
- Cobertura de comportamiento.
- Proporción digital.
- Base utilizada para cada porcentaje.

Los valores ausentes se presentan como **Sin informar**. Una diferencia entre productos es descriptiva y no demuestra que el producto sea la causa del resultado.

## KPIs de perfil

El dashboard resume variables continuas mediante medianas, porque los importes presentan valores extremos.

| KPI | Campo | Tratamiento |
| --- | --- | --- |
| Edad mediana | AGE_IN_YEARS | Excluir nulos del cálculo e informar la base |
| Ingreso mediano | TOTAL_INCOME | Mostrar euros y conservar valores válidos |
| Importe de producto mediano | AMOUNT_PRODUCT | Calcular por segmento seleccionado |
| Número de productos anteriores | NUMBER_OF_PRODUCTS | Excluir valores nulos, negativos o no enteros |
| Solicitudes anteriores | NUM_PREVIOUS_LOAN_APP y estados | Exigir recuentos enteros, no negativos y coherentes |

Los tramos de edad utilizados en el dashboard separan menores de 35 años, de 35 a 49 y desde 50 años. Los tramos son herramientas de exploración y no umbrales de decisión.

## KPIs de actividad

Estos indicadores se calculan únicamente para clientes con historial de comportamiento.

| Indicador | Campo o cálculo | Interpretación |
| --- | --- | --- |
| Saldo medio por cliente | BEH_AVG_BALANCE | Nivel medio registrado durante el historial |
| Utilización media | BEH_AVG_UTILIZATION | Saldo dividido por límite cuando el límite es positivo |
| Utilización máxima | BEH_MAX_UTILIZATION | Mayor utilización observada por cliente |
| Pagos acumulados | BEH_TOTAL_PAYMENT | Suma de pagos disponibles |
| Disposiciones acumuladas | BEH_TOTAL_DRAWINGS | Suma de disposiciones disponibles |
| Ratio pagos/disposiciones | BEH_PAYMENT_TO_DRAWINGS | Relación entre pagos y disposiciones cuando el denominador es positivo |
| Meses por encima del límite | BEH_PCT_MONTHS_OVER_LIMIT | Proporción de observaciones con saldo superior al límite |
| Registros disponibles | BEH_NUM_RECORDS | Volumen de observaciones del cliente |

Los acumulados cubren historiales de distinta duración. Por ello, no se comparan como si todos los clientes hubieran estado observados durante el mismo periodo.

## Evolución mensual

La vista temporal utiliza **behavioural_clean**. Para cada mes:

1. Se agregan los contratos del mismo cliente.
2. Se calculan saldo, pagos y disposiciones mensuales por cliente.
3. Se promedian los resultados entre los clientes observados ese mes.

Este método asigna el mismo peso a cada cliente, independientemente de cuántos contratos tenga. Los saldos son fotografías mensuales y no deben sumarse entre meses.

El histórico abarca desde diciembre de 2013 hasta diciembre de 2021. Abril de 2017 no contiene observaciones. Las medias de grupos con menos de diez clientes se ocultan en el dashboard para evitar interpretar bases demasiado pequeñas.

## Indicadores del modelo

La evaluación de Machine Learning utiliza métricas adecuadas para una clase positiva minoritaria.

| Métrica | Uso |
| --- | --- |
| Average precision | Medir la calidad de la ordenación de positivos en un conjunto desbalanceado |
| Precision | Proporción de alertas que realmente son positivas |
| Recall | Proporción de positivos identificados |
| F1 | Equilibrio entre precision y recall en un umbral concreto |
| Matriz de confusión | Mostrar aciertos, falsas alertas y positivos omitidos |

La métrica principal de selección es average precision. Accuracy no se usa como criterio principal porque un modelo que predijera siempre la clase mayoritaria obtendría un valor alto sin identificar incumplimientos.

## Reglas de presentación

- Mostrar porcentajes junto a su recuento o denominador.
- Mostrar **Sin datos** cuando el denominador sea cero.
- Mantener clientes sin producto en **Sin informar**.
- No imputar valores solo para mejorar una visualización.
- Advertir cuando un grupo tenga una base pequeña.
- No presentar diferencias descriptivas como relaciones causales.
- Mantener las métricas de ML separadas de los filtros descriptivos del dashboard.

## Reconciliación

Los valores globales deben coincidir entre:

- El informe de calidad.
- El dataset analítico.
- El notebook **03_eda_kpis.ipynb**.
- El generador del dashboard.

La generación validada del dashboard informa **Comparación con EDA por producto: coincide**. Cualquier diferencia futura debe investigarse antes de publicar una nueva exportación.
