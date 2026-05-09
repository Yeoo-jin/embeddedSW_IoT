# FastAPI 서버를 만들기 위한 라이브러리
from fastapi import FastAPI

# 클라이언트가 보내는 JSON 데이터 형식을 정의하기 위한 라이브러리
from pydantic import BaseModel

# 이벤트가 저장된 시간을 기록하기 위한 라이브러리
from datetime import datetime


# FastAPI 앱 객체 생성
# 이 app을 기준으로 API 주소(/health, /event, /events) 등록
app = FastAPI()


# 이벤트 데이터를 임시로 저장할 리스트
# 실제 DB X, 서버가 켜져 있는 동안만 저장됨
events = []


# 클라이언트가 /event API로 보낼 데이터 형식 정의
# 송신부 ESP32는 소리 종류가 아니라 소리의 특징값을 서버로 전송함
class Event(BaseModel):

    # 센서 고유 ID
    sensor_id: str

    # 센서 설치 위치
    location: str

    # FFT 분석 결과 가장 강하게 나타난 주파수 값
    peak_frequency: float

    # 소리 크기
    volume: float

    # 일정 시간 동안 소리가 반복된 횟수
    repeat_count: int

    # 소리가 지속된 시간
    duration: float


# 소리 특징값을 바탕으로 소리 종류와 위험도를 판단하는 함수
def classify_event(event: Event):

    # 화재경보기 예시 기준
    # 높은 주파수 + 큰 소리 + 반복 횟수 많음 + 비교적 긴 지속 시간
    if (
        event.peak_frequency >= 3000
        and event.volume >= 75
        and event.repeat_count >= 4
        and event.duration >= 2.0
    ):
        return "fire_alarm", "high"

    # 초인종 예시 기준
    # 중간 정도 주파수 + 적당한 소리 크기 + 짧은 반복
    elif (
        1000 <= event.peak_frequency < 3000
        and event.volume >= 50
        and 1 <= event.repeat_count <= 3
        and event.duration < 3.0
    ):
        return "doorbell", "medium"

    # 위 조건에 해당하지 않으면 미분류 소리로 처리
    else:
        return "unknown", "low"


# GET 방식의 /health API
# 서버가 정상적으로 실행 중인지 확인하는 용도
@app.get("/health")
def health_check():

    # 서버 상태를 JSON 형태로 반환
    return {
        "status": "ok",
        "message": "server is running"
    }


# POST 방식의 /event API
# Swagger 또는 송신부 ESP32에서 소리 특징값을 서버로 보낼 때 사용
@app.post("/event")
def create_event(event: Event):

    # 서버에서 소리 종류와 위험도 판단
    sound_type, alert_level = classify_event(event)

    # 클라이언트가 보낸 이벤트 데이터에 id, 분류 결과, 생성 시간을 추가해서 새 이벤트 생성
    new_event = {

        # 현재 저장된 이벤트 개수 + 1을 id로 사용
        "id": len(events) + 1,

        # 센서 ID 저장
        "sensor_id": event.sensor_id,

        # 센서 위치 저장
        "location": event.location,

        # 주파수 값 저장
        "peak_frequency": event.peak_frequency,

        # 볼륨 값 저장
        "volume": event.volume,

        # 반복 횟수 저장
        "repeat_count": event.repeat_count,

        # 지속 시간 저장
        "duration": event.duration,

        # 서버에서 판단한 소리 종류
        "sound_type": sound_type,

        # 서버에서 판단한 위험도
        "alert_level": alert_level,

        # 현재 시간을 문자열 형태로 저장
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    # 새 이벤트를 events 리스트에 저장
    events.append(new_event)

    # VS Code 터미널에 저장된 이벤트 로그 출력
    print("이벤트 저장됨:", new_event)

    # Swagger 화면에 저장 성공 결과 반환
    return {
        "status": "success",
        "message": "event saved",
        "data": new_event
    }


# GET 방식의 /events API
# 지금까지 저장된 이벤트 목록을 조회하는 용도
@app.get("/events")
def get_events():

    # 저장된 이벤트 개수와 전체 이벤트 목록 반환
    return {
        "count": len(events),
        "events": events
    }