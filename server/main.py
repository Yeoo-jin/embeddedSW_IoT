from fastapi import FastAPI, UploadFile, File, Form
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

from audio_feature import extract_features_from_audio
from detection_logic import detect_registered_sound

app = FastAPI()

# 등록된 알림음 저장소
registered_sounds = []

# 감지 이벤트 저장소
events = []


class Priority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Event(BaseModel):
    sensor_id: str
    location: str
    peak_frequency: float
    min_frequency: float    # 추가 - audio_feature의 min_frequency
    max_frequency: float    # 추가 - audio_feature의 max_frequency
    volume: float           # audio_feature의 min_volume
    repeat_count: int       # audio_feature의 min_repeat_count
    duration: float         # audio_feature의 min_duration


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "server is running"
    }


@app.post("/register-sound-file")
async def register_sound_file(
    sound_name: str = Form(...),
    priority: Priority = Form(...),  # HIGH / MEDIUM / LOW
    file: UploadFile = File(...)
):
    # 1. 업로드된 파일 읽기
    audio_bytes = await file.read()

    # 2. audio_feature.py에서 특징값 추출
    features = extract_features_from_audio(audio_bytes)

    # 3. 파일 정보 저장
    file_info = {
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size": len(audio_bytes)
    }

    # 4. 등록 알림음 데이터 생성
    registered_sound = {
        "sound_id": len(registered_sounds) + 1,
        "sound_name": sound_name,
        "priority": priority.value,
        "file_info": file_info,
        "features": features,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    # 5. 임시 저장
    registered_sounds.append(registered_sound)

    return {
        "status": "success",
        "data": registered_sound
    }


@app.post("/event")
def create_event(event: Event):
    # 등록된 알림음과 현재 소리 비교
    detected_results = detect_registered_sound(registered_sounds, event)

    # 감지된 경우
    if detected_results:
        saved_event = {
            "id": len(events) + 1,
            "sensor_id": event.sensor_id,
            "location": event.location,
            "peak_frequency": event.peak_frequency,
            "min_frequency": event.min_frequency,
            "max_frequency": event.max_frequency,
            "volume": event.volume,
            "repeat_count": event.repeat_count,
            "duration": event.duration,
            "detected_results": detected_results,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        events.append(saved_event)

        print("알림 감지됨:", saved_event)

        return {
            "detected": True,
            "results": detected_results
        }

    # 감지 안 된 경우
    saved_event = {
        "id": len(events) + 1,
        "sensor_id": event.sensor_id,
        "location": event.location,
        "peak_frequency": event.peak_frequency,
        "min_frequency": event.min_frequency,
        "max_frequency": event.max_frequency,
        "volume": event.volume,
        "repeat_count": event.repeat_count,
        "duration": event.duration,
        "detected_results": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    events.append(saved_event)

    return {
        "detected": False,
        "results": []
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