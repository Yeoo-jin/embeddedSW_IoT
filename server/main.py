from fastapi import FastAPI, UploadFile, File, Form
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

from audio_feature import extract_features_from_audio
from detection_logic import detect_registered_sound

app = FastAPI()

registered_sounds = []
events = []
current_alert = None


class Priority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Event(BaseModel):
    sensor_id: str
    location: str
    spectral_centroid: float
    min_frequency: float
    max_frequency: float
    volume: float
    repeat_count: int
    duration: float


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "server is running"
    }


@app.post("/register-sound-file")
async def register_sound_file(
    sound_name: str = Form(...),
    priority: Priority = Form(...),
    emoji: str = Form(...),
    display_text: str = Form(...),
    file: UploadFile = File(...)
):
    # 이모지 1개 제한
    if len(emoji) != 1:
        return {
            "status": "fail",
            "message": "emoji must be exactly 1 character"
        }

    # 텍스트 영어 + 20자 제한
    if len(display_text) > 20:
        return {
            "status": "fail",
            "message": "display_text must be 20 characters or less"
        }

    if not display_text.replace(" ", "").isalpha():
        return {
            "status": "fail",
            "message": "display_text must contain English letters only"
        }

    audio_bytes = await file.read()
    features = extract_features_from_audio(audio_bytes)

    file_info = {
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size": len(audio_bytes)
    }

    registered_sound = {
        "sound_id": len(registered_sounds) + 1,
        "sound_name": sound_name,
        "priority": priority.value,
        "emoji": emoji,
        "display_text": display_text,
        "file_info": file_info,
        "features": features,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    registered_sounds.append(registered_sound)

    return {
        "status": "success",
        "data": registered_sound
    }


@app.post("/event")
def create_event(event: Event):
    global current_alert

    detected_results = detect_registered_sound(registered_sounds, event)

    saved_event = {
        "id": len(events) + 1,
        "sensor_id": event.sensor_id,
        "location": event.location,
        "spectral_centroid": event.spectral_centroid,
        "min_frequency": event.min_frequency,
        "max_frequency": event.max_frequency,
        "volume": event.volume,
        "repeat_count": event.repeat_count,
        "duration": event.duration,
        "detected_results": detected_results,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    events.append(saved_event)

    if detected_results:
        top_result = max(detected_results, key=lambda x: x["similarity"])

        current_alert = {
            "has_alert": True,
            "is_confirmed": False,
            "sound_name": top_result["sound_name"],
            "priority": top_result["priority"],
            "emoji": top_result["emoji"],
            "display_text": top_result["display_text"],
            "band_response": top_result["band_response"]
        }

        print("알림 감지됨:", saved_event)

        return {
            "detected": True,
            "results": detected_results
        }

    return {
        "detected": False,
        "results": []
    }


@app.get("/alert")
def get_alert():
    if current_alert and not current_alert["is_confirmed"]:
        return {
            "has_alert": True,
            "sound_name": current_alert["sound_name"],
            "priority": current_alert["priority"],
            "emoji": current_alert["emoji"],
            "display_text": current_alert["display_text"],
            "band_response": current_alert["band_response"]
        }

    return {
        "has_alert": False,
        "sound_name": None,
        "priority": None,
        "emoji": None,
        "display_text": None,
        "band_response": None
    }


@app.post("/test-alert")
def test_alert():
    global current_alert

    current_alert = {
        "has_alert": True,
        "is_confirmed": False,
        "sound_name": "test-alert",
        "priority": "HIGH",
        "emoji": "🔥",
        "display_text": "Fire Alert",
        "band_response": {
            "vibration_pattern": "strong",
            "display_message": "🔥 Fire Alert",
            "display_color": "red"
        }
    }

    return {
        "status": "success",
        "message": "test-success",
        "alert": current_alert
    }


@app.post("/clear-alert")
def clear_alert():
    global current_alert

    if current_alert:
        current_alert["is_confirmed"] = True

    return {
        "status": "success",
        "message": "clear-success"
    }


@app.get("/registered-sounds")
def get_registered_sounds():
    return {
        "count": len(registered_sounds),
        "registered_sounds": registered_sounds
    }


@app.get("/events")
def get_events():
    return {
        "count": len(events),
        "events": events
    }