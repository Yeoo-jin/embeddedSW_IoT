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

# 📌API 명세

상세한 API 명세는 [docs/API_SPEC.md](docs/API_SPEC.md)를 참고하세요.
