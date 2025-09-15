from pydantic import BaseModel,Field
from typing import Optional, List, Literal


class Alarm(BaseModel):
    name: Optional[str] = Field(None, description="The name of the person")
    meter_target: Optional[Literal["water", "electricity", "gas", "coal"]] = Field(None, description="Type of meter")
    meter_value: Optional[int] = Field(None, description="Target value for the meter")
    alarm_type: Optional[Literal["phone", "email"]] = Field(None, description="How to notify")
    missing_fields: List[str] = Field(default_factory=list, description="List of missing required fields")

class Delete(BaseModel):
    name: Optional[str] = Field(None, description="The name of the person (optional)")
    meter_target: Optional[Literal["water", "electricity", "gas", "coal"]] = Field(None, description="Type of meter")
    meter_value: Optional[int] = Field(None, description="Target value for the meter")
    alarm_type: Optional[Literal["phone", "email"]] = Field(None, description="How to notify")
    missing_fields: List[str] = Field(default_factory=list, description="List of missing required fields")


class FetchCriteria(BaseModel):
    name: Optional[str] = Field(None, description="The name of the person (optional)")
    meter_target: Optional[Literal["water", "electricity", "gas", "coal"]] = Field(None, description="Type of meter")
    meter_value: Optional[int] = Field(None, description="Target value for the meter") 
    alarm_type: Optional[Literal["phone", "email"]] = Field(None, description="How to notify")


class AlarmRecord(BaseModel):
    name: str
    meter_target: str
    meter_value: int
    alarm_type: str

class FetchAlarmsInput(BaseModel):
    name: str
    meter_target: Optional[str] = None
    meter_value: Optional[int] = None
    alarm_type: Optional[str] = None