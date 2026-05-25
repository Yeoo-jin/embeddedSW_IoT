import io
import numpy as np
import librosa
from pydub import AudioSegment

RATE = 48000


def convert_to_wav(audio_bytes: bytes) -> io.BytesIO:
    audio_buffer = io.BytesIO(audio_bytes)
    audio = AudioSegment.from_file(audio_buffer)

    wav_buffer = io.BytesIO()
    audio.export(wav_buffer, format="wav")
    wav_buffer.seek(0)

    return wav_buffer


def extract_features_from_audio(audio_bytes: bytes):
    wav_buffer = convert_to_wav(audio_bytes)

    y, sr = librosa.load(wav_buffer, sr=RATE, mono=True)

    y = y.astype(np.float32)
    y = y - np.mean(y)

    mfcc = librosa.feature.mfcc(
        y=y,
        sr=sr,
        n_mfcc=13,
    )

    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    rms = float(np.sqrt(np.mean(y**2)))
    volume = float(20 * np.log10(rms + 1e-9))
    duration = float(librosa.get_duration(y=y, sr=sr))

    return {
        "mfcc_mean": [round(float(x), 4) for x in mfcc_mean],
        "mfcc_std": [round(float(x), 4) for x in mfcc_std],
        "volume": round(volume, 2),
        "duration": round(duration, 2),
        "file_size": len(audio_bytes),
    }
