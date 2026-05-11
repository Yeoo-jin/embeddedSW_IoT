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

## 2. 알림음 등록

### POST /register-sound-file

알림음 파일과 우선순위를 서버에 등록합니다.  
업로드된 파일에서 FFT 기반 특징값(주파수, 음량, 반복 횟수, 지속 시간)을 자동 추출하여 저장합니다.

- Content-Type: `multipart/form-data`

#### Request Body

| 필드명 | 타입 | 설명 |
|---|---|---|
| sound_name | string | 알림음 이름 (예: 화재, 초인종) |
| priority | string | 우선순위 (`HIGH` / `MEDIUM` / `LOW`) |
| file | file | 알림음 오디오 파일 (m4a, wav 등) |

#### Response
```json
{
  "status": "success",
  "data": {
    "sound_id": 1,
    "sound_name": "화재",
    "priority": "HIGH",
    "file_info": {
      "filename": "fire.m4a",
      "content_type": "audio/x-m4a",
      "file_size": 61149
    },
    "features": {
      "peak_frequency": 6986.03,
      "min_frequency": 31.04,
      "max_frequency": 15975.46,
      "min_volume": -28.61,
      "min_repeat_count": 5,
      "min_duration": 6.25,
      "file_size": 61149
    },
    "created_at": "2026-05-10 20:55:05"
  }
}
```

---

## 3. 등록된 알림음 조회

### GET /registered-sounds

서버에 등록된 알림음 목록을 조회합니다.

#### Response
```json
{
  "count": 1,
  "registered_sounds": [
    {
      "sound_id": 1,
      "sound_name": "화재",
      "priority": "HIGH",
      "file_info": {
        "filename": "fire.m4a",
        "content_type": "audio/x-m4a",
        "file_size": 61149
      },
      "features": {
        "peak_frequency": 6986.03,
        "min_frequency": 31.04,
        "max_frequency": 15975.46,
        "min_volume": -28.61,
        "min_repeat_count": 5,
        "min_duration": 6.25,
        "file_size": 61149
      },
      "created_at": "2026-05-10 20:55:05"
    }
  ]
}
```

---

## 4. 소리 이벤트 전송

### POST /event

송신부 ESP32가 마이크 센서로 감지한 소리의 특징값을 서버로 전송합니다.  
서버는 등록된 알림음과 비교하여 감지 여부 및 밴드 응답 정보를 반환합니다.

#### Request Body
```json
{
  "sensor_id": "sensor-001",
  "location": "kitchen",
  "peak_frequency": 6986.03,
  "min_frequency": 31.04,
  "max_frequency": 15975.46,
  "volume": -28.61,
  "repeat_count": 5,
  "duration": 6.25
}
```

| 필드명 | 타입 | 설명 |
|---|---|---|
| sensor_id | string | 센서 고유 ID |
| location | string | 센서 설치 위치 |
| peak_frequency | number | FFT 분석 결과 가장 강하게 나타난 주파수 값 (Hz) |
| min_frequency | number | 감지된 최소 주파수 (Hz) |
| max_frequency | number | 감지된 최대 주파수 (Hz) |
| volume | number | 소리 크기 (dB) |
| repeat_count | integer | 일정 시간 동안 반복된 횟수 |
| duration | number | 소리가 지속된 시간 (초) |

#### Response (감지된 경우)
```json
{
  "detected": true,
  "results": [
    {
      "detected": true,
      "sound_id": 1,
      "sound_name": "화재",
      "priority": "HIGH",
      "similarity": 100,
      "band_response": {
        "vibration_pattern": "strong",
        "display_message": "긴급 알림",
        "display_color": "red"
      }
    }
  ]
}
```

#### Response (감지 안 된 경우)
```json
{
  "detected": false,
  "results": []
}
```

---

## 5. 이벤트 목록 조회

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
      "peak_frequency": 6986.03,
      "min_frequency": 31.04,
      "max_frequency": 15975.46,
      "volume": -28.61,
      "repeat_count": 5,
      "duration": 6.25,
      "detected_results": [
        {
          "detected": true,
          "sound_id": 1,
          "sound_name": "화재",
          "priority": "HIGH",
          "similarity": 100,
          "band_response": {
            "vibration_pattern": "strong",
            "display_message": "긴급 알림",
            "display_color": "red"
          }
        }
      ],
      "created_at": "2026-05-10 21:00:00"
    }
  ]
}
```

---

## 6. 알림 확인

### GET /alert

스마트 밴드가 1초마다 호출하여 현재 알림 상태를 확인합니다.

#### Response (알림 있는 경우)
```json
{
  "has_alert": true,
  "sound_name": "화재",
  "priority": "HIGH",
  "band_response": {
    "vibration_pattern": "strong",
    "display_message": "긴급 알림",
    "display_color": "red"
  }
}
```

#### Response (알림 없는 경우)
```json
{
  "has_alert": false,
  "sound_name": null,
  "priority": null,
  "band_response": null
}
```

---

## 7. 테스트 알림 발생

### POST /test-alert

스마트 밴드 테스트용 더미 알림을 강제로 발생시킵니다.  
실제 센서 없이 밴드 동작을 테스트할 때 사용합니다.

#### Response
```json
{
  "status": "success",
  "message": "테스트 알림이 설정되었습니다.",
  "alert": {
    "has_alert": true,
    "sound_name": "테스트 알림",
    "priority": "HIGH",
    "band_response": {
      "vibration_pattern": "strong",
      "display_message": "긴급 알림",
      "display_color": "red"
    }
  }
}
```

---

## 8. 알림 초기화

### POST /clear-alert

알림 확인 후 현재 알림 상태를 초기화합니다.  
알림이 계속 반복되지 않도록 밴드에서 알림 확인 후 호출합니다.

#### Response
```json
{
  "status": "success",
  "message": "알림이 초기화되었습니다."
}
```

---

## 우선순위(priority) 기준

| priority | 의미 | 진동 패턴 | 표시 색상 |
|---|---|---|---|
| HIGH | 화재 경보 등 즉시 확인이 필요한 긴급 알림 | 강하게 (strong) | 빨간색 (red) |
| MEDIUM | 초인종 등 확인이 필요한 알림 | 중간 (medium) | 노란색 (yellow) |
| LOW | 일반 알림 | 짧게 (short) | 파란색 (blue) |

---

## 유사도(similarity) 점수 기준

| 조건 | 배점 |
|---|---|
| 주파수 범위 일치 | 40점 |
| 음량 조건 충족 | 20점 |
| 반복 횟수 조건 충족 | 30점 |
| 지속 시간 조건 충족 | 10점 |

- 100점 만점 기준 **70점 이상**이면 해당 알림음으로 감지