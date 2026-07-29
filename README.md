# Event Platform

Kafka y Flink se ejecutan con Docker Compose. FastAPI se ejecuta localmente.

## Requisitos

- Docker con Docker Compose
- Python 3.11
- [`uv`](https://docs.astral.sh/uv/)

## Levantar el proyecto

Desde la raiz del repositorio:

```bash
docker compose up -d --build
```

Espera aproximadamente 30 segundos y verifica los contenedores:

```bash
docker compose ps
```

Compose crea los topics y envía automáticamente el job de PyFlink. Comprueba
que `event-platform-flink-job` aparezca como `RUNNING` en:

```text
http://localhost:8081
```

## Levantar FastAPI

En otra terminal:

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

## Levantar el Dashboard

Para correr la interfaz gráfica (Next.js) que se conecta con el backend, abre una nueva terminal y ejecuta:

```bash
cd dashboard
npm install
npm run dev
```

El dashboard estará disponible en `http://localhost:3000`.
