# embeddedSW_IoT

## 📌브랜치 구조

* `sensor-dev`: 마이크 센서 개발 및 최종 실행 코드 업로드
* `band-dev`: 웨어러블 밴드 개발 및 최종 실행 코드 업로드
* `server-dev`: 서버 및 로직 개발

---

## 📌폴더 구조

* `docs/`: 일정표.pdf, PPT, 실험기록, API명세
* `server/`: 서버 및 로직 개발
* `README.md` : 프로젝트 설명 문서
* `requirements.txt` : 프로젝트 실행에 필요한 패키지 목록

---

## ⚠️ 주의사항

* main 브랜치에서 직접 작업하지 않습니다.
* 반드시 개인 브랜치에서 작업 후 Pull Request를 생성합니다.

---

## 📌Git 사용 규칙

### 1. 최신 main 내용 먼저 받아오기

```bash
git checkout main
git pull origin main
```

### 2. 개인 브랜치로 이동

```bash
git checkout 개인 브랜치 이름(server-dev/band-dev/sensor-dev)
```

### 3. 작업 내용 저장

```bash
git add .
git commit -m "작업 내용 요약"
```

### 4. 최신 main 내용 다시 합치기

```bash
git pull origin main
```

### 5. 충돌 발생 시 수정 후 다시 add/commit

### 6. GitHub에 업로드

```bash
git push origin 개인 브랜치 이름
```

### 7. Pull Request 생성

GitHub 레포지토리 페이지에서 `Compare & pull request` 버튼 클릭

---

## 📌최초 1회 세팅

### 1. 레포지토리 clone

```bash
git clone https://github.com/Yeeo-jin/embeddedSW_IoT.git
cd embeddedSW_IoT
```

### 2. 필요 패키지 설치

```bash
pip install -r requirements.txt
```

> ⚠️ ffmpeg가 설치되어 있어야 합니다.
> [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html) 다운로드 후 PATH에 추가해주세요.

---

# 📌서버 실행 방법

## 1. 패키지 설치

```bash
pip install -r requirements.txt
```

## 2. 서버 폴더 이동

```bash
cd server
```

## 3. 서버 실행

```bash
uvicorn main:app --reload
```

## 4. ngrok 실행

```bash
ngrok http 8000
```

## 5. 접속 확인

### 기본 서버 확인

```text
http://127.0.0.1:8000
```

### API 문서 확인

```text
http://127.0.0.1:8000/docs
```

---

# 📌API 설명

# 1. 서버 상태 확인 API

서버가 정상 실행 중인지 확인하는 API입니다.

* Method: `GET`
* URL: `/health`

## Response

```json
{
  "status": "ok",
  "message": "server is running"
}
```

---

# 2. 알림음 등록 API

알림음 파일과 사용자 정의 메시지를 서버에 등록하는 API입니다.
업로드된 파일에서 Spectral Centroid 및 FFT 기반 특징값을 자동 추출하며,
사용자가 입력한 이모지와 텍스트는 스마트 밴드 UI에 그대로 표시됩니다.

* Method: `POST`
* URL: `/register-sound-file`
* Content-Type: `multipart/form-data`

## Request Body

| 필드           | 타입     | 설명                               |
| ------------ | ------ | -------------------------------- |
| sound_name   | string | 알림음 이름 (예: 화재, 초인종)              |
| priority     | string | 우선순위 (`HIGH` / `MEDIUM` / `LOW`) |
| emoji        | string | 스마트 밴드에 표시할 이모지 1개               |
| display_text | string | 스마트 밴드에 표시할 영어 문구 (20자 이하)       |
| file         | file   | 알림음 오디오 파일 (m4a, wav 등)          |

## Response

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
      "spectral_centroid": 3247.81,
      "min_frequency": 31.04,
      "max_frequency": 15975.46,
      "min_volume": -28.61,
      "min_repeat_count": 5,
      "min_duration": 6.25,
      "file_size": 61149
    },
    "created_at": "2026-05-14 15:00:00"
  }
}
```

---

# 3. 등록된 알림음 조회 API

서버에 등록된 알림음 목록을 조회하는 API입니다.

* Method: `GET`
* URL: `/registered-sounds`

## Response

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
        "spectral_centroid": 3247.81,
        "min_frequency": 31.04,
        "max_frequency": 15975.46,
        "min_volume": -28.61,
        "min_repeat_count": 5,
        "min_duration": 6.25,
        "file_size": 61149
      },
      "created_at": "2026-05-14 15:00:00"
    }
  ]
}
```

---

# 4. 이벤트 전송 API

센서가 감지한 소리 데이터를 서버로 전송합니다.
등록된 알림음과 비교하여 감지 여부를 판단합니다.
감지된 경우 스마트 밴드에 표시할 사용자 정의 메시지와 진동 패턴을 반환합니다.

* Method: `POST`
* URL: `/event`

## Request Body

```json
{
  "sensor_id": "sensor_01",
  "location": "거실",
  "spectral_centroid": 3247.81,
  "min_frequency": 31.04,
  "max_frequency": 15975.46,
  "volume": -28.61,
  "repeat_count": 5,
  "duration": 6.25
}
```

| 필드                | 타입      | 설명                               |
| ----------------- | ------- | -------------------------------- |
| sensor_id         | string  | 센서 고유 ID                         |
| location          | string  | 센서 설치 위치                         |
| spectral_centroid | number  | 스펙트럼 무게중심 주파수 (Hz) — peak보다 환경 변화에 강함 |
| min_frequency     | number  | 감지된 최소 주파수 (Hz)                  |
| max_frequency     | number  | 감지된 최대 주파수 (Hz)                  |
| volume            | number  | 소리 크기 (dB)                       |
| repeat_count      | integer | 소리 반복 횟수                         |
| duration          | number  | 소리 지속 시간 (초)                     |

