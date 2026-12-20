# Arquitectura y pipeline ETL de FinPlus

## Objetivo

La arquitectura convierte los archivos originales de FinPlus en datasets analíticos reproducibles. El proceso separa ingesta, validación, transformación, persistencia, análisis y visualización para que cada etapa pueda comprobarse de forma independiente.

Todo el entorno se ejecuta mediante Docker con Python 3.11, Java 17 y PySpark 3.5.4. El repositorio se monta en **/workspace**, por lo que los scripts, notebooks y resultados quedan disponibles tanto dentro del contenedor como en el directorio local.

## Flujo general

~~~text
data/raw/
  CLIENTS.csv
  BEHAVIOURAL.csv
  Data_Dictionary.xlsx
        |
        v
Validación de archivos y esquemas explícitos
        |
        v
Controles de calidad de entrada
        |
        v
Limpieza y normalización
        |
        v
Agregación de comportamiento por cliente
        |
        v
Unión con la cartera principal
        |
        v
Controles de calidad de salida
        |
        v
data/processed/*.parquet
        |
        +--> Notebooks de EDA y Machine Learning
        +--> Dashboard ejecutivo HTML
~~~

## Componentes

| Componente | Responsabilidad |
| --- | --- |
| src/ingestion.py | Localizar y leer los archivos originales |
| src/schemas.py | Definir los tipos de CLIENTS y BEHAVIOURAL |
| src/quality.py | Calcular nulos, duplicados, claves, rangos y cobertura |
| src/transform.py | Limpiar campos y crear variables de comportamiento |
| src/pipeline.py | Coordinar validación, transformación, unión y escritura |
| src/spark_session.py | Crear una sesión Spark reutilizable |
| scripts/run_data_quality.py | Ejecutar el análisis de calidad inicial |
| scripts/run_pipeline.py | Ejecutar el ETL completo |
| notebooks/ | Analizar calidad, KPIs y Machine Learning |
| dashboard/generar.py | Construir el dashboard a partir de agregados |

## Ingesta y validación

Antes de leer los datos, **validate_input_files** comprueba que los tres archivos requeridos existen y no están vacíos. Los CSV se leen con cabecera, delimitador de coma y codificación UTF-8.

El pipeline utiliza esquemas explícitos en lugar de depender de **inferSchema**. Esta decisión aporta tres ventajas:

1. Los tipos son estables entre ejecuciones.
2. Spark no necesita recorrer los archivos para inferirlos.
3. Un cambio inesperado de cabecera o un valor incompatible provoca un error visible.

La lectura tipada usa modo **FAILFAST** y comprueba la correspondencia entre la cabecera y el esquema.

## Controles de entrada

Antes de transformar se verifican las siguientes condiciones:

- **CLIENT_ID** no puede ser nulo ni estar duplicado en CLIENTS.
- **NON_COMPLIANT_CONTRACT** solo puede contener 0 o 1.
- La moneda debe ser **euros** en ambos archivos.
- Las fechas de BEHAVIOURAL deben ser válidas.
- Ningún cliente de BEHAVIOURAL puede quedar huérfano respecto a CLIENTS.
- No debe haber duplicados completos.
- La combinación de contrato y fecha se revisa como granularidad temporal.

Si falla un control obligatorio, el pipeline lanza un error y no escribe resultados parciales.

## Transformaciones principales

### CLIENTS

- Se eliminan espacios sobrantes en identificadores.
- **OWN_INSURANCE_CAR** y **HOME_OWNER** se convierten de Y/N a 1/0.
- **EMPLOYER_ORGANIZATION_TYPE** se conserva como texto para no perder ceros iniciales.
- **CURRENCY** se elimina después de comprobar que es constante.
- Los valores nulos se conservan en el ETL; la imputación se realiza dentro del proceso de ML para evitar fuga de información.

### BEHAVIOURAL

- **CREDICT_CARD_BALANCE** se renombra a **CREDIT_CARD_BALANCE**, que es el nombre documentado en el diccionario.
- Se crea **CARD_UTILIZATION** como saldo dividido por límite cuando el límite es positivo.
- Se crea **OVER_LIMIT** para identificar observaciones cuyo saldo supera el límite.
- Se elimina **CURRENCY** después de validarla.

### Agregación por cliente

BEHAVIOURAL contiene varias observaciones por contrato y fecha. Antes de unirlo con CLIENTS se agrega a una fila por cliente. Las variables resultantes llevan el prefijo **BEH_** e incluyen:

- Número de contratos y registros.
- Primera y última fecha disponible.
- Meses de historial.
- Saldo medio y máximo.
- Límite medio.
- Utilización media y máxima.
- Porcentaje de observaciones por encima del límite.
- Disposiciones y pagos acumulados.
- Ratio entre pagos y disposiciones.
- Número medio de disposiciones y plazos.

## Integración

La tabla agregada se une con CLIENTS mediante una unión izquierda. Así se conservan los 162.977 clientes, incluidos los 116.931 sin historial de tarjeta. La variable **HAS_BEHAVIOUR** indica si existe información de comportamiento.

Este diseño evita reducir la muestra al 28,25 % con historial y permite analizar por separado disponibilidad e intensidad de actividad.

## Salidas

El comando de ejecución es:

~~~bash
docker compose run --rm finplus python scripts/run_pipeline.py
~~~

El pipeline genera:

| Dataset | Granularidad | Filas | Uso |
| --- | --- | ---: | --- |
| clients_clean | Una fila por cliente | 162.977 | Cartera limpia |
| behavioural_clean | Una fila por contrato y fecha | 1.724.854 | Análisis temporal |
| behaviour_by_client | Una fila por cliente con historial | 46.046 | Variables agregadas |
| analytical_dataset | Una fila por cliente | 162.977 | EDA, ML y dashboard |

Los resultados se escriben en formato Parquet con modo de sobrescritura. Este formato conserva los tipos, reduce el espacio y permite una lectura eficiente por columnas.

## Controles de salida

Al terminar se comprueba que:

- El dataset analítico tenga exactamente el mismo número de clientes que CLIENTS.
- La unión no haya duplicado identificadores.
- El resultado tenga una fila por cliente.
- El dashboard reproduzca los totales de referencia del EDA.

## Incidencias documentadas

1. El CSV usa **CREDICT_CARD_BALANCE**, mientras que el diccionario usa **CREDIT_CARD_BALANCE**.
2. El diccionario describe una fecha con formato distinto al encontrado en el archivo.
3. El diccionario cita CLIENT.CSV, pero el fichero entregado se llama CLIENTS.csv.
4. Algunas categorías aparecen en inglés en el CSV y en español en el diccionario.
5. En 3.023 filas, las disposiciones totales no coinciden exactamente con ATM, POS y OTHER.
6. Hay 338.109 observaciones con límite de tarjeta igual a cero; en ellas no se calcula utilización.
7. La utilización máxima observada supera cuatro veces el límite.

Estas incidencias se conservan como información de calidad. No se corrigen de manera automática cuando no existe una regla de negocio suficiente.

## Reproducibilidad y pruebas

La construcción y validación completa puede comprobarse con:

~~~bash
docker compose build
docker compose run --rm finplus python scripts/check_environment.py
docker compose run --rm finplus python -m pytest tests dashboard/test_dashboard.py -q
docker compose run --rm finplus python scripts/run_pipeline.py
~~~

La ejecución validada finaliza con 28 pruebas superadas y un dataset analítico de 162.977 filas y 62 columnas.
