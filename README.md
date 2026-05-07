# embeddedSW_IoT

## 📌브랜치 구조

- `sensor-dev`: 마이크 센서 개발 및 최종 실행 코드 업로드
- `band-dev`: 웨어러블 밴드 개발 및 최종 실행 코드 업로드
- `server-dev`: 서버 및 로직 개발

## 📌폴더 구조

- `docs/`: 일정표.pdf, PPT, 실험기록, API명세, git 사용법
- `server/`: 서버 및 로직 개발
- `README.md` : 프로젝트 설명 문서
- `requirements.txt` : 프로젝트 실행에 필요한 패키지 목록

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
```bash
http://127.0.0.1:8000
```
#### API 문서 확인
```bash
http://127.0.0.1:8000/docs
```
