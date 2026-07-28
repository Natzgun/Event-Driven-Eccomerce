FROM flink:1.20.1-scala_2.12-java17

# Install Python 3.11
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 python3.11-dev python3-pip wget openjdk-17-jdk-headless && \
    update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 && \
    update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1 && \
    rm -rf /var/lib/apt/lists/*

# Install PyFlink (pinned to match the Flink runtime version)
RUN pip3 install --no-cache-dir apache-flink==1.20.1

# Download Flink Kafka connector JAR (includes kafka-clients transitively in fat jar)
RUN wget -q -P /opt/flink/lib/ \
    https://repo1.maven.org/maven2/org/apache/flink/flink-connector-kafka/3.3.0-1.20/flink-connector-kafka-3.3.0-1.20.jar

# Download kafka-clients JAR (required by flink-connector-kafka at runtime)
# flink-connector-kafka 3.3.0-1.20 depends on kafka-clients 3.7.x; 3.9.1 is compatible
RUN wget -q -P /opt/flink/lib/ \
    https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.7.1/kafka-clients-3.7.1.jar

# Analytical topics use deterministic keys for ordering and replay.
COPY java/ /tmp/java/
RUN javac -cp '/opt/flink/lib/*' -d /tmp/java-classes \
    /tmp/java/com/eventplatform/*.java && \
    jar cf /opt/flink/lib/event-platform-kafka-serializers.jar -C /tmp/java-classes .

# Copy job source files
COPY src/ /opt/flink/usrlib/

WORKDIR /opt/flink/usrlib
