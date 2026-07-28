from pyflink.datastream.connectors.kafka import (
    KafkaSink,
)
from pyflink.java_gateway import get_gateway


def _build_sink(bootstrap_servers: str, record_serializer) -> KafkaSink:
    gateway = get_gateway()
    builder = gateway.jvm.org.apache.flink.connector.kafka.sink.KafkaSink.builder()
    builder.setBootstrapServers(bootstrap_servers)
    builder.setRecordSerializer(record_serializer)
    builder.setDeliveryGuarantee(
        gateway.jvm.org.apache.flink.connector.base.DeliveryGuarantee.AT_LEAST_ONCE
    )
    return KafkaSink(builder.build())


def create_metrics_sink(bootstrap_servers: str) -> KafkaSink:
    gateway = get_gateway()
    serializer = gateway.jvm.com.eventplatform.JsonKafkaRecordSerializer(
        "metrics-events", "metric"
    )
    return _build_sink(bootstrap_servers, serializer)


def create_audience_sink(bootstrap_servers: str) -> KafkaSink:
    gateway = get_gateway()
    return _build_sink(
        bootstrap_servers,
        gateway.jvm.com.eventplatform.AudienceKafkaRecordSerializer(),
    )


def create_alert_sink(bootstrap_servers: str) -> KafkaSink:
    gateway = get_gateway()
    serializer = gateway.jvm.com.eventplatform.JsonKafkaRecordSerializer(
        "alert-events", "alert"
    )
    return _build_sink(bootstrap_servers, serializer)


def create_dlq_sink(bootstrap_servers: str) -> KafkaSink:
    gateway = get_gateway()
    serializer = gateway.jvm.com.eventplatform.JsonKafkaRecordSerializer(
        "dead-letter-events", "event"
    )
    return _build_sink(bootstrap_servers, serializer)
