package com.eventplatform;

import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.apache.flink.connector.kafka.sink.KafkaRecordSerializationSchema;
import org.apache.flink.connector.kafka.sink.KafkaRecordSerializationSchema.KafkaSinkContext;
import org.apache.kafka.clients.producer.ProducerRecord;

public final class AudienceKafkaRecordSerializer
        implements KafkaRecordSerializationSchema<String> {
    private static final Pattern USER_ID = Pattern.compile("\\\"user_id\\\"\\s*:\\s*\\\"([^\\\"]+)\\\"");
    private static final Pattern AUDIENCE = Pattern.compile("\\\"audience\\\"\\s*:\\s*\\\"([^\\\"]+)\\\"");

    @Override
    public ProducerRecord<byte[], byte[]> serialize(
            String value, KafkaSinkContext context, Long timestamp) {
        return new ProducerRecord<>(
                "audience-events",
                key(value).getBytes(StandardCharsets.UTF_8),
                value.getBytes(StandardCharsets.UTF_8));
    }

    private static String key(String value) {
        return extract(USER_ID, value) + ":" + extract(AUDIENCE, value);
    }

    private static String extract(Pattern pattern, String value) {
        Matcher matcher = pattern.matcher(value);
        if (!matcher.find()) {
            throw new IllegalArgumentException("Audience message is missing a required key field");
        }
        return matcher.group(1);
    }
}
