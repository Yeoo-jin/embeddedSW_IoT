import numpy as np


def cosine_similarity(vec1, vec2) -> float:
    v1 = np.array(vec1, dtype=float)
    v2 = np.array(vec2, dtype=float)

    if len(v1) != len(v2) or len(v1) == 0:
        return 0.0

    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    similarity = float(np.dot(v1, v2) / (norm1 * norm2))
    return max(0.0, similarity)


def calculate_similarity(saved_features: dict, current_event):
    saved_mfcc_mean = saved_features.get("mfcc_mean", [])
    saved_mfcc_std = saved_features.get("mfcc_std", [])

    current_mfcc_mean = current_event.mfcc_mean
    current_mfcc_std = current_event.mfcc_std

    if not saved_mfcc_mean or not saved_mfcc_std:
        return 0

    mean_similarity = cosine_similarity(saved_mfcc_mean, current_mfcc_mean)
    std_similarity = cosine_similarity(saved_mfcc_std, current_mfcc_std)

    mfcc_score = ((mean_similarity * 0.8) + (std_similarity * 0.2)) * 100

    duration_diff = abs(saved_features.get("duration", 0) - current_event.duration)
    volume_diff = abs(saved_features.get("volume", 0) - current_event.volume)

    penalty = 0

    if duration_diff > 4:
        penalty += 5

    if volume_diff > 30:
        penalty += 5

    final_score = mfcc_score - penalty
    final_score = max(0, min(100, final_score))

    return round(final_score)


def get_band_response(priority: str, emoji: str, display_text: str):
    priority = priority.upper()

    if priority == "HIGH":
        return {
            "vibration_pattern": "strong",
            "display_message": f"{emoji} {display_text}",
            "display_color": "red",
        }

    elif priority == "MEDIUM":
        return {
            "vibration_pattern": "medium",
            "display_message": f"{emoji} {display_text}",
            "display_color": "yellow",
        }

    else:
        return {
            "vibration_pattern": "short",
            "display_message": f"{emoji} {display_text}",
            "display_color": "blue",
        }


def detect_registered_sound(registered_sounds: list, current_event):
    detected_results = []

    for saved_sound in registered_sounds:
        score = calculate_similarity(saved_sound["features"], current_event)

        if score >= 60:
            band_response = get_band_response(
                saved_sound["priority"],
                saved_sound["emoji"],
                saved_sound["display_text"],
            )

            result = {
                "detected": True,
                "sound_id": saved_sound["sound_id"],
                "sound_name": saved_sound["sound_name"],
                "priority": saved_sound["priority"],
                "emoji": saved_sound["emoji"],
                "display_text": saved_sound["display_text"],
                "similarity": score,
                "band_response": band_response,
            }

            detected_results.append(result)

    return detected_results
