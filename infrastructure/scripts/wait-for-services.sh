#!/bin/bash

echo "Waiting for services to be ready..."

# Wait for Kafka
echo "Waiting for Kafka..."
KAFKA_READY=0
for i in {1..30}; do
  if docker compose exec -T kafka-1 kafka-topics.sh --bootstrap-server kafka-1:9092 --list > /dev/null 2>&1; then
    KAFKA_READY=1
    echo "Kafka is ready!"
    break
  fi
  echo "Kafka not ready yet, retrying in 5 seconds... ($i/30)"
  sleep 5
done

if [ $KAFKA_READY -eq 0 ]; then
  echo "Timeout waiting for Kafka."
  exit 1
fi

# Wait for Flink
echo "Waiting for Flink JobManager..."
FLINK_READY=0
for i in {1..30}; do
  if curl -s -f http://localhost:8081/overview > /dev/null 2>&1; then
    FLINK_READY=1
    echo "Flink is ready!"
    break
  fi
  echo "Flink not ready yet, retrying in 5 seconds... ($i/30)"
  sleep 5
done

if [ $FLINK_READY -eq 0 ]; then
  echo "Timeout waiting for Flink."
  exit 1
fi

echo "All services are ready!"
exit 0
