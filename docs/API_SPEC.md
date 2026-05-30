# API 명세서

## 1. 서버 상태 확인

### GET /health

서버가 정상 실행 중인지 확인합니다.

**Response:**
```json
{
  "status": "ok",
  "message": "server is running"
}
```

---

## 2. 센서 관리

### POST /sensors

센서 정보를 등록합니다.

**Request Body:**
```json
{
  "sensor_id": "sensor-001",
  "location": "거실"
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| sensor_id | string | 센서 고유 ID |
| location | string | 센서 설치 위치 |

**Response:**
```json
{
  "status": "success",
  "message": "sensor saved",
  "data": {
    "sensor_id": "sensor-001",
    "location": "거실",
    "connection_status": "registered",
    "updated_at": "2026-05-30 10:30:00"
  }
}
```

---

### GET /sensors

등록된 모든 센서 목록을 조회합니다.

**Response:**
```json
{
  "count": 1,
  "sensors": [
    {
      "sensor_id": "sensor-001",
      "location": "거실",
      "connection_status": "online",
      "last_seen": "2026-05-30 10:30:00"
    }
  ]
}
```

---

### DELETE /sensors/{sensor_id}

특정 센서를 삭제합니다.

**Response:**
```json
{
  "status": "success",
  "message": "sensor-001 센서가 삭제되었습니다."
}
```

---

## 3. 알림음 등록

### POST /register-sound-file

알림음 파일과 우선순위, 이모지, 메시지를 등록합니다.  
업로드된 파일에서 MFCC(Mel-Frequency Cepstral Coefficients) 특징값을 자동 추출하여 저장합니다.

**Content-Type:** `multipart/form-data`

**Request Body:**

| 필드 | 타입 | 설명 |
|---|---|---|
| sound_name | string | 알림음 이름 (예: 화재, 초인종) |
| priority | string | 우선순위 (`HIGH` / `MEDIUM` / `LOW`) |
| emoji | string | 스마트 밴드에 표시할 이모지 1개 |
| display_text | string | 스마트 밴드에 표시할 영어 문구 (20자 이하) |
| file | file | 알림음 오디오 파일 (m4a, wav 등) |

**Response:**
```json
{
  "status": "success",
  "data": {
    "sound_id": 1,
    "sound_name": "화재",
    "priority": "HIGH",
    "emoji": "🔥",
    "display_text": "Fire Alert",
    "file_info": {
      "filename": "fire.m4a",
      "content_type": "audio/x-m4a",
      "file_size": 61149
    },
    "features": {
      "mfcc_mean": [/* MFCC 평균값 */],
      "mfcc_std": [/* MFCC 표준편차 */]
    },
    "created_at": "2026-05-30 10:30:00"
  }
}
```

---

## 4. 등록된 알림음 조회

### GET /registered-sounds

서버에 등록된 모든 알림음 목록을 조회합니다.

**Response:**
```json
{
  "count": 1,
  "registered_sounds": [
    {
      "sound_id": 1,
      "sound_name": "화재",
      "priority": "HIGH",
      "emoji": "🔥",
      "display_text": "Fire Alert",
      "file_info": {
        "filename": "fire.m4a",
        "content_type": "audio/x-m4a",
        "file_size": 61149
      },
      "features": {
        "mfcc_mean": [/* MFCC 평균값 */],
        "mfcc_std": [/* MFCC 표준편차 */]
      },
      "created_at": "2026-05-30 10:30:00"
    }
  ]
}
```

---

### GET /registered-sounds/{sound_id}

특정 알림음의 상세 정보를 조회합니다.

**Response:**
```json
{
  "status": "success",
  "sound_id": 1,
  "sound_name": "화재",
  "priority": "HIGH",
  "emoji": "🔥",
  "display_text": "Fire Alert",
  "file_info": {
    "filename": "fire.m4a",
    "content_type": "audio/x-m4a",
    "file_size": 61149
  },
  "features": {
    "mfcc_mean": [/* MFCC 평균값 */],
    "mfcc_std": [/* MFCC 표준편차 */]
  },
  "created_at": "2026-05-30 10:30:00"
}
```

---

## 5. 소리 이벤트 전송

### POST /event

센서가 감지한 소리의 특징값을 서버로 전송합니다.  
서버는 등록된 알림음과 비교 분석하여 감지 여부와 음성 유사도를 반환합니다.

**Request Body:**
```json
{
  "sensor_id": "sensor-001",
  "location": "거실",
  "mfcc_mean": [/* MFCC 평균값 */],
  "mfcc_std": [/* MFCC 표준편차 */],
  "volume": -28.61,
  "duration": 6.25
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| sensor_id | string | 센서 고유 ID |
| location | string | 센서 설치 위치 (선택사항) |
| mfcc_mean | list | MFCC 특징값 평균 |
| mfcc_std | list | MFCC 특징값 표준편차 |
| volume | number | 소리 크기 (dB) |
| duration | number | 소리 지속 시간 (초) |

**Response (감지된 경우):**
```json
{
  "detected": true,
  "sensor_id": "sensor-001",
  "location": "거실",
  "results": [
    {
      "detected": true,
      "sound_id": 1,
      "sound_name": "화재",
      "priority": "HIGH",
      "emoji": "🔥",
      "display_text": "Fire Alert",
      "similarity": 95,
      "band_response": {
        "vibration_pattern": "strong",
        "display_message": "🔥 Fire Alert",
        "display_color": "red"
      }
    }
  ],
  "current_alert": { /* 현재 표시 중인 알림 */ },
  "pending_count": 0,
  "created_at": "2026-05-30 10:30:00"
}
```

**Response (감지 안 된 경우):**
```json
{
  "detected": false,
  "sensor_id": "sensor-001",
  "location": "거실",
  "results": [],
  "current_alert": null,
  "pending_count": 0,
  "created_at": "2026-05-30 10:30:00"
}
```

---

## 6. 현재 알림 상태 조회

### GET /alert

스마트 밴드가 주기적으로(약 1초 간격) 호출하여 현재 표시할 알림을 확인합니다.

**Response (알림 있는 경우):**
```json
{
  "has_alert": true,
  "sound_id": 1,
  "sound_name": "화재",
  "sensor_id": "sensor-001",
  "location": "거실",
  "priority": "HIGH",
  "emoji": "🔥",
  "display_text": "Fire Alert",
  "similarity": 95,
  "detected_at": "2026-05-30 10:30:00",
  "band_response": {
    "vibration_pattern": "strong",
    "display_message": "🔥 Fire Alert",
    "display_color": "red"
  },
  "pending_count": 0
}
```

**Response (알림 없는 경우):**
```json
{
  "has_alert": false,
  "sound_id": null,
  "sound_name": null,
  "sensor_id": null,
  "location": null,
  "priority": null,
  "emoji": null,
  "display_text": null,
  "similarity": null,
  "detected_at": null,
  "band_response": null,
  "pending_count": 0
}
```

---

## 7. 테스트 알림 발생

### POST /test-alert

스마트 밴드의 기능을 테스트하기 위해 강제로 알림을 발생시킵니다.

**Response:**
```json
{
  "status": "success",
  "message": "test-success",
  "alert": {
    "sound_id": 0,
    "sound_name": "test-alert",
    "sensor_id": "test-sensor",
    "location": "테스트 위치",
    "priority": "HIGH",
    "emoji": "🔥",
    "display_text": "Fire Alert",
    "similarity": 100,
    "detected_at": "2026-05-30 10:30:00",
    "band_response": {
      "vibration_pattern": "strong",
      "display_message": "🔥 Fire Alert",
      "display_color": "red"
    }
  }
}
```

---

## 8. 현재 알림 초기화

### POST /clear-alert

현재 표시 중인 알림을 확인하고 초기화합니다.  
대기 중인 알림이 있으면 다음 우선순위 알림으로 자동 전환됩니다.

**Response:**
```json
{
  "status": "success",
  "message": "clear-success",
  "cleared_alert": { /* 제거된 알림 정보 */ },
  "next_alert": { /* 다음 표시할 알림 (없으면 null) */ },
  "pending_count": 0
}
```

---

## 9. 모든 알림 초기화

### POST /clear-all-alerts

현재 알림과 대기 중인 모든 알림을 한 번에 초기화합니다.

**Response:**
```json
{
  "status": "success",
  "message": "all-alerts-cleared",
  "current_alert": null,
  "pending_count": 0
}
```

---

## 알림 우선순위 및 동작 원리

### 우선순위 시스템

서버는 감지된 모든 알림을 우선순위 큐로 관리합니다.

| 레벨 | 우선순위 | 사용 예시 | 진동 패턴 | 배경 색상 |
|---|---|---|---|---|
| 1 | HIGH | 화재 경보기, 비상 사이렌, 침입 감지 | 지속 진동 (확인 전까지) | Red |
| 2 | MEDIUM | 초인종, 전화벨, 세탁 종료 | 3회 반복 진동 | Yellow |
| 3 | LOW | 일반 생활 알림, 단순 안내음 | 1회 짧은 진동 | Blue |

### 중복 알림 제거

- 동일한 알림음이 **1분(60초) 이내에 반복 감지**되면 두 번째부터는 무시됩니다.
- 기준: `sound_id` 단위로 마지막 알림 발생 시각 기록
- 쿨다운 기간(60초)이 지나면 다시 알림 발생 가능

### 우선순위 큐 동작

여러 알림이 동시에 감지된 경우의 처리 흐름:

```
예시: HIGH 알림과 LOW 알림이 동시에 감지된 경우

1. HIGH 알림 감지 → current_alert = HIGH (스마트 밴드에 표시)
2. LOW 알림 감지 → pending_alerts 대기열에 추가 (우선순위 낮음)
3. 스마트 밴드가 /clear-alert 호출 → HIGH 알림 제거
4. LOW 알림이 current_alert로 승격 (스마트 밴드에 표시)
5. 다시 /clear-alert 호출 → LOW 알림 제거, 대기 알림 없음
```