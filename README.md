# FinPlus Analytics Challenge

Proyecto de Fundamentos de Big Data para analizar la cartera de clientes de
FinPlus mediante PySpark, análisis exploratorio, Machine Learning y un
dashboard ejecutivo.

## Requisitos

- Docker Desktop con Docker Compose.
- Git.
- Los archivos facilitados por la asignatura. No se incluyen en el repositorio.

No es necesario instalar Java, Python ni PySpark en el ordenador: se ejecutan
dentro del contenedor.

## Puesta en marcha

1. Clonar el repositorio y entrar en la carpeta:

   ```bash
   git clone https://github.com/marcjoan/stratadata-fund-bigdata.git
   cd stratadata-fund-bigdata
   ```

2. Construir la imagen:

   ```bash
   docker compose build
   ```

3. Comprobar Python, Java y PySpark:

   ```bash
   docker compose run --rm finplus python scripts/check_environment.py
   ```

4. Ejecutar las pruebas:

   ```bash
   docker compose run --rm finplus pytest
   ```

5. Iniciar JupyterLab:

   ```bash
   docker compose up
   ```

6. Abrir [http://localhost:8888](http://localhost:8888).

Para detener el entorno:

```bash
docker compose down
```

En macOS o Linux también pueden utilizarse los atajos del `Makefile`:

```bash
make build
make check
make test
make up
```

## Datos

Los archivos de la asignatura deben colocarse localmente en `data/raw/`:

```text
data/raw/CLIENTS.csv
data/raw/BEHAVIOURAL.csv
data/raw/Data_Dictionary.xlsx
```

Los resultados del pipeline se guardarán en `data/processed/`. Ambas carpetas
están excluidas de Git para evitar publicar datos o archivos generados.

## Estructura

| Ruta | Uso |
| --- | --- |
| `data/raw/` | Datos originales, sin modificar |
| `data/processed/` | Datos limpios y datasets analíticos |
| `src/` | Código reutilizable de PySpark |
| `notebooks/` | EDA, calidad y experimentos de ML |
| `tests/` | Pruebas automáticas |
| `scripts/` | Comandos auxiliares y comprobaciones |
| `docs/` | Negocio, arquitectura, KPIs y metodología |
| `dashboard/` | Dashboard o exportación final |
| `reports/` | Resultados generados localmente |

## Flujo de trabajo

- `main`: versión estable.
- `dev`: integración del equipo.
- `feat/*`: desarrollo de cada bloque.
- `docs/*`: memoria y documentación final.

Las ramas de trabajo se integran primero en `dev`. `main` se actualiza cuando
la versión integrada ha sido probada.
