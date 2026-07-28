package com.eventplatform;

import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.flink.connector.kafka.sink.KafkaRecordSerializationSchema;
import org.apache.kafka.clients.producer.ProducerRecord;

public final class JsonKafkaRecordSerializer
        implements KafkaRecordSerializationSchema<String> {
    private final String topic;
    private final String keyMode;

    public JsonKafkaRecordSerializer(String topic, String keyMode) {
        this.topic = topic;
        this.keyMode = keyMode;
    }

    private static String field(String message, String name) {
        Pattern pattern = Pattern.compile("\\\"" + Pattern.quote(name)
                + "\\\"\\s*:\\s*\\\"([^\\\"]*)\\\"");
        Matcher matcher = pattern.matcher(message);
        return matcher.find() ? matcher.group(1) : "";
    }

    private String key(String message) {
        if ("metric".equals(keyMode)) {
            return field(message, "metric") + ":"
                    + field(message, "dimension") + ":"
                    + field(message, "window_end");
        }
        if ("alert".equals(keyMode)) {
            return field(message, "alert_type") + ":" + field(message, "timestamp");
        }
        String eventId = field(message, "event_id");
        return eventId.isEmpty() ? Integer.toHexString(message.hashCode()) : eventId;
    }

    @Override
    public ProducerRecord<byte[], byte[]> serialize(
            String value, KafkaSinkContext context, Long timestamp) {
        return new ProducerRecord<>(
                topic,
                key(value).getBytes(StandardCharsets.UTF_8),
                value.getBytes(StandardCharsets.UTF_8));
    }
}
