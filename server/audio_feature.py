import io
import numpy as np
import librosa
from pydub import AudioSegment


def convert_to_wav(audio_bytes: bytes) -> io.BytesIO:
    # librosa는 WAV 포맷을 기본으로 처리하므로 m4a, mp3 등을 먼저 변환
    audio_buffer = io.BytesIO(audio_bytes)
    audio = AudioSegment.from_file(audio_buffer)
    wav_buffer = io.BytesIO()
    audio.export(wav_buffer, format="wav")
    wav_buffer.seek(0)  # 읽기 위치를 처음으로 되돌림
    return wav_buffer


def extract_features_from_audio(audio_bytes: bytes):
    wav_buffer = convert_to_wav(audio_bytes)

    # sr=None: 원본 샘플링 레이트 유지 (librosa 기본값인 22050Hz로 리샘플링하지 않음)
    y, sr = librosa.load(wav_buffer, sr=16000)

    # FFT로 주파수 성분 분해
    fft = np.fft.rfft(y)
    fft_magnitude = np.abs(fft)
    frequencies = np.fft.rfftfreq(len(y), d=1.0 / sr)

    # spectral_centroid: 스펙트럼의 무게중심 주파수
    # peak_frequency 대비 환경 잡음에 강해 소리 식별 정확도가 높음
    spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))

    # 평균 이상 에너지를 가진 주파수 대역만 사용
    # 잡음 바닥(noise floor) 이하의 주파수를 min/max 계산에서 제외하기 위함
    threshold = np.mean(fft_magnitude)
    active_frequencies = frequencies[fft_magnitude >= threshold]

    min_frequency = float(np.min(active_frequencies)) if len(active_frequencies) > 0 else 0.0
    max_frequency = float(np.max(active_frequencies)) if len(active_frequencies) > 0 else 0.0

    # RMS 기반 dBFS 음량 계산 (1e-9: log(0) 방지용 오프셋)
    rms = float(np.sqrt(np.mean(y ** 2)))
    volume = float(20 * np.log10(rms + 1e-9))

    duration = float(librosa.get_duration(y=y, sr=sr))

    peak_idx = np.argmax(fft_magnitude)
    peak_frequency = float(frequencies[peak_idx])

    onsets = librosa.onset.onset_detect(y=y, sr=sr)
    repeat_count = int(len(onsets))

    features = {
        "spectral_centroid": round(spectral_centroid, 2),
        "peak_frequency": round(peak_frequency, 2),
        "min_frequency": round(min_frequency, 2),
        "max_frequency": round(max_frequency, 2),
        "volume": round(volume, 2),
        "duration": round(duration, 2),
        "repeat_count": repeat_count,
        "file_size": len(audio_bytes)
    }

    return features
