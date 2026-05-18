import io
import numpy as np
import librosa
from pydub import AudioSegment


def convert_to_wav(audio_bytes: bytes) -> io.BytesIO:
    audio_buffer = io.BytesIO(audio_bytes)
    audio = AudioSegment.from_file(audio_buffer)
    wav_buffer = io.BytesIO()
    audio.export(wav_buffer, format="wav")
    wav_buffer.seek(0)
    return wav_buffer


def extract_features_from_audio(audio_bytes: bytes):
    wav_buffer = convert_to_wav(audio_bytes)
    y, sr = librosa.load(wav_buffer, sr=None)

    fft = np.fft.rfft(y)
    fft_magnitude = np.abs(fft)
    frequencies = np.fft.rfftfreq(len(y), d=1.0 / sr)

    # spectral_centroid: 전체 스펙트럼의 무게중심 → peak_frequency보다 환경 변화에 강함
    spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))

    # 평균 이상 에너지를 가진 주파수 대역만 사용
    threshold = np.mean(fft_magnitude)
    active_frequencies = frequencies[fft_magnitude >= threshold]

    min_frequency = float(np.min(active_frequencies)) if len(active_frequencies) > 0 else 0.0
    max_frequency = float(np.max(active_frequencies)) if len(active_frequencies) > 0 else 0.0

    rms = float(np.sqrt(np.mean(y ** 2)))
    volume = float(20 * np.log10(rms + 1e-9))

    duration = float(librosa.get_duration(y=y, sr=sr))

    onsets = librosa.onset.onset_detect(y=y, sr=sr)
    repeat_count = int(len(onsets))

    features = {
        "spectral_centroid": round(spectral_centroid, 2),
        "min_frequency": round(min_frequency, 2),
        "max_frequency": round(max_frequency, 2),
        "volume": round(volume, 2),
        "repeat_count": repeat_count,
        "duration": round(duration, 2),
        "file_size": len(audio_bytes)
    }

    return features