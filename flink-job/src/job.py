"""
PyFlink job: real-time customer event processing pipeline.
Reads customer-events from Kafka, computes metrics/audiences/alerts,
and writes results to metrics-events, audience-events, alert-events.
"""
import os
import json
import logging
from datetime import datetime, timezone

from pyflink.datastream import StreamExecutionEnvironment, CheckpointingMode
from pyflink.datastream.connectors.kafka import KafkaSource, KafkaOffsetsInitializer
from pyflink.common.serialization import SimpleStringSchema
from pyflink.common.watermark_strategy import WatermarkStrategy
from pyflink.common import Duration, Time, Types
from pyflink.datastream.window import TumblingEventTimeWindows, SlidingEventTimeWindows

from schemas import CustomerEvent
from metrics import (
    EventsPerSecondFunction,
    ActiveUsersFunction,
    EventsByTypeFunction,
    TopProductsFunction,
    RegionalPurchasesFunction,
    TemporalTrendFunction,
    ConversionFunction,
)
from audiences import AudienceDetectionFunction
from alerts import (
    PaymentRejectionAlertFunction,
    TrafficDropAlertFunction,
    CartAbandonmentAlertFunction,
    ProductViralAlertFunction,
)
from sinks import create_metrics_sink, create_audience_sink, create_alert_sink, create_dlq_sink


logger = logging.getLogger(__name__)


def _iso_to_ms(value) -> int:
    """Convert ISO datetime string or epoch-ms int to epoch milliseconds."""
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return int(dt.timestamp() * 1000)
    return 0


def parse_event(data: str):
    """Parse JSON string into CustomerEvent. Returns None on failure (→ DLQ)."""
    try:
        obj = json.loads(data)
        obj["event_time"] = _iso_to_ms(obj.get("event_time", 0))
        obj["ingested_at"] = _iso_to_ms(obj.get("ingested_at", 0))
        return CustomerEvent(**obj)
    except Exception as e:
        logger.warning(f"Failed to parse event: {e} | data={data[:200]}")
        return None



class EventTimestampAssigner:
    """Extracts event_time (ms since epoch) from CustomerEvent for watermarking."""
    def extract_timestamp(self, value, record_timestamp: int) -> int:
        return value.event_time


def main():
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(4)

    # ── Checkpointing ────────────────────────────────────────────────────────
    env.enable_checkpointing(30_000, CheckpointingMode.EXACTLY_ONCE)
    checkpoint_dir = os.environ.get(
        "FLINK_CHECKPOINT_DIR", "file:///opt/flink/checkpoints"
    )
    env.get_checkpoint_config().set_checkpoint_storage_dir(checkpoint_dir)
    env.get_checkpoint_config().set_min_pause_between_checkpoints(10_000)
    env.get_checkpoint_config().set_max_concurrent_checkpoints(1)

    bootstrap = os.environ.get(
        "KAFKA_BOOTSTRAP_SERVERS_INTERNAL",
        "kafka-1:9092,kafka-2:9092,kafka-3:9092",
    )
    max_out_of_orderness_seconds = int(
        os.environ.get("FLINK_MAX_OUT_OF_ORDERNESS_SECONDS", "120")
    )

    # ── Source ───────────────────────────────────────────────────────────────
    source = (
        KafkaSource.builder()
        .set_bootstrap_servers(bootstrap)
        .set_topics("customer-events")
        .set_group_id("flink-audience-job-v1")
        .set_starting_offsets(KafkaOffsetsInitializer.earliest())
        .set_value_only_deserializer(SimpleStringSchema())
        .build()
    )

    raw_stream = env.from_source(
        source, WatermarkStrategy.no_watermarks(), "KafkaSource[customer-events]"
    )

    # ── Parse + DLQ split ────────────────────────────────────────────────────
    tagged = raw_stream.map(lambda raw: (raw, parse_event(raw)))

    valid_stream = (
        tagged
        .filter(lambda x: x[1] is not None)
        .map(lambda x: x[1])
        .assign_timestamps_and_watermarks(
            WatermarkStrategy
            .for_bounded_out_of_orderness(Duration.of_seconds(max_out_of_orderness_seconds))
            .with_idleness(Duration.of_seconds(5))
            .with_timestamp_assigner(EventTimestampAssigner())
        )
    )

    dlq_stream = (
        tagged
         .filter(lambda x: x[1] is None)
        .map(lambda x: x[0], output_type=Types.STRING())
    )

    # ── Metrics ──────────────────────────────────────────────────────────────
    metrics_sink = create_metrics_sink(bootstrap)
    audience_sink = create_audience_sink(bootstrap)
    alert_sink = create_alert_sink(bootstrap)
    dlq_sink = create_dlq_sink(bootstrap)

    # events_per_second - tumbling 5s global
    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.seconds(5)))
      .apply(EventsPerSecondFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # active_users - distinct users over sliding 5min/30s
    (valid_stream
      .window_all(SlidingEventTimeWindows.of(Time.minutes(5), Time.seconds(30)))
      .apply(ActiveUsersFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # events_by_type — tumbling 10s global
    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.seconds(10)))
      .apply(EventsByTypeFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # top products — sliding 5min/30s global
    (valid_stream
      .window_all(SlidingEventTimeWindows.of(Time.minutes(5), Time.seconds(30)))
      .apply(TopProductsFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # purchases_by_region - complete region map per tumbling 1min window
    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(1)))
      .apply(RegionalPurchasesFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # temporal_trend — tumbling 1min global
    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(1)))
      .apply(TemporalTrendFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # conversion_rate — sliding 10min/1min over all observed sessions
    (valid_stream
      .window_all(SlidingEventTimeWindows.of(Time.minutes(10), Time.minutes(1)))
      .apply(ConversionFunction(), output_type=Types.STRING())
     .sink_to(metrics_sink))

    # ── Audiences ────────────────────────────────────────────────────────────
    (valid_stream
      .key_by(lambda e: e.user_id)
      .process(AudienceDetectionFunction(), output_type=Types.STRING())
     .sink_to(audience_sink))

    # ── Alerts ───────────────────────────────────────────────────────────────
    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(5)))
      .apply(PaymentRejectionAlertFunction(), output_type=Types.STRING())
     .sink_to(alert_sink))

    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(5)))
      .apply(TrafficDropAlertFunction(), output_type=Types.STRING())
     .sink_to(alert_sink))

    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(5)))
      .apply(CartAbandonmentAlertFunction(), output_type=Types.STRING())
     .sink_to(alert_sink))

    (valid_stream
      .window_all(TumblingEventTimeWindows.of(Time.minutes(1)))
      .apply(ProductViralAlertFunction(), output_type=Types.STRING())
     .sink_to(alert_sink))

    # ── DLQ ──────────────────────────────────────────────────────────────────
    dlq_stream.sink_to(dlq_sink)

    # ── Execute ──────────────────────────────────────────────────────────────
    env.execute("event-platform-flink-job")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
