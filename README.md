# Contenedor Docker con UV más Python con soporte para DevContainers

Aplicación FastAPI de ejemplo con el gestor de paquetes UV en Docker. Este repositorio está basado en el [contenedor de referencia del equipo de UV](https://github.com/astral-sh/uv-docker-example), ofrecido con licencia MIT.

Este contendor forma parte del proyecto Curri (Contenedores Unificados para Recursos Recurrentes de IA), los andamios de la infraestructura de IA municipal.

## Versión

| Versión | Fecha | Descripción | Autor |
|---------|-------|-------------|-------|
| 0.0.1 | 2025-03-28 | Versión inicial | [@garciasces](https://github.com/garciasces) |
| 0.0.2 | 2025-04-25 | Mejoras de seguridad. pre-commit. integración secretos | [@garciasces](https://github.com/garciasces) |

## Cambios realizados respecto al contenedor de referencia

- Se ha optado por una construcción multietapa para reducir el tamaño final de la imagen.
- El contendor no utiliza el usuario root
- Se ha agregado soporte para DevContainers
- Se han agregado tareas para ejecutar dentro del entorno de desarrollo VSCode/Cursor
- Se ha agregado soporte para testing con pytest
- Se ha añadido pre-commit para verificación de código y secretos
- Se ha agregado soporte para configuración y secretos parametrizables
- Se ha añadido soporte para generación dinámica de contenidos

## Cambios realizados respecto a la guía de desarrollo sobre contenedores

A la hora de crear este contenedor, se ha tenido en cuenta la [Guía para Desarrolladores: Trabajando con Remote Containers en VS Code](https://servint.madrid.es/confluence/pages/viewpage.action?pageId=133834556), introduciendo los siguientes cambios:

- La construcción del contenedor se realiza en formato multietapa para reducir el tamaño final de la imagen.
- El gestor de paquetes utilizado es uv en lugar de pip
- La gestión de paquetes se realiza con uv sync en lugar de pip install -r requirements.txt
- El versionado de los paquetes utiliza uv.lock y pyproject.toml en lugar de requirements.txt
- Sólo se ofrece la variante de contenedor único, en lugar de docker-compose
- Se reemplaza black y flake8 por ruff
- No se ha incluido mypy, ya que en la actualidad no se está utilizando en los desarrollos actuales. Podría volver a incluirse a futuro.

## Desarrollo

Existen varias formas de ejecutar el contenedor de desarrollo, siendo la más recomendable utilizar las funcionalidades de VS Code/Cursor con la extensión de Remote Containers.

### Construir y ejecutar manualmente

```bash
docker build -f .devcontainer/Dockerfile.dev -t uv-docker-example-dev .
docker run -p 8000:8000 -v $(pwd):/app uv-docker-example-dev
```
### Usar el script para ejecutar el contenedor

Se proporciona un script `run.sh` para construir rápidamente la imagen y ejecutar un contenedor:

```bash
./run.sh
```

### Usar VS Code/Cursor con Remote Containers

1. Instala la extensión "Remote - Containers" en VS Code/Cursor
2. Abre el proyecto en VS Code/Cursor
3. Haz clic en el icono de Remote Containers en la esquina inferior izquierda
4. Selecciona "Reopen in Container"

### Tareas y Configuración en VS Code/Cursor

El proyecto incluye configuraciones específicas para VS Code/Cursor:

#### Tareas (.vscode/tasks.json)

Para ejecutar estas tareas:
1. Abre la paleta de comandos (Ctrl+Shift+P o Cmd+Shift+P)
2. Escribe "Tasks: Run Task"
3. Selecciona la tarea que deseas ejecutar

Este es el listado de tareas disponibles:
- **Run Development Server**: Ejecuta el servidor de desarrollo FastAPI
- **Update Dependencies**: Actualiza las dependencias usando UV
- **Lint with Ruff**: Ejecuta el linter Ruff en el código fuente
- **Format with Ruff**: Ejecuta el formateador Ruff en el código fuente
- **Pre-commit**: Ejecuta el pre-commit con las tareas de linting y formateo
- **Run Tests**: Ejecuta las pruebas con pytest

El comando que ejecuta cada tarea puede consultarse en el fichero `.vscode/tasks.json`

### Configuración de Depuración (.vscode/launch.json)

El proyecto incluye una configuración de depuración para FastAPI que te permite:
1. Establecer puntos de interrupción en el código
2. Iniciar la depuración con F5
3. Inspeccionar variables y estados durante la ejecución

### Configuración y Secretos en desarrollo

**El contenedor de pruebas no emplea ningunas credenciales ni ofrece ningún mecanismo de validación tanto en producción como en desarrollo.**

Estos ficheros se ofrecen como muestra de ficheros de configuración compatibles con las funcionalidades de la libreria de configuración de `fwiam-configuracion`.

El proyecto utiliza archivos de configuración y secretos en la carpeta `config/`:

- `config/config.local.template.yaml`: Plantilla para parámetros de configuración
- `config/secrets.local.template.yaml`: Plantilla para secretos

### Pre-commit Hooks

El proyecto utiliza pre-commit en desarrollo para asegurar la calidad del código y evitar la exposición accidental de secretos. Cuando vayamos a hacer un commit desde el contenedor, este realizará una serie de validaciones personalizadas.

Los hooks incluyen:
- Formateo automático con Ruff
- Detección de secretos en archivos YAML
- Verificación de archivos y formato

Es posible ejecutar los pre-commit hooks manualmente con el comando dentro del contenedor:

```bash
pre-commit run --all-files
```

## Producción

Para construir y ejecutar el contenedor de producción:

```bash
docker build -t uv-docker-example .
docker run -p 8000:8000 uv-docker-example
```

### Estructura del Proyecto

- `Dockerfile`: Configuración optimizada para producción (multistage build)
- `pyproject.toml`: Definición del proyecto y dependencias
- `src/uv_docker_example/`: Código fuente principal de la aplicación
- `config/`: Plantillas de configuración y secretos de ejemplo
- `tests/`: Pruebas unitarias
- `utils/`: Utilidades varias
- `.devcontainer/`: Configuración del contenedor de desarrollo
- `.devcontainer/Dockerfile.dev`: Configuración para el entorno de desarrollo
- `.vscode/`: Configuraciones para VS Code/Cursor

Existen ficheros adicionales, que se han omitido de esta guía rápida por simplicidad.

### Funcionalidades

#### Endpoints API

- `GET /`: Retorna "Hello World"
- `GET /{name}`: Retorna "Hello {name}" - Permite personalizar el saludo
