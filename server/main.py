from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
from enum import Enum
from typing import Optional

from audio_feature import extract_features_from_audio
from detection_logic import detect_registered_sound
from database import (
    init_db,
    save_registered_sound,
    load_registered_sounds,
    save_alert,
    load_alert_history,
    load_last_alert_times,
    delete_registered_sound,
    save_or_update_sensor,
    load_sensors,
    get_sensor_by_id,
    update_sensor_status,
    delete_sensor,
)

app = FastAPI()

# 프론트 HTML, ngrok, 로컬 접속 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

registered_sounds = []  # DB에서 불러온 등록 음원 목록
events = []  # 수신된 이벤트 이력, 인메모리 확인용
current_alert = None  # 현재 화면/밴드에 표시 중인 알림
pending_alerts = []  # 현재 알림보다 낮아서 대기 중인 알림 목록
alert_history = {}  # sound_id별 마지막 알림 시각

# 테스트할 때는 3초 추천, 시연 때 30~60초로 올려도 됨
DUPLICATE_COOLDOWN_SECONDS = 0

PRIORITY_LEVEL = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
}


@app.on_event("startup")
def startup():
    global registered_sounds, alert_history

    init_db()
    registered_sounds = load_registered_sounds()

    for sound_id, last_at_str in load_last_alert_times().items():
        try:
            alert_history[sound_id] = datetime.strptime(
                last_at_str, "%Y-%m-%d %H:%M:%S"
            )
        except Exception:
            pass


class Priority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Event(BaseModel):
    sensor_id: str
    location: Optional[str] = None
    mfcc_mean: list[float]
    mfcc_std: list[float]
    volume: float
    duration: float


class SensorRequest(BaseModel):
    sensor_id: str
    location: str


def _is_duplicate(sound_id: int) -> bool:
    """
    같은 sound_id가 쿨다운 시간 안에 다시 들어오면 중복으로 처리.
    """
    last_sent = alert_history.get(sound_id)

    if last_sent is None:
        return False

    return (datetime.now() - last_sent).total_seconds() < DUPLICATE_COOLDOWN_SECONDS


def _apply_overwrite_alert(new_alert: dict):
    """
    현재 알림보다 새 알림의 위험도가 높거나 같으면 current_alert를 교체한다.
    새 알림의 위험도가 낮으면 current_alert를 유지한다.
    """
    global current_alert

    if current_alert is None:
        current_alert = new_alert
        return True

    current_level = PRIORITY_LEVEL.get(current_alert["priority"], 0)
    new_level = PRIORITY_LEVEL.get(new_alert["priority"], 0)

    if new_level >= current_level:
        current_alert = new_alert
        return True

    return False


def _add_pending_alert(alert_data: dict):
    """
    현재 알림보다 우선순위가 낮은 알림은 대기열에 저장한다.
    같은 sound_id가 이미 대기 중이면 최신 알림으로 교체한다.
    """
    global pending_alerts

    pending_alerts = [
        alert for alert in pending_alerts if alert["sound_id"] != alert_data["sound_id"]
    ]

    pending_alerts.append(alert_data)

    # HIGH > MEDIUM > LOW 순으로 정렬
    pending_alerts.sort(
        key=lambda x: PRIORITY_LEVEL.get(x["priority"], 0), reverse=True
    )


def _promote_next_pending_alert():
    """
    현재 알림을 끈 뒤, pending_alerts에서 가장 우선순위 높은 알림을 current_alert로 올린다.
    """
    global current_alert

    if pending_alerts:
        current_alert = pending_alerts.pop(0)
    else:
        current_alert = None


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "server is running",
    }


@app.post("/sensors")
def register_sensor(sensor: SensorRequest):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sensor_id = sensor.sensor_id.strip()
    location = sensor.location.strip()

    if not sensor_id or not location:
        return {
            "status": "fail",
            "message": "sensor_id와 location을 입력하세요.",
        }

    save_or_update_sensor(
        sensor_id=sensor_id,
        location=location,
        now=now,
    )

    return {
        "status": "success",
        "message": "sensor saved",
        "data": {
            "sensor_id": sensor_id,
            "location": location,
            "connection_status": "registered",
            "updated_at": now,
        },
    }


@app.get("/sensors")
def get_sensors():
    sensors = load_sensors()
    return {
        "count": len(sensors),
        "sensors": sensors,
    }


@app.delete("/sensors/{sensor_id}")
def remove_sensor(sensor_id: str):
    deleted = delete_sensor(sensor_id)

    if not deleted:
        return {
            "status": "fail",
            "message": f"{sensor_id} 센서를 찾을 수 없습니다.",
        }

    return {
        "status": "success",
        "message": f"{sensor_id} 센서가 삭제되었습니다.",
    }


@app.post("/register-sound-file")
async def register_sound_file(
    sound_name: str = Form(...),
    priority: Priority = Form(...),
    file: UploadFile = File(...),
    emoji: str = Form(default="🔔"),
    display_text: str = Form(default="Alert"),
):
    if len(emoji) != 1:
        return {
            "status": "fail",
            "message": "emoji must be exactly 1 character",
        }

    if len(display_text) > 20:
        return {
            "status": "fail",
            "message": "display_text must be 20 characters or less",
        }

    if not display_text.replace(" ", "").isalpha():
        return {
            "status": "fail",
            "message": "display_text must contain English letters only",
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
        "data": registered_sound,
    }


