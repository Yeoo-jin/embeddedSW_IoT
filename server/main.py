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
    load_band_settings,
    save_band_settings,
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
band_settings = {
    "mode": "일반",
    "HIGH": 0,
    "MEDIUM": 3,
    "LOW": 1,
    "colors": {
        "HIGH": "#ff6b6b",
        "MEDIUM": "#ffb84d",
        "LOW": "#79b8ff",
    },
}

# 테스트할 때는 3초 추천, 시연 때 30~60초로 올려도 됨
DUPLICATE_COOLDOWN_SECONDS = 0

PRIORITY_LEVEL = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
}

# 밴드/프론트 표시 색상 기본값
# 감지 로직에는 영향을 주지 않고, 알림 응답에만 색상 정보를 추가함.
DEFAULT_PRIORITY_COLORS = {
    "HIGH": "#ff6b6b",
    "MEDIUM": "#ffb84d",
    "LOW": "#79b8ff",
}


def _normalize_hex_color(value: str, fallback: str) -> str:
    """프론트에서 넘어온 색상값을 #RRGGBB 형태로 정리한다."""
    if not isinstance(value, str):
        return fallback

    color = value.strip()
    if not color.startswith("#"):
        color = f"#{color}"

    if len(color) != 7:
        return fallback

    try:
        int(color[1:], 16)
    except ValueError:
        return fallback

    return color.lower()


def _hex_to_rgb(hex_color: str) -> list[int]:
    hex_color = _normalize_hex_color(hex_color, "#ffffff")
    return [
        int(hex_color[1:3], 16),
        int(hex_color[3:5], 16),
        int(hex_color[5:7], 16),
    ]


def _get_priority_color(priority: str):
    colors = band_settings.get("colors", {}) if isinstance(band_settings, dict) else {}
    fallback = DEFAULT_PRIORITY_COLORS.get(priority, "#ffffff")
    hex_color = _normalize_hex_color(colors.get(priority, fallback), fallback)

    # color/color_hex/rgb를 모두 내려서 프론트와 밴드 코드가 어떤 필드를 쓰든 맞게 함.
    return {
        "color": hex_color,
        "color_hex": hex_color,
        "display_color_hex": hex_color,
        "rgb": _hex_to_rgb(hex_color),
    }


@app.on_event("startup")
def startup():
    global registered_sounds, alert_history, band_settings

    init_db()
    registered_sounds = load_registered_sounds()
    band_settings = load_band_settings()
    if not isinstance(band_settings, dict):
        band_settings = {}
    band_settings.setdefault("mode", "일반")
    band_settings.setdefault("HIGH", 0)
    band_settings.setdefault("MEDIUM", 3)
    band_settings.setdefault("LOW", 1)
    band_settings.setdefault("colors", DEFAULT_PRIORITY_COLORS.copy())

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


class BandSettingsRequest(BaseModel):
    mode: str = "일반"
    high_count: int = 0
    medium_count: int = 3
    low_count: int = 1
    high_color: str = "#ff6b6b"
    medium_color: str = "#ffb84d"
    low_color: str = "#79b8ff"


def _limit_vibration_count(value: int) -> int:
    """
    -1 = 진동 없음
     0 = 계속 진동
     1~10 = 횟수 진동
    """
    if value < -1:
        return -1
    if value > 10:
        return 10
    return value


def _make_band_settings_by_mode(
    mode: str,
    high_count: int,
    medium_count: int,
    low_count: int,
    high_color: str,
    medium_color: str,
    low_color: str,
):
    """
    프론트 값이 꼬여도 서버에서 모드 정책을 최종 강제함.
    색상은 모드와 관계없이 사용자가 고른 값을 유지한다.
    """
    colors = {
        "HIGH": _normalize_hex_color(high_color, DEFAULT_PRIORITY_COLORS["HIGH"]),
        "MEDIUM": _normalize_hex_color(medium_color, DEFAULT_PRIORITY_COLORS["MEDIUM"]),
        "LOW": _normalize_hex_color(low_color, DEFAULT_PRIORITY_COLORS["LOW"]),
    }

    if mode == "외출":
        return {
            "mode": mode,
            "HIGH": -1,
            "MEDIUM": -1,
            "LOW": -1,
            "colors": colors,
        }

    if mode == "수면":
        return {
            "mode": mode,
            "HIGH": 0,
            "MEDIUM": -1,
            "LOW": -1,
            "colors": colors,
        }

    return {
        "mode": "일반",
        "HIGH": _limit_vibration_count(high_count),
        "MEDIUM": _limit_vibration_count(medium_count),
        "LOW": _limit_vibration_count(low_count),
        "colors": colors,
    }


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


