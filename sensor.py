import pyaudio
import numpy as np
import librosa
import requests
import time

NGROK_URL = "https://bullfrog-harmful-snaking.ngrok-free.dev"
EVENT_URL = f"{NGROK_URL}/event"
HEADERS = {"ngrok-skip-browser-warning": "true"}
SENSOR_ID = "sensor-00n"  //센서 이름대로 수정할 것

RESPEAKER_DEVICE_INDEX = 1

CHUNK = 2048
RATE = 16000

THRESHOLD = 3000
SILENCE_LIMIT = 8
MAX_RECORD_SECONDS = 4
SENSOR_COOLDOWN_SECONDS = 8
MIN_DURATION_SECONDS = 1.5


def get_rms(audio_data):
    return float(np.sqrt(np.mean(audio_data**2)))


def extract_features(frames):
    y = np.concatenate(frames).astype(np.float32) / 32768.0
    y = y - np.mean(y)

    mfcc = librosa.feature.mfcc(y=y, sr=RATE, n_mfcc=13)

    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    rms = float(np.sqrt(np.mean(y**2)))
    volume = float(20 * np.log10(rms + 1e-9))
    duration = round(len(y) / RATE, 2)

    return {
        "mfcc_mean": [round(float(x), 4) for x in mfcc_mean],
        "mfcc_std": [round(float(x), 4) for x in mfcc_std],
        "volume": round(volume, 2),
        "duration": duration,
    }


p = pyaudio.PyAudio()

stream = p.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=RATE,
    input=True,
    input_device_index=RESPEAKER_DEVICE_INDEX,
    frames_per_buffer=CHUNK,
)

print(f"ReSpeaker MFCC 감지 시작... (기준치 RMS: {THRESHOLD})")

try:
    while True:
        data = stream.read(CHUNK, exception_on_overflow=False)
        audio_data = np.frombuffer(data, dtype=np.int16).astype(float)
        rms = get_rms(audio_data)

        print(f"\rRMS: {rms:>8.1f}", end="")

        if rms <= THRESHOLD:
            continue

        print(f"\n소리 감지됨! (RMS: {rms:.1f}) 녹음 중...")

        frames = [audio_data]
        silence_count = 0
        start_time = time.time()

        while silence_count < SILENCE_LIMIT:
            if time.time() - start_time > MAX_RECORD_SECONDS:
                break

            data = stream.read(CHUNK, exception_on_overflow=False)
            chunk = np.frombuffer(data, dtype=np.int16).astype(float)
            frames.append(chunk)

            if get_rms(chunk) < THRESHOLD:
                silence_count += 1
            else:
                silence_count = 0

        features = extract_features(frames)

        if features["duration"] < MIN_DURATION_SECONDS:
            print(f"너무 짧은 소리라 무시: {features['duration']}초")
            continue

        print("추출 특징:", features)

        payload = {
            "sensor_id": SENSOR_ID,
            **features,
        }

        try:
            res = requests.post(
                EVENT_URL,
                json=payload,
                headers=HEADERS,
                timeout=10,
            )

            print("서버 응답 코드:", res.status_code)
            result = res.json()
            print("서버 JSON:", result)

            if result.get("duplicate"):
                print(result.get("message"))

            elif result.get("detected") and result.get("results"):
                for r in result["results"]:
                    print(f"알림 감지됨: {r['sound_name']}")
                    print(f"유사도: {r['similarity']}점")
                    print(f"밴드 표시: {r['band_response']['display_message']}")

            else:
                print("등록된 알림음 아님")

        except Exception as e:
            print("전송 실패:", e)

        time.sleep(SENSOR_COOLDOWN_SECONDS)

except KeyboardInterrupt:
    print("\n종료합니다.")

finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
