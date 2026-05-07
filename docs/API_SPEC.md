# API 명세서

## 1. 서버 상태 확인

### GET /

서버가 정상 실행 중인지 확인합니다.

#### Response
```json
{
  "message": "Server is running!"
}
```

## 2. 소리 이벤트 전송

### POST/event
송신부 ESP32가 마이크 센서로 감지한 소리 이벤트를 서버로 전송합니다.
서버는 전달받은 소리 종류, 센서 ID, 위치 정보를 바탕으로 위험도와 알림 방식을 판단합니다.

#### Request Body
```json
{
  "sensor_id": "sensor-001",
  "location": "kitchen",
  "sound_type": "fire_alarm",
  "volume": 82.5,
  "frequency": 3500,
  "detected": true,
  "timestamp": "2026-05-07T13:00:00"
}
```
| 필드명 | 타입 | 설명 |
|---|---|---|
| sensor_id | string | 센서 고유 ID |
| location | string | 센서 설치 위치 |
| sound_type | string | 감지된 소리 종류 |
| volume | number | 소리 크기 |
| frequency | number | 주요 주파수 값 |
| detected | boolean | 소리 감지 여부 |
| timestamp | string | 이벤트 발생 시간 |
#### Response
```json
{
  "status": "success",
  "message": "Event received",
  "alert_level": "high",
  "notify_target": "band"
}
```

## 3. 알림 상태 확인

### GET /events
서버가 수신한 소리 이벤트 목록을 확인합니다.
웹 로그 페이지 또는 테스트용으로 사용합니다.

#### Response
```json
[
  {
    "sensor_id": "sensor-001",
    "location": "kitchen",
    "sound_type": "fire_alarm",
    "alert_level": "high",
    "timestamp": "2026-05-07T13:00:00"
  }
]
```
## 소리 종류 예시
| sound_type | 의미 |
|---|---|
| fire_alarm | 화재 경보기 |
| gas_alarm | 가스 누출 알림 |
| doorbell | 초인종 |
| phone_ring | 전화벨 |
| washing_machine | 세탁기 종료음 |
| unknown | 미분류 소리 |

## 위험도 표
| alert_level | 의미 |
|---|---|
| high | 화재, 가스 누출 등 위험 알림 |
| medium | 초인종, 전화벨 등 확인 필요 알림 |
| low | 세탁기 종료음 등 생활 알림 |
