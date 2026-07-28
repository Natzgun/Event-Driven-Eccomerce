from pyflink.datastream.functions import TimestampAssigner
from pyflink.datastream import WatermarkStrategy
from pyflink.common import Duration

class CustomerEventTimestampAssigner(TimestampAssigner):
    def extract_timestamp(self, value, record_timestamp):
        return value.event_time

def create_watermark_strategy():
    return WatermarkStrategy.for_bounded_out_of_orderness(Duration.of_seconds(120)) \
        .with_timestamp_assigner(CustomerEventTimestampAssigner())
