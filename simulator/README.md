# E-Commerce Event Simulator

Este módulo es el generador principal de datos para la plataforma de E-Commerce basada en eventos (Big Data). Simula el comportamiento de múltiples perfiles de usuarios virtuales (agentes) y publica en tiempo real sus acciones asíncronamente a través de una API REST HTTP (FastAPI).

## Características Principales

*   **Agentes Independientes:** Utiliza `asyncio` para mantener cientos o miles de agentes concurrentes, cada uno evaluando probabilidades de acción (comprar, buscar, agregar al carrito) según su perfil (Compulsivo, Explorador, Indeciso, etc.).
*   **Tiempo Virtual Escalonado:** Permite acelerar el tiempo real a velocidades simuladas (ej. 1 minuto real = 1 hora simulada) para generar historiales rápidamente en bases de datos analíticas.
*   **Envío por Lotes (Batch):** El transporte HTTP implementa colas locales y agrupa eventos para inyectarlos como un payload masivo al Backend, con un sistema resistente a fallos.
*   **Monitor de EPS:** Mide y loguea en la consola en tiempo real la cantidad de Eventos Por Segundo generados.

## Instalación

Este proyecto utiliza el gestor moderno y ultrarrápido **uv**.

1. Asegúrate de tener instalado [uv](https://github.com/astral-sh/uv).
2. Clona el repositorio e ingresa a la carpeta:
    ```bash
    cd simulator
    ```
3. Sincroniza e instala todas las dependencias del entorno:
    ```bash
    uv sync
    ```

## Uso

Asegúrate de que la infraestructura (Kafka y el Backend de FastAPI) estén corriendo antes de iniciar la simulación, de lo contrario los lotes serán rechazados de forma segura (graceful degradation).

Para iniciar una simulación con 1,000 agentes usando el escenario por defecto:

```bash
uv run python -m src.main --scenario baseline --agents 1000
```

### Escenarios

Puedes alternar la configuración base editando o apuntando a los diferentes archivos YAML en `config/`:
*   `--scenario baseline`: Tráfico y conversiones normales.
*   `--scenario black_friday`: Multiplicadores de compra y tráfico severamente aumentados.
*   `--scenario christmas`: Compras con alta probabilidad nocturna.

## Pruebas (Tests)

La lógica de estado y probabilidad de los agentes cuenta con una suite de pruebas para garantizar el determinismo y que cada perfil siga estrictamente las reglas acordadas con Flink. Para ejecutar los tests unitarios:

```bash
uv run pytest tests/
```
