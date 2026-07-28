#!/bin/bash

echo "======================================"
echo "Verifying Docker Compose Services"
echo "======================================"
docker compose ps

echo -e "\n======================================"
echo "Verifying Kafka KRaft Quorum"
echo "======================================"
docker compose exec kafka-1 kafka-metadata-quorum.sh --bootstrap-server kafka-1:9092 describe --replication

echo -e "\n======================================"
echo "Verifying Kafka Topics"
echo "======================================"
docker compose exec kafka-1 kafka-topics.sh --bootstrap-server kafka-1:9092 --describe

echo -e "\n======================================"
echo "Verifying Kafka Consumer Groups"
echo "======================================"
docker compose exec kafka-1 kafka-consumer-groups.sh --bootstrap-server kafka-1:9092 --list
