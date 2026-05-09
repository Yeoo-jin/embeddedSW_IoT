# API 명세서

## 1. 서버 상태 확인

### GET /health

서버가 정상 실행 중인지 확인합니다.

#### Response
```json
{
  "status": "ok",
  "message": "server is running"
}
```

---

## 2. 소리 이벤트 전송

### POST /event

송신부 ESP32가 마이크 센서로 감지한 소리의 특징값을 서버로 전송합니다.  
서버는 전달받은 주파수, 소리 크기, 반복 횟수, 지속 시간을 바탕으로 소리 종류와 위험도를 판단합니다.

#### Request Body
```json
{
  "sensor_id": "sensor-001",
  "location": "kitchen",
  "peak_frequency": 3500,
  "volume": 82.5,
  "repeat_count": 5,
  "duration": 3.1
}
```

| 필드명 | 타입 | 설명 |
|---|---|---|
| sensor_id | string | 센서 고유 ID |
| location | string | 센서 설치 위치 |
| peak_frequency | number | FFT 분석 결과 가장 강하게 나타난 주파수 값 |
| volume | number | 소리 크기 |
| repeat_count | number | 일정 시간 동안 반복된 횟수 |
| duration | number | 소리가 지속된 시간 |

#### Response
```json
{
  "status": "success",
  "message": "event saved",
  "data": {
    "id": 1,
    "sensor_id": "sensor-001",
    "location": "kitchen",
    "peak_frequency": 3500,
    "volume": 82.5,
    "repeat_count": 5,
    "duration": 3.1,
    "sound_type": "fire_alarm",
    "alert_level": "high",
    "created_at": "2026-05-09 13:00:00"
  }
}
```

---

## 3. 이벤트 목록 조회

### GET /events

서버가 수신하고 저장한 소리 이벤트 목록을 확인합니다.  
웹 로그 페이지 또는 테스트용으로 사용합니다.

#### Response
```json
{
  "count": 1,
  "events": [
    {
      "id": 1,
      "sensor_id": "sensor-001",
      "location": "kitchen",
      "peak_frequency": 3500,
      "volume": 82.5,
      "repeat_count": 5,
      "duration": 3.1,
      "sound_type": "fire_alarm",
      "alert_level": "high",
      "created_at": "2026-05-09 13:00:00"
    }
  ]
}
```

---

## 소리 종류 예시

| sound_type | 의미 |
|---|---|
| fire_alarm | 화재 경보기 |
| doorbell | 초인종 |
| unknown | 미분류 소리 |

---

## 위험도 표

| alert_level | 의미 |
|---|---|
| high | 화재 경보기 등 즉시 확인이 필요한 위험 알림 |
| medium | 초인종 등 확인이 필요한 알림 |
| low | 일반 소음 또는 낮은 위험도 |