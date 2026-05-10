# embeddedSW_IoT

## 📌브랜치 구조

- `sensor-dev`: 마이크 센서 개발 및 최종 실행 코드 업로드
- `band-dev`: 웨어러블 밴드 개발 및 최종 실행 코드 업로드
- `server-dev`: 서버 및 로직 개발

## 📌폴더 구조

- `docs/`: 일정표.pdf, PPT, 실험기록, API명세
- `server/`: 서버 및 로직 개발
- `README.md` : 프로젝트 설명 문서
- `requirements.txt` : 프로젝트 실행에 필요한 패키지 목록

## ⚠️ 주의사항

- main 브랜치에서 직접 작업하지 않습니다.
- 반드시 개인 브랜치에서 작업 후 Pull Request를 생성합니다.

## 📌Git 사용 규칙
1. 코드를 수정하거나 push하기 전에는 항상 main 브랜치로 이동 후 최신 main 내용을 먼저 받아옵니다.
```bash
git checkout main
git pull origin main
```
2. 작업은 개인 브랜치에서 진행합니다.
```bash
git checkout 개인 브랜치 이름(server-dev/band-dev/sensor-dev)
```
3. 내 작업 내용 저장
```bash  
git add .
git commit -m "작업 내용 요약"
```
4. 내 브랜치에 main의 최신 내용 합치기(충돌 해결 위함)
```bash
git pull origin main
```
5. 충돌 발생 시 수정 후 다시 add/commit
6. 내 브랜치를 서버에 올리기
```bash
git push origin 개인 브랜치 이름
```
7. GitHub 레포지토러 페이지에서 'Compare & pull request' 버튼 클릭

## 📌최초 1회 세팅
1. 레포지토리 clone 후 프로젝트 폴더 열기
```bash
git clone https://github.com/Yeeo-jin/embeddedSW_IoT.git
cd embeddedSW_IoT
```

2. 필요 패키지 설치
```bash
pip install -r requirements.txt
```

## 📌서버 실행 방법

### 1. 패키지 설치
```bash
pip install -r requirements.txt
```
### 2. 서버 폴더로 이동
```bash
cd server
```
### 3. 서버 실행
```bash
uvicorn main:app --reload
```
### 4. 접속 확인
#### 기본 서버 확인
```
http://127.0.0.1:8000
```
#### API 문서 확인
```
http://127.0.0.1:8000/docs
```

## 📌API 설명

### 1. 서버 상태 확인 API

서버가 정상 실행 중인지 확인하는 API입니다.

- Method: `GET`
- URL: `/health`

#### Response
```json
{
  "status": "ok",
  "message": "server is running"
}
```

---

### 2. 알림음 등록 API

알림음 파일과 우선순위를 서버에 등록하는 API입니다. 업로드된 파일에서 FFT 기반 특징값을 자동 추출합니다.

- Method: `POST`
- URL: `/register-sound-file`
- Content-Type: `multipart/form-data`

#### Request Body
| 필드 | 타입 | 설명 |
|------|------|------|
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

### 3. 등록된 알림음 조회 API

서버에 등록된 알림음 목록을 조회하는 API입니다.

- Method: `GET`
- URL: `/registered-sounds`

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

### 4. 이벤트 전송 API

센서가 감지한 소리 데이터를 서버로 전송합니다. 등록된 알림음과 비교하여 감지 여부와 밴드 응답을 반환합니다.

- Method: `POST`
- URL: `/event`

#### Request Body
```json
{
  "sensor_id": "sensor_01",
  "location": "거실",
  "peak_frequency": 6986.03,
  "volume": -28.61,
  "repeat_count": 5,
  "duration": 6.25
}
```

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

### 5. 이벤트 조회 API

서버에 저장된 이벤트 목록을 조회하는 API입니다.

- Method: `GET`
- URL: `/events`

#### Response
```json
{
  "count": 1,
  "events": [
    {
      "id": 1,
      "sensor_id": "sensor_01",
      "location": "거실",
      "peak_frequency": 6986.03,
      "volume": -28.61,
      "repeat_count": 5,
      "duration": 6.25,
      "detected_results": [],
      "created_at": "2026-05-10 21:00:00"
    }
  ]
}
```