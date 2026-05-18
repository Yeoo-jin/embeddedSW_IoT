from fastapi import FastAPI, UploadFile, File, Form
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

from audio_feature import extract_features_from_audio
from detection_logic import detect_registered_sound

app = FastAPI()

# 서버 재시작 시 초기화되는 인메모리 상태 (DB 미사용)
registered_sounds = []  # 등록된 알림음 목록
events = []             # 수신된 센서 이벤트 이력
current_alert = None    # 현재 밴드에 표시 중인 알림
alert_queue = []        # 대기 중인 알림 목록 (HIGH → MEDIUM → LOW 정렬 유지)
alert_history = {}      # {sound_id: 마지막_알림_datetime} — 중복 제거용

PRIORITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
DUPLICATE_COOLDOWN_SECONDS = 60  # 같은 소리가 1분 이내 재감지되면 무시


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

    # 등록된 모든 소리와 유사도 비교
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
        now = datetime.now()

        for result in detected_results:
            sound_id = result["sound_id"]

            # 쿨다운 중인 알림은 큐에 추가하지 않음
            if _is_duplicate(sound_id):
                print(f"중복 알림 무시: {result['sound_name']} (쿨다운 {DUPLICATE_COOLDOWN_SECONDS}초)")
                continue

            alert_history[sound_id] = now  # 마지막 알림 시각 갱신
            _enqueue_alert({
                "sound_id": sound_id,
                "sound_name": result["sound_name"],
                "priority": result["priority"],
                "emoji": result["emoji"],
                "display_text": result["display_text"],
                "band_response": result["band_response"]
            })

        # 현재 표시 중인 알림이 없을 때만 즉시 dequeue
        if current_alert is None and alert_queue:
            _dequeue_next_alert()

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
        "has_next_alert": current_alert is not None,
        "queued_alerts": len(alert_queue)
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
