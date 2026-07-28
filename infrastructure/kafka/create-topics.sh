#!/bin/bash

BOOTSTRAP_SERVER=${1:-kafka-1:9092}

echo "Creating topics in Kafka cluster at $BOOTSTRAP_SERVER"

create_topic() {
  local TOPIC_NAME=$1
  local PARTITIONS=$2
  local REPLICATION=$3
  local EXTRA_CONFIGS=$4

  echo "Creating/checking topic: $TOPIC_NAME"
  
  if kafka-topics.sh --bootstrap-server "$BOOTSTRAP_SERVER" --list | grep -q "^$TOPIC_NAME$"; then
    echo "Topic $TOPIC_NAME already exists. Skipping."
  else
    if [ -z "$EXTRA_CONFIGS" ]; then
      kafka-topics.sh --bootstrap-server "$BOOTSTRAP_SERVER" --create \
        --topic "$TOPIC_NAME" --partitions "$PARTITIONS" --replication-factor "$REPLICATION" \
        --config retention.ms=86400000 --config cleanup.policy=delete --config min.insync.replicas=2
    else
      kafka-topics.sh --bootstrap-server "$BOOTSTRAP_SERVER" --create \
        --topic "$TOPIC_NAME" --partitions "$PARTITIONS" --replication-factor "$REPLICATION" \
        --config retention.ms=86400000 $EXTRA_CONFIGS --config min.insync.replicas=2
    fi
    echo "Successfully created topic $TOPIC_NAME."
  fi
}

create_topic "customer-events" 6 3
create_topic "metrics-events" 3 3
create_topic "audience-events" 6 3 "--config cleanup.policy=compact,delete"
create_topic "alert-events" 3 3
create_topic "dead-letter-events" 3 3

echo "All topics processed."