## Response (감지된 경우)

```json
{
  "detected": true,
  "results": [
    {
      "detected": true,
      "sound_id": 1,
      "sound_name": "화재",
      "priority": "HIGH",
      "emoji": "🔥",
      "display_text": "Fire Alert",
      "similarity": 100,
      "band_response": {
        "vibration_pattern": "strong",
        "display_message": "🔥 Fire Alert",
        "display_color": "red"
      }
    }
  ]
}
```

## Response (감지 안 된 경우)

```json
{
  "detected": false,
  "results": []
}
```

---

# 5. 이벤트 조회 API

서버에 저장된 이벤트 목록을 조회하는 API입니다.

* Method: `GET`
* URL: `/events`

## Response

```json
{
  "count": 1,
  "events": [
    {
      "id": 1,
      "sensor_id": "sensor_01",
      "location": "거실",
      "spectral_centroid": 3247.81,
      "min_frequency": 31.04,
      "max_frequency": 15975.46,
      "volume": -28.61,
      "repeat_count": 5,
      "duration": 6.25,
      "detected_results": [],
      "created_at": "2026-05-14 15:00:00"
    }
  ]
}
```

---

# 6. 알림 확인 API

스마트 밴드가 1초마다 호출하여 현재 알림 상태를 확인하는 API입니다.

* Method: `GET`
* URL: `/alert`

## Response (알림 있는 경우)

```json
{
  "has_alert": true,
  "sound_name": "화재",
  "priority": "HIGH",
  "emoji": "🔥",
  "display_text": "Fire Alert",
  "band_response": {
    "vibration_pattern": "strong",
    "display_message": "🔥 Fire Alert",
    "display_color": "red"
  }
}
```

## Response (알림 없는 경우)

```json
{
  "has_alert": false,
  "sound_name": null,
  "priority": null,
  "emoji": null,
  "display_text": null,
  "band_response": null
}
```

---

# 7. 테스트 알림 발생 API

스마트 밴드 테스트용 더미 알림을 강제로 발생시키는 API입니다.

* Method: `POST`
* URL: `/test-alert`

## Response

```json
{
  "status": "success",
  "message": "test-success",
  "alert": {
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
}
```

---

# 8. 알림 초기화 API

현재 알림을 확인하고 초기화하는 API입니다.
대기 중인 알림이 있으면 다음 우선순위 알림으로 자동 전환됩니다.

* Method: `POST`
* URL: `/clear-alert`

## Response

```json
{
  "status": "success",
  "message": "clear-success",
  "queued_alerts": 1
}
```

| 필드             | 타입      | 설명                         |
| -------------- | ------- | -------------------------- |
| queued_alerts  | integer | 아직 대기 중인 알림 개수 (0이면 없음)    |

---

# 📌알림 중복 제거 및 우선순위 큐

## 중복 알림 제거

동일한 알림음이 **1분(60초) 이내에 반복 감지**되면 두 번째부터는 무시됩니다.

* 기준: `sound_id` 단위로 마지막 알림 발생 시각 기록
* 쿨다운 기간(60초) 이 지나면 다시 알림 발생 가능

## 우선순위 큐

여러 알림이 동시에 감지된 경우 `HIGH → MEDIUM → LOW` 순으로 대기열에 쌓이고, 스마트 밴드가 `/clear-alert`를 호출할 때마다 다음 우선순위 알림이 자동으로 전달됩니다.

```
감지: HIGH + LOW 동시 발생
  → /alert        : HIGH 반환
  → /clear-alert  : LOW 반환 (queued_alerts: 0)
  → /clear-alert  : 알림 없음
```

---

# 📌알림 우선순위별 밴드 반응 기준

| Priority | 사용 예시 | 진동 패턴 | 배경 색상 |
|---|---|---|---|
| HIGH | 화재 경보기, 비상 사이렌, 침입 경보 | 사용자가 알림을 확인(clear)하기 전까지 지속 진동 | Red |
| MEDIUM | 초인종, 전화벨, 세탁 종료 알림 | 3회 반복 진동 | Yellow |
| LOW | 일반 생활 알림, 단순 안내음 | 1회 짧은 진동 | Blue |

---

## HIGH
- 긴급 상황 알림
- 사용자가 즉시 인지해야 하는 위험 상황
- 밴드 화면 배경을 빨간색으로 표시
- clear-alert 호출 전까지 진동 유지

## MEDIUM
- 일반 중요 알림
- 사용자의 확인이 필요한 상황
- 밴드 화면 배경을 노란색으로 표시
- 중간 길이 진동 3회 반복

## LOW
- 단순 안내 및 생활 알림
- 긴급하지 않은 상황
- 밴드 화면 배경을 파란색으로 표시
- 짧은 진동 1회 출력
---

# 📌시연 흐름

1. 사용자가 알림음을 업로드
2. 사용자가 우선순위/이모지/메시지 입력
3. 서버가 Spectral Centroid 및 FFT 특징값 추출 후 저장
4. 센서가 실시간 소리 감지
5. 서버가 등록된 소리와 유사도 비교
6. 중복 알림 체크 (1분 이내 동일 알림이면 무시)
7. 감지된 알림을 우선순위 큐(HIGH → MEDIUM → LOW)에 추가
8. 스마트 밴드가 `/alert` 폴링 → 가장 높은 우선순위 알림 수신
9. 밴드 화면에 사용자 정의 메시지 표시, 우선순위에 따른 진동 패턴 출력
10. 사용자가 확인하면 `/clear-alert` 호출 → 다음 대기 알림으로 자동 전환
