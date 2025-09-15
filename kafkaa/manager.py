from kafka import KafkaProducer
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import KAFKA_BROKER_URL

class KafkaManager:
    def __init__(self, bootstrap_servers=KAFKA_BROKER_URL):
        self.producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8")
        )
        print(f"Alarm Data Producer connected to {bootstrap_servers}")

    def send_alarm_message(self, topic, name, meter_target, meter_value, alarm_type):
        """Send a structured alarm message to Kafka."""
        message = {
            "name": name,
            "meter_target": meter_target,
            "meter_value": meter_value,
            "alarm_type": alarm_type
        }
        self.producer.send(topic, message)
        

    def close(self):
        """Flush and close the producer."""
        self.producer.flush()
        self.producer.close()

#----------------- KAFKA TEST -----------------#

if __name__ == "__main__":
    kafka_mgr = KafkaManager("localhost:29092")


    # Example send
    kafka_mgr.send_alarm_message(
        topic="alarms_topic",
        name="Mr. Chen",
        meter_target="tc",
        meter_value=250,
        alarm_type="High"
    )

    kafka_mgr.close()
