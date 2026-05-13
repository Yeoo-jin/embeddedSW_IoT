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

# 현재 알림 상태
current_alert = None


class Priority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Event(BaseModel):
    sensor_id: str
    location: str
    peak_frequency: float
    min_frequency: float    # audio_feature의 min_frequency
    max_frequency: float    # audio_feature의 max_frequency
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
    global current_alert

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

        # 가장 높은 유사도의 결과를 현재 알림으로 저장
        top_result = max(detected_results, key=lambda x: x["similarity"])
        current_alert = {
            "has_alert": True,
            "is_confirmed": False,  # 확인 여부
            "sound_name": top_result["sound_name"],
            "priority": top_result["priority"],
            "band_response": top_result["band_response"]
        }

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


@app.get("/alert")
def get_alert():
    # B가 1초마다 확인하는 API
    # is_confirmed가 False인 경우만 알림 반환
    if current_alert and not current_alert["is_confirmed"]:
        return {
            "has_alert": True,
            "sound_name": current_alert["sound_name"],
            "priority": current_alert["priority"],
            "band_response": current_alert["band_response"]
        }
    return {
        "has_alert": False,
        "sound_name": None,
        "priority": None,
        "band_response": None
    }


@app.post("/test-alert")
def test_alert():
    # B 테스트용 더미 알림 강제 발생
    global current_alert
    current_alert = {
        "has_alert": True,
        "is_confirmed": False,
        "sound_name": "test-test-test",
        "priority": "HIGH",
        "band_response": {
            "vibration_pattern": "strong",
            "display_message": "emergency",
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
    # 알림 확인 처리 - current_alert를 None으로 만들지 않고 confirmed만 True로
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