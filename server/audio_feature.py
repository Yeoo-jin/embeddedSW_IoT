import io
import numpy as np
import librosa
from pydub import AudioSegment


def convert_to_wav(audio_bytes: bytes) -> io.BytesIO:
    # m4a / mp3 / 기타 포맷 → wav로 변환
    audio_buffer = io.BytesIO(audio_bytes)
    audio = AudioSegment.from_file(audio_buffer)  # 포맷 자동 감지
    wav_buffer = io.BytesIO()
    audio.export(wav_buffer, format="wav")
    wav_buffer.seek(0)
    return wav_buffer


def extract_features_from_audio(audio_bytes: bytes):
    # 1. wav로 변환 후 librosa로 로드
    wav_buffer = convert_to_wav(audio_bytes)
    y, sr = librosa.load(wav_buffer, sr=None)

    # 2. FFT로 주파수 분석
    fft = np.fft.rfft(y)
    fft_magnitude = np.abs(fft)
    frequencies = np.fft.rfftfreq(len(y), d=1.0 / sr)

    # 3. 피크 주파수 (가장 강한 주파수)
    peak_idx = np.argmax(fft_magnitude)
    peak_frequency = float(frequencies[peak_idx])

    # 4. 유효한 주파수 범위 (에너지가 평균 이상인 구간)
    threshold = np.mean(fft_magnitude)
    active_frequencies = frequencies[fft_magnitude >= threshold]
    min_frequency = float(np.min(active_frequencies)) if len(active_frequencies) > 0 else 0.0
    max_frequency = float(np.max(active_frequencies)) if len(active_frequencies) > 0 else 0.0

    # 5. 음량 (dBFS 기준 RMS)
    rms = float(np.sqrt(np.mean(y ** 2)))
    volume_db = float(20 * np.log10(rms + 1e-9))

    # 6. 지속 시간 (초)
    duration = float(librosa.get_duration(y=y, sr=sr))

    # 7. 반복 횟수 추정 (onset 기반)
    onsets = librosa.onset.onset_detect(y=y, sr=sr)
    repeat_count = int(len(onsets))

    features = {
        "peak_frequency": round(peak_frequency, 2),
        "min_frequency": round(min_frequency, 2),
        "max_frequency": round(max_frequency, 2),
        "min_volume": round(volume_db, 2),
        "min_repeat_count": repeat_count,
        "min_duration": round(duration, 2),
        "file_size": len(audio_bytes)
    }

    return features