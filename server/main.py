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
alert_history = {}
DUPLICATE_COOLDOWN_SECONDS = 300


class Priority(str, Enum):
      HIGH = "HIGH"
      MEDIUM = "MEDIUM"
      LOW = "LOW"


class Event(BaseModel):
      sensor_id: str
      location: str
      peak_frequency: float
      min_frequency: float
      max_frequency: float
      volume: float
      repeat_count: int
      duration: float

def _is_duplicate(sound_id: int) -> bool:
      last_sent = alert_history.get(sound_id)
      if last_sent is None:
          return False
      return (datetime.now() - last_sent).total_seconds() < DUPLICATE_COOLDOWN_SECONDS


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
      file: UploadFile = File(...)
  ):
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

          top_result = max(detected_results, key=lambda x: x["similarity"])
          sound_id = top_result["sound_id"]

          if not _is_duplicate(sound_id):
              alert_history[sound_id] = datetime.now()
              current_alert = {
                  "has_alert": True,
                  "is_confirmed": False,
                  "sound_name": top_result["sound_name"],
                  "priority": top_result["priority"],
                  "band_response": top_result["band_response"]
              }
          else:
              print(f"중복 알림 무시: {top_result['sound_name']} (쿨다운 {DUPLICATE_COOLDOWN_SECONDS}초)")

          print("알림 감지됨:", saved_event)

          return {
              "detected": True,
              "results": detected_results
          }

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