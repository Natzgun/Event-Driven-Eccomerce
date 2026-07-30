# Event Platform

Kafka y Flink se ejecutan con Docker Compose. FastAPI, el simulador y el
dashboard se ejecutan localmente.

## Requisitos

- Docker con Docker Compose
- Python 3.11
- [`uv`](https://docs.astral.sh/uv/)
- [Bun](https://bun.sh/)

## Levantar todo

Ejecuta cada bloque en una terminal distinta.

### 1. Kafka y Flink

Desde la raíz del repositorio:

```bash
docker compose up -d --build
```

Espera aproximadamente 30 segundos y verifica los contenedores:

```bash
docker compose ps
```

Compose crea los topics y envía automáticamente el job de PyFlink. Comprueba
que `event-platform-flink-job` aparezca como `RUNNING` en el panel de Flink:

```text
http://localhost:8081
```

### 2. FastAPI

En otra terminal, desde la raíz del repositorio:

```bash
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Verifica la conexión con Kafka:

```bash
curl http://localhost:8000/api/v1/health/ready
```

Debe responder con `"status":"ready"` y `"kafka":true`.

### 3. Simulador

En otra terminal:

```bash
cd simulator
uv sync
uv run python -m src.main --scenario baseline --agents 100
```

Escenarios disponibles: `baseline`, `black_friday` y `christmas`.
Puedes cambiar la cantidad de agentes con `--agents`.

### 4. Dashboard

En otra terminal:

```bash
cd dashboard
bun install
bun dev
```

Abre `http://localhost:3000`.

El dashboard publica snapshots consolidados cada 10 segundos. EPS y eventos
aparecen después de aproximadamente 10-20 segundos; las métricas con ventanas
de un minuto aparecen después de cerrar la primera ventana.

## Endpoints para los bots

Los bots deben enviar lotes para reducir conexiones HTTP:

```text
POST http://localhost:8000/api/v1/events/batch
```

```json
{
  "events": [
    {
      "user_id": "USR00001",
      "session_id": "SES00001",
      "event_type": "VIEW_PRODUCT",
      "source": "web",
      "product_id": "PROD001",
      "quantity": 1,
      "city": "Lima",
      "scenario": "BASELINE",
      "occurred_at": "2026-11-27T10:00:00Z"
    }
  ]
}
```

Para enviar o depurar un solo evento:

```text
POST http://localhost:8000/api/v1/events
```

Valores válidos de `source`: `web`, `mobile`, `pos`.

Valores válidos de `event_type`: `LOGIN`, `LOGOUT`, `SEARCH_PRODUCT`,
`VIEW_PRODUCT`, `COMPARE_PRODUCTS`, `ADD_TO_CART`, `REMOVE_FROM_CART`,
`START_CHECKOUT`, `PURCHASE`, `PAYMENT_REJECTED`.

FastAPI responde `202` cuando Kafka confirma la publicación. El contrato
interactivo completo está disponible en:

```text
http://localhost:8000/docs
```

## Probar el flujo completo

Desde la raiz del repositorio:

```bash
uv run --project backend --extra dev python infrastructure/scripts/e2e_test.py
```

Para validar todos los datos requeridos por el dashboard:

```bash
uv run --project backend --extra dev python infrastructure/scripts/dashboard_contract_test.py
```

## Endpoints del dashboard

```text
GET  http://localhost:8000/api/v1/dashboard/snapshot
WS   ws://localhost:8000/api/v1/ws/dashboard
```

Contrato y tipos TypeScript: [`docs/dashboard-contract.md`](docs/dashboard-contract.md).

## Detener el proyecto

Detén FastAPI con `Ctrl+C` y luego ejecuta:

```bash
docker compose down
```

Para eliminar también todos los datos de Kafka y checkpoints de Flink:

```bash
docker compose down -v
```

## Reinicio limpio

Usa este comando cuando quieras eliminar eventos, offsets y checkpoints
anteriores antes de comenzar una simulación nueva:

```bash
docker compose down -v
docker compose up -d --build
```

Después vuelve a iniciar FastAPI, el simulador y el dashboard en ese orden.