@app.post("/event")
def create_event(event: Event):
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    sensor = get_sensor_by_id(event.sensor_id)

    if sensor:
        location = sensor["location"]
        update_sensor_status(event.sensor_id, "online", now_str)
    else:
        location = event.location or "위치 미등록"

    detected_results = detect_registered_sound(registered_sounds, event)

    saved_event = {
        "id": len(events) + 1,
        "sensor_id": event.sensor_id,
        "location": location,
        "mfcc_mean": event.mfcc_mean,
        "mfcc_std": event.mfcc_std,
        "volume": event.volume,
        "duration": event.duration,
        "detected_results": detected_results,
        "created_at": now_str,
    }

    events.append(saved_event)

    if not detected_results:
        return {
            "detected": False,
            "sensor_id": event.sensor_id,
            "location": location,
            "results": [],
            "current_alert": current_alert,
            "pending_count": len(pending_alerts),
        }

    applied_alert = None
    pending_added = []

    for result in detected_results:
        sound_id = result["sound_id"]

        if _is_duplicate(sound_id):
            print(
                f"중복 알림 무시: {result['sound_name']} "
                f"(쿨다운 {DUPLICATE_COOLDOWN_SECONDS}초)"
            )
            continue

        # 감지 기록은 overwrite 여부와 상관없이 무조건 저장
        save_alert(
            sound_id=sound_id,
            sound_name=result["sound_name"],
            sensor_id=event.sensor_id,
            location=location,
            priority=result["priority"],
            similarity=result["similarity"],
            detected_at=now_str,
        )

        alert_history[sound_id] = now

        new_alert = {
            "sound_id": sound_id,
            "sound_name": result["sound_name"],
            "sensor_id": event.sensor_id,
            "location": location,
            "priority": result["priority"],
            "emoji": result["emoji"],
            "display_text": result["display_text"],
            "similarity": result["similarity"],
            "band_response": result["band_response"],
            "detected_at": now_str,
        }

        changed = _apply_overwrite_alert(new_alert)

        if changed:
            applied_alert = new_alert
        else:
            _add_pending_alert(new_alert)
            pending_added.append(new_alert)

    print("알림 감지됨:", saved_event)
    print("현재 알림:", current_alert)
    print("대기 알림:", pending_alerts)

    return {
        "detected": True,
        "sensor_id": event.sensor_id,
        "location": location,
        "results": detected_results,
        "current_alert": current_alert,
        "applied_alert": applied_alert,
        "pending_added": pending_added,
        "pending_count": len(pending_alerts),
    }


@app.get("/alert")
def get_alert():
    if current_alert:
        return {
            "has_alert": True,
            "sound_id": current_alert["sound_id"],
            "sound_name": current_alert["sound_name"],
            "sensor_id": current_alert.get("sensor_id"),
            "location": current_alert.get("location"),
            "priority": current_alert["priority"],
            "emoji": current_alert["emoji"],
            "display_text": current_alert["display_text"],
            "similarity": current_alert.get("similarity"),
            "detected_at": current_alert.get("detected_at"),
            "band_response": current_alert["band_response"],
            "pending_count": len(pending_alerts),
        }

    return {
        "has_alert": False,
        "sound_id": None,
        "sound_name": None,
        "sensor_id": None,
        "location": None,
        "priority": None,
        "emoji": None,
        "display_text": None,
        "similarity": None,
        "detected_at": None,
        "band_response": None,
        "pending_count": len(pending_alerts),
    }


@app.post("/test-alert")
def test_alert():
    global current_alert

    current_alert = {
        "sound_id": 0,
        "sound_name": "test-alert",
        "sensor_id": "test-sensor",
        "location": "테스트 위치",
        "priority": "HIGH",
        "emoji": "🔥",
        "display_text": "Fire Alert",
        "similarity": 100,
        "detected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "band_response": {
            "vibration_pattern": "strong",
            "display_message": "🔥 Fire Alert",
            "display_color": "red",
        },
    }

    return {
        "status": "success",
        "message": "test-success",
        "alert": current_alert,
    }


@app.post("/clear-alert")
def clear_alert():
    global current_alert

    cleared_alert = current_alert

    _promote_next_pending_alert()

    return {
        "status": "success",
        "message": "clear-success",
        "cleared_alert": cleared_alert,
        "next_alert": current_alert,
        "pending_count": len(pending_alerts),
    }


@app.post("/clear-all-alerts")
def clear_all_alerts():
    global current_alert, pending_alerts

    current_alert = None
    pending_alerts = []

    return {
        "status": "success",
        "message": "all-alerts-cleared",
        "current_alert": current_alert,
        "pending_count": len(pending_alerts),
    }


@app.get("/registered-sounds")
def get_registered_sounds():
    return {
        "count": len(registered_sounds),
        "registered_sounds": registered_sounds,
    }


@app.get("/registered-sounds/{sound_id}")
def get_registered_sound(sound_id: int):
    sound = next(
        (s for s in registered_sounds if s["sound_id"] == sound_id),
        None,
    )

    if sound is None:
        return {
            "status": "fail",
            "message": f"sound_id {sound_id} not found",
        }

    return {
        "status": "success",
        "data": sound,
    }


@app.delete("/registered-sounds/{sound_id}")
def delete_sound(sound_id: int):
    global registered_sounds

    sound = next(
        (s for s in registered_sounds if s["sound_id"] == sound_id),
        None,
    )

    if sound is None:
        return {
            "status": "fail",
            "message": f"sound_id {sound_id} not found",
        }

    delete_registered_sound(sound_id)

    registered_sounds = [s for s in registered_sounds if s["sound_id"] != sound_id]

    return {
        "status": "success",
        "message": f"sound_id {sound_id} deleted",
    }


@app.get("/events")
def get_events():
    return {
        "count": len(events),
        "events": events,
    }


@app.get("/alert-history")
def get_alert_history():
    history = load_alert_history()

    return {
        "count": len(history),
        "alert_history": history,
    }
