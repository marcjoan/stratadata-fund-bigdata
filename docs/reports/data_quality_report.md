# Informe inicial de calidad de datos - FinPlus

## 1. Objetivo

El objetivo de esta revisión es comprobar la estructura y la calidad básica de
los archivos originales antes de realizar el ETL. El análisis se ha hecho con
PySpark sin modificar los datos de entrada.

## 2. Archivos revisados

| Archivo | Filas | Columnas |
| --- | ---: | ---: |
| `CLIENTS.csv` | 162.977 | 45 |
| `BEHAVIOURAL.csv` | 1.724.854 | 14 |
| `Data_Dictionary.xlsx` | 52 | - |

Los tres archivos se encuentran disponibles en `data/raw/` y pueden leerse
correctamente desde el contenedor Docker.

## 3. Estructura e identificadores

En `CLIENTS.csv`, la columna `CLIENT_ID` no contiene nulos y sus 162.977
valores son diferentes. Por tanto, en este archivo se cumple el supuesto de una
fila por cliente.

En `BEHAVIOURAL.csv` hay 46.317 contratos diferentes y 45.979 identificadores
de contrato aparecen en más de una fila. Esto no se considera un duplicado
automáticamente, ya que el archivo contiene registros temporales y un contrato
puede aparecer en distintas fechas.

No se han encontrado filas completamente duplicadas en ninguno de los dos CSV.

## 4. Valores nulos

`BEHAVIOURAL.csv` no presenta valores nulos en sus 14 columnas. En
`CLIENTS.csv` destacan las siguientes variables:

| Variable | Nulos | Porcentaje |
| --- | ---: | ---: |
| `CAR_AGE` | 107.550 | 65,99 % |
| `REACTIVE_SCORING` | 91.901 | 56,39 % |
| `EDUCATION` | 39.640 | 24,32 % |
| `BEHAVIORAL_SCORING` | 32.246 | 19,79 % |
| `EMPLOYER_ORGANIZATION_TYPE` | 29.464 | 18,08 % |
| `JOB_SENIORITY` | 29.174 | 17,90 % |
| `NUMBER_OF_PRODUCTS` | 21.903 | 13,44 % |

Varias columnas relacionadas con solicitudes de préstamos tienen 8.770 valores
nulos, equivalentes al 5,38 % de los clientes. Estos nulos no deben sustituirse
sin estudiar primero su significado en el diccionario.

## 5. Cobertura de los datos de comportamiento

De los 162.977 clientes del archivo principal, 46.046 tienen registros en
`BEHAVIOURAL.csv`. Esto representa aproximadamente el 28,25 % del total.

Hay 116.931 clientes sin información de comportamiento. No se han encontrado
clientes en `BEHAVIOURAL.csv` que no existan en `CLIENTS.csv`.

Esta diferencia de cobertura debe tenerse en cuenta en el ETL y en Machine
Learning, porque eliminar los clientes sin comportamiento reduciría mucho la
muestra y podría introducir sesgo.

## 6. Decisiones para el ETL

- Mantener `CLIENTS.csv` con granularidad de una fila por cliente.
- Agregar `BEHAVIOURAL.csv` antes de unirlo con clientes, porque contiene varias
  observaciones por contrato y fecha.
- No interpretar los contratos repetidos como duplicados sin considerar la
  columna `DATE`.
- Estudiar los nulos de mayor porcentaje antes de imputar o eliminar variables.
- Mantener los clientes sin comportamiento e indicar su falta de cobertura con
  una variable o tratamiento documentado.
- Revisar el posible error de nombre `CREDICT_CARD_BALANCE` antes de renombrarlo,
  ya que debe comprobarse primero con el diccionario.

## 7. Comprobaciones pendientes

Antes de cerrar definitivamente la calidad de datos todavía se debe:

- Comparar todas las columnas y tipos inferidos con `Data_Dictionary.xlsx`.
- Revisar el intervalo de fechas de `BEHAVIOURAL.csv`.
- Comprobar duplicados por la combinación `CONTRACT_ID` y `DATE`.
- Revisar valores negativos o fuera de rango en edades, importes y límites.
- Comprobar los valores posibles de `NON_COMPLIANT_CONTRACT` y su distribución.

Estas comprobaciones se añadirán antes de definir las transformaciones finales
del pipeline.

## 7.1 Comprobaciones adicionales

Los registros de `BEHAVIOURAL.csv` abarcan desde el 8 de diciembre
de 2013 hasta el 31 de diciembre de 2021. No se encontraron fechas
nulas ni combinaciones repetidas de `CONTRACT_ID` y `DATE`.

La variable objetivo `NON_COMPLIANT_CONTRACT` está desbalanceada:
149.741 clientes pertenecen a la clase 0, un 91,88 %, mientras que
13.236 pertenecen a la clase 1, un 8,12 %. Este desbalance deberá
tenerse en cuenta al seleccionar las métricas y validar los modelos
de Machine Learning.

Los rangos revisados no muestran valores negativos. La edad está
comprendida entre 20,52 y 69,08 años, los ingresos entre 307,80 y
1.404.000, el importe del producto entre 540 y 48.486,20 y la cuota
entre 19,39 y 2.898,15.

Las columnas de `CLIENTS.csv` coinciden con las documentadas. En
`BEHAVIOURAL.csv` se ha detectado una diferencia de nomenclatura:
el CSV contiene `CREDICT_CARD_BALANCE`, mientras que el diccionario
documenta `CREDIT_CARD_BALANCE`. Se mantendrá el nombre original
hasta que el equipo decida cómo tratar esta incidencia en el ETL.

