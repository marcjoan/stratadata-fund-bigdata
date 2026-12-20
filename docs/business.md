# Planteamiento de negocio de FinPlus

## Contexto

FinPlus dispone de una cartera de clientes y de un histórico de comportamiento asociado a contratos de tarjeta. El proyecto organiza esta información para ofrecer una visión comprensible de la cartera, detectar diferencias entre segmentos y evaluar de forma exploratoria si ciertas variables contractuales ayudan a ordenar el riesgo de incumplimiento observado.

La solución no sustituye una política de riesgo ni automatiza decisiones sobre personas. Su finalidad es analítica: mejorar la comprensión de los datos, facilitar su control y proporcionar una base reproducible para análisis posteriores.

## Problema de negocio

Los datos se entregan en dos fuentes con granularidades distintas:

- **CLIENTS** contiene una fila por cliente con información contractual, económica, demográfica y la etiqueta de incumplimiento.
- **BEHAVIOURAL** contiene observaciones temporales de contratos de tarjeta y puede incluir varias filas por cliente.

Trabajar directamente con ambos archivos plantea varios problemas:

1. No pueden unirse sin agregar antes el histórico de comportamiento.
2. Solo una parte de los clientes tiene información de tarjeta.
3. Existen nulos elevados en algunas variables.
4. La clase de incumplimiento es minoritaria.
5. No se conoce con suficiente precisión cuándo estaban disponibles todas las variables respecto al resultado.

El proyecto responde a estos problemas mediante controles de calidad, un ETL con una fila final por cliente, indicadores descriptivos, un modelo experimental y un dashboard.

## Objetivos

### Objetivo general

Construir una solución reproducible que permita analizar la cartera de FinPlus y comunicar sus principales indicadores sin publicar los datos originales.

### Objetivos específicos

- Validar estructura, tipos, claves, nulos, fechas y coherencia de los archivos.
- Conservar la cartera completa durante la integración.
- Resumir el histórico de comportamiento a nivel de cliente.
- Medir tamaño, incumplimiento, digitalización y cobertura de comportamiento.
- Comparar segmentos de producto y perfiles de cliente.
- Analizar la evolución mensual de saldos, pagos y disposiciones.
- Evaluar modelos de clasificación frente a una referencia sencilla.
- Presentar los resultados en un dashboard HTML sin identificadores personales.
- Documentar limitaciones para evitar interpretaciones no justificadas.

## Preguntas de negocio

El análisis busca responder principalmente a estas preguntas:

1. ¿Cuántos clientes contiene la cartera y cómo se distribuyen por producto?
2. ¿Cuál es la tasa de incumplimiento observada?
3. ¿Existen diferencias descriptivas entre productos o perfiles?
4. ¿Qué proporción de clientes cuenta con historial de comportamiento?
5. ¿Qué parte de la cartera figura como cliente digital?
6. ¿Cómo evolucionan saldo, pagos y disposiciones en el histórico disponible?
7. ¿Puede un conjunto reducido de variables contractuales mejorar la ordenación de casos respecto a la prevalencia base?
8. ¿Qué limitaciones impiden convertir estos resultados directamente en decisiones operativas?

## Unidad de análisis

La unidad principal es el cliente, identificado por **CLIENT_ID**. El ETL garantiza una fila por cliente en el dataset analítico.

El histórico de comportamiento se conserva en dos niveles:

- Nivel contrato y fecha en **behavioural_clean**, para evolución temporal.
- Nivel cliente en **behaviour_by_client**, para integración con la cartera.

Esta separación evita confundir el número de registros mensuales con el número de clientes.

## Principales indicadores

| Indicador | Definición | Utilidad |
| --- | --- | --- |
| Clientes observados | Número de CLIENT_ID únicos válidos | Tamaño de la cartera analizada |
| Tasa de incumplimiento | Casos con etiqueta 1 entre etiquetas válidas | Describir el resultado observado |
| Cobertura de comportamiento | Clientes con historial entre clientes totales | Medir disponibilidad de datos temporales |
| Proporción digital | Clientes con DIGITAL_CLIENT igual a 1 entre valores conocidos | Describir el canal o clasificación digital |
| Distribución por producto | Clientes agrupados por NAME_PRODUCT_TYPE | Comparar composición de cartera |
| Perfil económico | Medianas de ingresos, importe y edad | Resumir perfiles reduciendo el efecto de extremos |
| Actividad de tarjeta | Saldos, utilización, pagos y disposiciones | Comprender comportamiento financiero registrado |

## Resultados principales

La ejecución validada registra:

- 162.977 clientes únicos.
- 13.236 clientes con incumplimiento observado, equivalentes al 8,12 %.
- 46.046 clientes con historial de comportamiento, un 28,25 % de la cartera.
- 116.931 clientes sin historial de tarjeta.
- 1.724.854 observaciones en BEHAVIOURAL.
- 46.317 contratos distintos.

Estos valores describen los archivos proporcionados. No deben extrapolarse automáticamente a la cartera actual de una entidad ni interpretarse como una estimación causal.

## Usuarios del resultado

La solución puede servir como apoyo a:

- **Equipo de datos**, para revisar calidad, transformaciones y reproducibilidad.
- **Analistas de negocio**, para explorar composición y cobertura.
- **Equipo de riesgo**, para formular nuevas hipótesis y definir costes de error.
- **Responsables de cartera**, para comparar segmentos de forma agregada.

El dashboard está diseñado para análisis agregado. No muestra identificadores ni permite adoptar decisiones individuales.

## Criterios de éxito

El proyecto se considera técnicamente correcto cuando:

- Los archivos se leen con esquemas conocidos.
- La cartera final conserva 162.977 clientes sin duplicar claves.
- Los indicadores coinciden entre EDA, ETL y dashboard.
- Los datos originales no se incluyen en Git.
- El entorno puede reproducirse con Docker.
- Las pruebas automáticas terminan correctamente.
- El modelo se evalúa sobre un conjunto de prueba separado.
- Las conclusiones distinguen descripción, predicción y causalidad.

## Interpretación del modelo

El modelo de Machine Learning es un experimento de discriminación, no un sistema de decisión. El gradient boosting mejora la average precision frente a la prevalencia base, pero mantiene una precisión baja. Esto significa que muchas alertas serían falsos positivos.

Antes de cualquier uso real harían falta fechas de decisión y resultado, validación temporal, costes de error, calibración, revisión de equidad, seguimiento de estabilidad y supervisión humana.

## Valor aportado

El principal valor del proyecto no es únicamente una métrica predictiva. La aportación consiste en dejar un proceso completo y auditable:

- Datos validados.
- Transformaciones explícitas.
- Indicadores con denominadores definidos.
- Modelo comparado con una referencia.
- Dashboard reproducible.
- Limitaciones documentadas.

Esta base permite continuar el análisis sin volver a resolver los mismos problemas de granularidad, calidad e integración.
