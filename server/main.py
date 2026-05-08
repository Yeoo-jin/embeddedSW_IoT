from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime

app = FastAPI()

events = []

class Event(BaseModel):
    sound_type: str
    risk_level: str
    message: str

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "server is running"
    }

@app.post("/event")
def create_event(event: Event):
    new_event = {
        "id": len(events) + 1,
        "sound_type": event.sound_type,
        "risk_level": event.risk_level,
        "message": event.message,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    events.append(new_event)

    print("이벤트 저장됨:", new_event)

    return {
        "status": "success",
        "message": "event saved",
        "data": new_event
    }

@app.get("/events")
def get_events():
    return {
        "count": len(events),
        "events": events
    }