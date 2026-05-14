def calculate_similarity(saved_features: dict, current_event):
    score = 0

    if saved_features["min_frequency"] <= current_event.peak_frequency <= saved_features["max_frequency"]:
        score += 40

    if current_event.volume >= saved_features["min_volume"]:
        score += 20

    if current_event.repeat_count >= saved_features["min_repeat_count"]:
        score += 30

    if current_event.duration >= saved_features["min_duration"]:
        score += 10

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