# Contrato de Eventos

Este documento define la estructura y semántica de los eventos generados por el simulador (clientes de la API) y los eventos enriquecidos que FastAPI publica en Kafka.

## 1. Tipos de Eventos (EventType)

| Dominio | Tipos de evento |
|---|---|
| Navegacion | `LOGIN`, `LOGOUT`, `SEARCH_PRODUCT`, `VIEW_PRODUCT`, `COMPARE_PRODUCTS` |
| Carrito y compra | `ADD_TO_CART`, `REMOVE_FROM_CART`, `START_CHECKOUT`, `PURCHASE`, `PAYMENT_REJECTED` |

## 2. Orígenes (Source)

- `web`: Navegador web/escritorio.
- `mobile`: Aplicación móvil.
- `pos`: Terminal POS de tienda.

## 3. Evento de Entrada HTTP (`IncomingEvent`)

Este es el payload que el simulador envía a FastAPI, ya sea individualmente (`/api/v1/events`) o en lotes (`/api/v1/events/batch`).

### Estructura JSON

```json
{
  "user_id": "USR00254",
  "session_id": "SES00891",
  "event_type": "VIEW_PRODUCT",
  "source": "mobile",
  "product_id": "PROD032",
  "quantity": 1,
  "city": "Arequipa",
  "scenario": "BLACK_FRIDAY",
  "occurred_at": "2026-07-25T22:20:35Z"
}
```

### Reglas de Validación
- `user_id` y `session_id` son obligatorios.
- Eventos de tipo `PURCHASE` o `ADD_TO_CART` **requieren** que `product_id` esté presente, de lo contrario la API retornará HTTP 422.
- `quantity` debe ser mayor o igual a 1.

## 4. Evento Enriquecido en Kafka (`EnrichedEvent`)

Una vez que FastAPI acepta y valida el `IncomingEvent`, lo enriquece con metadatos y lo publica en el topic `customer-events` usando `user_id` como clave.

### Estructura JSON

```json
{
  "event_id": "9d3c3a12-b47f-4d4f-a8fb-90d6ff62b983",
  "schema_version": 1,
  "event_time": "2026-07-25T22:20:35Z",
  "ingested_at": "2026-07-25T22:20:35.130Z",
  "user_id": "USR00254",
  "session_id": "SES00891",
  "event_type": "VIEW_PRODUCT",
  "source": "mobile",
  "product_id": "PROD032",
  "category": "technology",
  "price": 2499.90,
  "quantity": 1,
  "amount": 0.0,
  "city": "Arequipa",
  "scenario": "BLACK_FRIDAY"
}
```

### Campos Agregados por FastAPI
- `event_id`: Identificador único (UUIDv4) para deduplicación.
- `schema_version`: Versión del esquema (actualmente `1`).
- `event_time`: Reemplaza a `occurred_at` para estandarización.
- `ingested_at`: Timestamp exacto en el que FastAPI procesó el evento.
- `category` y `price`: Enriquecidos a partir del `product_id` usando el catálogo interno.
- `amount`: Calculado como `price * quantity` (sólo aplicable para compras/carrito, sino `0.0`).
