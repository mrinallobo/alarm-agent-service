from dotenv import load_dotenv
import os
from google.adk.models.lite_llm import LiteLlm

load_dotenv(override=True)
class LLM():
    LLM_TYPE= os.getenv("LLM_TYPE")

    if LLM_TYPE=="LOCAL":
        llm = LiteLlm(model=os.getenv("LOCAL_LLM_MODEL"))
    elif LLM_TYPE=="GOOGLE":
        llm = os.getenv("GOOGLE_LLM_MODEL") 



ALARM_TOPIC= os.getenv("ALARM_TOPIC", "alarms_topic")
KAFKA_BROKER_URL = os.getenv("KAFKA_BROKER_URL", "localhost:9092")  