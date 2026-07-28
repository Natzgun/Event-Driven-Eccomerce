from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    kafka_bootstrap_servers: str = "localhost:19092,localhost:19093,localhost:19094"
    kafka_topic_customer_events: str = "customer-events"
    kafka_topic_metrics_events: str = "metrics-events"
    kafka_topic_audience_events: str = "audience-events"
    kafka_topic_alert_events: str = "alert-events"
    kafka_topic_dead_letter_events: str = "dead-letter-events"
    kafka_producer_acks: str = "all"
    kafka_producer_compression: str = "gzip"
    kafka_producer_max_retries: int = 5
    
    fastapi_host: str = "0.0.0.0"
    fastapi_port: int = 8000
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

def get_settings() -> Settings:
    return Settings()
