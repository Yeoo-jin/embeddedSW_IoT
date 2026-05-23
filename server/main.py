from fastapi import FastAPI, UploadFile, File, Form
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

from audio_feature import extract_features_from_audio
from detection_logic import detect_registered_sound
from database import (
    init_db, save_registered_sound, load_registered_sounds,
    save_alert, load_alert_history, load_last_alert_times,
    delete_registered_sound
)

app = FastAPI()

registered_sounds = []  # 등록된 알림음 목록 (DB에서 로드, detection 속도 위해 메모리 유지)
events = []             # 수신된 센서 이벤트 이력 (인메모리)
current_alert = None    # 현재 밴드에 표시 중인 알림
alert_queue = []        # 대기 중인 알림 목록 (HIGH → MEDIUM → LOW 정렬 유지)
alert_history = {}      # {sound_id: 마지막_알림_datetime} — 중복 제거용

PRIORITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
DUPLICATE_COOLDOWN_SECONDS = 60  # 같은 소리가 1분 이내 재감지되면 무시


@app.on_event("startup")
def startup():
    global registered_sounds, alert_history
    init_db()
    registered_sounds = load_registered_sounds()
    for sound_id, last_at_str in load_last_alert_times().items():
        alert_history[sound_id] = datetime.strptime(last_at_str, "%Y-%m-%d %H:%M:%S")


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




def _is_duplicate(sound_id: int) -> bool:
    # 쿨다운 기간 내 동일 sound_id 알림이면 True 반환
    last_sent = alert_history.get(sound_id)
    if last_sent is None:
        return False
    return (datetime.now() - last_sent).total_seconds() < DUPLICATE_COOLDOWN_SECONDS


def _enqueue_alert(alert_data: dict):
    # 큐에 추가 후 우선순위 오름차순 정렬 (0=HIGH, 1=MEDIUM, 2=LOW)
    alert_queue.append(alert_data)
    alert_queue.sort(key=lambda x: PRIORITY_ORDER.get(x["priority"], 99))


def _dequeue_next_alert():
    # 큐 맨 앞(가장 높은 우선순위)을 current_alert로 교체
    global current_alert
    current_alert = alert_queue.pop(0) if alert_queue else None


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
    file: UploadFile = File(...),
    emoji: str = Form(default="🔔"),
    display_text: str = Form(default="Alert"),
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

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sound_id = save_registered_sound(
        sound_name=sound_name,
        priority=priority.value,
        emoji=emoji,
        display_text=display_text,
        filename=file.filename,
        content_type=file.content_type,
        file_size=len(audio_bytes),
        features=features,
        created_at=created_at,
    )

    registered_sound = {
        "sound_id": sound_id,
        "sound_name": sound_name,
        "priority": priority.value,
        "emoji": emoji,
        "display_text": display_text,
        "file_info": {
            "filename": file.filename,
            "content_type": file.content_type,
            "file_size": len(audio_bytes),
        },
        "features": features,
        "created_at": created_at,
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
        "min_frequency": event.min_frequency,
        "max_frequency": event.max_frequency,
        "volume": event.volume,
        "repeat_count": event.repeat_count,
        "duration": event.duration,
        "detected_results": detected_results,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    events.append(saved_event)

    if not detected_results:
        return {
            "detected": False,
            "results": []
        }

    now = datetime.now()

    for result in detected_results:
        sound_id = result["sound_id"]

        if _is_duplicate(sound_id):
            print(f"중복 알림 무시: {result['sound_name']} (쿨다운 {DUPLICATE_COOLDOWN_SECONDS}초)")
            continue

        alert_history[sound_id] = now
        save_alert(
            sound_id=sound_id,
            sound_name=result["sound_name"],
            sensor_id=event.sensor_id,
            location=event.location,
            priority=result["priority"],
            similarity=result["similarity"],
            detected_at=now.strftime("%Y-%m-%d %H:%M:%S"),
        )
        _enqueue_alert({
            "sound_id": sound_id,
            "sound_name": result["sound_name"],
            "priority": result["priority"],
            "emoji": result["emoji"],
            "display_text": result["display_text"],
            "band_response": result["band_response"]
        })

    if current_alert is None and alert_queue:
        _dequeue_next_alert()

    print("알림 감지됨:", saved_event)

    return {
        "detected": True,
        "results": detected_results
    }



@app.get("/alert")
def get_alert():
    global current_alert

    # 밴드가 폴링할 때 current_alert가 비어 있으면 큐에서 꺼냄
    if current_alert is None and alert_queue:
        _dequeue_next_alert()

    if current_alert:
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
    # alert_history와 큐를 우회하는 테스트 전용 엔드포인트
    global current_alert

    current_alert = {
        "sound_id": 0,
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
    # 현재 알림을 제거하고 다음 우선순위 알림으로 자동 전환
    _dequeue_next_alert()

    return {
        "status": "success",
        "message": "clear-success",
        "next_alert": current_alert,
        "queued_alerts": len(alert_queue)
    }


@app.get("/registered-sounds")
def get_registered_sounds():
    return {
        "count": len(registered_sounds),
        "registered_sounds": registered_sounds
    }


@app.get("/registered-sounds/{sound_id}")
def get_registered_sound(sound_id: int):
    sound = next((s for s in registered_sounds if s["sound_id"] == sound_id), None)
    if sound is None:
        return {"status": "fail", "message": f"sound_id {sound_id} not found"}
    return {"status": "success", "data": sound}


@app.delete("/registered-sounds/{sound_id}")
def delete_sound(sound_id: int):
    global registered_sounds
    sound = next((s for s in registered_sounds if s["sound_id"] == sound_id), None)
    if sound is None:
        return {"status": "fail", "message": f"sound_id {sound_id} not found"}
    delete_registered_sound(sound_id)
    registered_sounds = [s for s in registered_sounds if s["sound_id"] != sound_id]
    return {"status": "success", "message": f"sound_id {sound_id} deleted"}


@app.get("/events")
def get_events():
    return {
        "count": len(events),
        "events": events
    }


@app.get("/alert-history")
def get_alert_history():
    history = load_alert_history()
    return {
        "count": len(history),
        "alert_history": history
    }
