import sqlite3
from config import ALARM_TOPIC
from kafkaa.manager import KafkaManager

class Database():
    def __init__(self):
        self.conn= sqlite3.connect('alarms.db')
        self.cursor=self.conn.cursor()
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS alarms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            meter_target TEXT,
            meter_value INTEGER,
            alarm_type TEXT
        )
        """)
        self.conn.commit()

    def add_alarm(self, name: str, meter_target: str, meter_value: int, alarm_type: str) -> str:
        """Add a complete alarm to the database"""
        try:
            self.cursor.execute("""
                INSERT INTO alarms (name, meter_target, meter_value, alarm_type)
                VALUES (?, ?, ?, ?)
            """, (name, meter_target, meter_value, alarm_type))
            self.conn.commit()
            kafka = KafkaManager()
            kafka.send_alarm_message(ALARM_TOPIC,name=name, meter_target=meter_target, meter_value=meter_value, alarm_type=alarm_type)


            return f"SUCCESS: Alarm created for {name} - {meter_target} usage target: {meter_value}, notification: {alarm_type}"
        except sqlite3.Error as e:
            return f"ERROR: Database error - {str(e)}"
        
    def show_latest_alarm(self):
        """Display the latest alarm from database"""
        try:
            self.cursor.execute("SELECT * FROM alarms ORDER BY id DESC LIMIT 1")
            result = self.cursor.fetchone()
            if result:
                print(f"✓ Database Entry: ID={result[0]}, Name={result[1]}, Meter={result[2]}, Value={result[3]}, Notification={result[4]}")
        except sqlite3.Error as e:
            print(f"Database query error: {e}")