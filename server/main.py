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
# Swagger에서 이 구조대로 JSON을 입력하게 됨
class Event(BaseModel):
    # 감지된 소리 종류
    sound_type: str

    # 위험도 수준
    risk_level: str

    # 이벤트 설명 메시지
    message: str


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
# Swagger 또는 외부 장치에서 이벤트 데이터를 서버로 보낼 때 사용
@app.post("/event")
def create_event(event: Event):
    # 클라이언트가 보낸 이벤트 데이터에 id와 생성 시간을 추가해서 새 이벤트 생성
    new_event = {
        # 현재 저장된 이벤트 개수 + 1을 id로 사용
        "id": len(events) + 1,

        # 클라이언트가 보낸 sound_type 값 저장
        "sound_type": event.sound_type,

        # 클라이언트가 보낸 risk_level 값 저장
        "risk_level": event.risk_level,

        # 클라이언트가 보낸 message 값 저장
        "message": event.message,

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