@app.get("/band-settings")
def get_band_settings():
    return {
        "status": "success",
        "settings": band_settings,
    }


@app.post("/band-settings")
def update_band_settings(settings: BandSettingsRequest):
    global band_settings, current_alert, pending_alerts

    band_settings = _make_band_settings_by_mode(
        mode=settings.mode,
        high_count=settings.high_count,
        medium_count=settings.medium_count,
        low_count=settings.low_count,
        high_color=settings.high_color,
        medium_color=settings.medium_color,
        low_color=settings.low_color,
    )

    # 현재 떠 있는 알림에도 즉시 반영
    if current_alert:
        priority = current_alert["priority"]
        current_alert["band_response"]["vibration_count"] = band_settings.get(
            priority, 1
        )
        current_alert["band_response"]["mode"] = band_settings["mode"]
        priority_color = _get_priority_color(priority)
        current_alert.update(priority_color)
        current_alert["band_response"].update(priority_color)

    # 대기 알림에도 즉시 반영
    for alert in pending_alerts:
        priority = alert["priority"]
        alert["band_response"]["vibration_count"] = band_settings.get(priority, 1)
        alert["band_response"]["mode"] = band_settings["mode"]
        priority_color = _get_priority_color(priority)
        alert.update(priority_color)
        alert["band_response"].update(priority_color)

    return {
        "status": "success",
        "settings": band_settings,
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
    display_text: str = Form(default="Alert"),
):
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
    global current_alert

    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    # 1. sensor_id로 마이크 센서 위치 가져오기
    sensor = get_sensor_by_id(event.sensor_id)

    if sensor:
        location = sensor["location"]
        update_sensor_status(event.sensor_id, "online", now_str)
    else:
        location = event.location or "UNKNOWN"

    # 2. 등록된 소리와 현재 이벤트 비교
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

    # 3. 감지 실패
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

    # 4. 감지 성공
    for result in detected_results:
        sound_id = result["sound_id"]

        if _is_duplicate(sound_id):
            print(
                f"중복 알림 무시: {result['sound_name']} "
                f"(쿨다운 {DUPLICATE_COOLDOWN_SECONDS}초)"
            )
            continue

        # 감지 기록 저장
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

        # 5. 여기서 센서 location을 band_response에 붙임
        band_response = result["band_response"].copy()
        band_response["display_location"] = location
        band_response["vibration_count"] = band_settings.get(result["priority"], 1)
        band_response["mode"] = band_settings.get("mode", "일반")

        # 우선순위에 따른 표시 색상 추가
        # 프론트는 color_hex/rgb를, 밴드는 color 문자열을 쓰면 됨.
        priority_color = _get_priority_color(result["priority"])
        band_response.update(priority_color)

        new_alert = {
            "sound_id": sound_id,
            "sound_name": result["sound_name"],
            "sensor_id": event.sensor_id,
            "location": location,
            "priority": result["priority"],
            "display_text": result["display_text"],
            "similarity": result["similarity"],
            "color": priority_color["color"],
            "color_hex": priority_color["color_hex"],
            "display_color_hex": priority_color["display_color_hex"],
            "rgb": priority_color["rgb"],
            "band_response": band_response,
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
            "display_text": current_alert["display_text"],
            "similarity": current_alert.get("similarity"),
            "color": current_alert.get("color"),
            "color_hex": current_alert.get("color_hex"),
            "display_color_hex": current_alert.get("display_color_hex"),
            "rgb": current_alert.get("rgb"),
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
        "display_text": None,
        "similarity": None,
        "color": None,
        "color_hex": None,
        "display_color_hex": None,
        "rgb": None,
        "detected_at": None,
        "band_response": None,
        "pending_count": len(pending_alerts),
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
