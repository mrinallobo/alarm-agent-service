from typing import Optional
from typing import List
from google.adk.tools import FunctionTool
from database.manager import Database
from kafkaa.manager import KafkaManager as Kafka
from config import ALARM_TOPIC
from models.query import Alarm, FetchAlarmsInput, AlarmRecord
import sqlite3

class Tools:
    def __init__(self):
        self.db = Database()
        self.cursor = self.db.cursor
        self.conn = self.db.conn  
        self.kafka = Kafka()
        self.add_alarm_tool = FunctionTool(func=self.add_alarm_to_db)
        self.request_info_tool = FunctionTool(func=self.request_missing_info)
        self.reject_data_tool = FunctionTool(func=self.reject_invalid_data)
        self.delete_alarm_tool = FunctionTool(func=self.delete_alarm)
        self.confirm_delete_tool = FunctionTool(func=self.confirm_delete)
        self.fetch_alarms_tool = FunctionTool(func=self.fetch_alarms)

    def add_alarm_to_db(self, name: str, meter_target: str, meter_value: int, alarm_type: str) -> str:
        """Add a complete alarm to the database"""
        try:

            result = self.db.add_alarm(name, meter_target, meter_value, alarm_type)

            return result
        except Exception as e:
            return f"ERROR: Failed to add alarm - {str(e)}"
        
    def request_missing_info(self, missing_fields: List[str]) -> str:
        """Request missing information from the user"""
        if not missing_fields:
            return "All required information is provided."
        fields_str = ", ".join(missing_fields)
        return f"I need more information to create the alarm. Please provide: {fields_str}"

    def reject_invalid_data(self, reason: str) -> str:
        """Reject invalid data with explanation"""
        return f"I cannot create this alarm. Reason: {reason}"

    def validate_name(self, name: str) -> bool:
        """Validate if a name is appropriate"""
        if not name or len(name.strip()) < 2:
            return False
        
        inappropriate_names = ["osama", "hitler", "stalin", "bin laden"]
        return name.lower().strip() not in inappropriate_names

    def validate_meter_value(self, value: int) -> bool:
        """Validate if meter value is reasonable"""
        return value is not None and value > 0 and value <= 1000000

    def delete_alarm(self, name: Optional[str] = None, meter_target: Optional[str] = None, 
                     meter_value: Optional[int] = None, alarm_type: Optional[str] = None, 
                     confirm_delete: bool = False) -> str:
        """
        Delete alarms from the database based on flexible criteria.
        Can delete by any combination of name, meter_target, meter_value, and alarm_type.
        
        If confirm_delete=False, shows what would be deleted without actually deleting.
        If confirm_delete=True, performs the actual deletion.
        """
        try:
            filters = []
            params = []
            
            if name:
                filters.append("name = ?")
                params.append(name)
            if meter_target:
                filters.append("meter_target = ?")
                params.append(meter_target)
            if meter_value:
                filters.append("meter_value = ?")
                params.append(meter_value)
            if alarm_type:
                filters.append("alarm_type = ?")
                params.append(alarm_type)
            
            if not filters:
                return "ERROR: At least one filter criteria must be provided (name, meter_target, meter_value, or alarm_type)."
            
            where_clause = " AND ".join(filters)
            
            self.cursor.execute(f"SELECT id, name, meter_target, meter_value, alarm_type FROM alarms WHERE {where_clause}", tuple(params))
            results = self.cursor.fetchall()
            
            if not results:
                criteria = []
                if name: criteria.append(f"name='{name}'")
                if meter_target: criteria.append(f"meter='{meter_target}'")
                if meter_value: criteria.append(f"value={meter_value}")
                if alarm_type: criteria.append(f"type='{alarm_type}'")
                return f"ERROR: No alarms found matching criteria: {', '.join(criteria)}"
            
            if not confirm_delete:
                criteria = []
                if name: criteria.append(f"name='{name}'")
                if meter_target: criteria.append(f"meter='{meter_target}'")
                if meter_value: criteria.append(f"value={meter_value}")
                if alarm_type: criteria.append(f"type='{alarm_type}'")
                
                preview = f"Found {len(results)} alarm(s) matching criteria: {', '.join(criteria)}\n"
                preview += "The following alarms will be deleted:\n"
                for row in results:
                    preview += f"  - ID: {row[0]}, Name: {row[1]}, Meter: {row[2]}, Value: {row[3]}, Type: {row[4]}\n"
                preview += "\nPlease confirm if you want to proceed with deletion."
                return preview
            
            self.cursor.execute(f"DELETE FROM alarms WHERE {where_clause}", tuple(params))
            self.conn.commit()
            
            deleted_count = self.cursor.rowcount
            if deleted_count > 0:
                criteria = []
                if name: criteria.append(f"name='{name}'")
                if meter_target: criteria.append(f"meter='{meter_target}'")
                if meter_value: criteria.append(f"value={meter_value}")
                if alarm_type: criteria.append(f"type='{alarm_type}'")
                return f"SUCCESS: Deleted {deleted_count} alarm(s) matching criteria: {', '.join(criteria)}"
            else:
                return "ERROR: Failed to delete alarms."

        except sqlite3.Error as e:
            return f"ERROR: Database error - {str(e)}"

    def confirm_delete(self, name: Optional[str] = None, meter_target: Optional[str] = None, 
                      meter_value: Optional[int] = None, alarm_type: Optional[str] = None) -> str:
        """
        Confirm and execute the deletion of alarms based on the provided criteria.
        """
        return self.delete_alarm(name=name, meter_target=meter_target, 
                               meter_value=meter_value, alarm_type=alarm_type, 
                               confirm_delete=True)


    def fetch_alarms(self, name: Optional[str] = None, meter_target: Optional[str] = None,
                     meter_value: Optional[int] = None, alarm_type: Optional[str] = None) -> str:
        """
        Fetch alarms based on flexible criteria and return them as a formatted string.
        """
        try:
            filters = []
            params = []

            if name:
                filters.append("name = ?")
                params.append(name)
            if meter_target:
                filters.append("meter_target = ?")
                params.append(meter_target)
            if meter_value:
                filters.append("meter_value = ?")
                params.append(meter_value)
            if alarm_type:
                filters.append("alarm_type = ?")
                params.append(alarm_type)

            if filters:
                where_clause = " WHERE " + " AND ".join(filters)
                query = f"SELECT id, name, meter_target, meter_value, alarm_type FROM alarms{where_clause}"
                self.cursor.execute(query, tuple(params))
            else:
                query = "SELECT id, name, meter_target, meter_value, alarm_type FROM alarms"
                self.cursor.execute(query)
            
            results = self.cursor.fetchall()
            
            if not results:
                if filters:
                    criteria = []
                    if name: criteria.append(f"name='{name}'")
                    if meter_target: criteria.append(f"meter='{meter_target}'")
                    if meter_value: criteria.append(f"value={meter_value}")
                    if alarm_type: criteria.append(f"type='{alarm_type}'")
                    return f"No alarms found matching criteria: {', '.join(criteria)}"
                else:
                    return "No alarms found in the database."
            
            alarm_list = "Found alarms:\n"
            for row in results:
                alarm_list += f"ID: {row[0]}, Name: {row[1]}, Meter: {row[2]}, Value: {row[3]}, Type: {row[4]}\n"
            
            return alarm_list.strip()

        except Exception as e:
            return f"ERROR: Failed to fetch alarms - {str(e)}"