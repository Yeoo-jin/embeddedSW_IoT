def calculate_similarity(saved_features: dict, current_event):
    score = 0

    # 1. peak_frequency 차이 비교
    peak_diff = abs(saved_features["peak_frequency"] - current_event.peak_frequency)

    if peak_diff <= 200:
        score += 35
    elif peak_diff <= 500:
        score += 20

    # 2. min~max frequency 범위 포함 여부
    if saved_features["min_frequency"] <= current_event.peak_frequency <= saved_features["max_frequency"]:
        score += 15

    # 3. volume 차이 비교
    volume_diff = abs(saved_features["volume"] - current_event.volume)

    if volume_diff <= 10:
        score += 20
    elif volume_diff <= 20:
        score += 10

    # 4. repeat_count 차이 비교
    repeat_diff = abs(saved_features["repeat_count"] - current_event.repeat_count)

    if repeat_diff <= 1:
        score += 20
    elif repeat_diff <= 2:
        score += 10

    # 5. duration 차이 비교
    duration_diff = abs(saved_features["duration"] - current_event.duration)

    if duration_diff <= 1:
        score += 10
    elif duration_diff <= 2:
        score += 5

    return score


def get_band_response(priority: str, emoji: str, display_text: str):
    priority = priority.upper()

    if priority == "HIGH":
        return {
            "vibration_pattern": "strong",
            "display_message": f"{emoji} {display_text}",
            "display_color": "red"
        }

    elif priority == "MEDIUM":
        return {
            "vibration_pattern": "medium",
            "display_message": f"{emoji} {display_text}",
            "display_color": "yellow"
        }

    else:
        return {
            "vibration_pattern": "short",
            "display_message": f"{emoji} {display_text}",
            "display_color": "blue"
        }


def detect_registered_sound(registered_sounds: list, current_event):
    detected_results = []

    for saved_sound in registered_sounds:
        score = calculate_similarity(saved_sound["features"], current_event)

        if score >= 70:
            band_response = get_band_response(
                saved_sound["priority"],
                saved_sound["emoji"],
                saved_sound["display_text"]
            )

            result = {
                "detected": True,
                "sound_id": saved_sound["sound_id"],
                "sound_name": saved_sound["sound_name"],
                "priority": saved_sound["priority"],
                "emoji": saved_sound["emoji"],
                "display_text": saved_sound["display_text"],
                "similarity": score,
                "band_response": band_response
            }

            detected_results.append(result)

    return detected_results