# 등록된 알림음 특징값과 실시간 입력 소리 특징값을 비교하는 로직

def calculate_similarity(saved_features: dict, current_event):
    score = 0

    # 1. 주파수 범위 일치: 40점
    if saved_features["min_frequency"] <= current_event.peak_frequency <= saved_features["max_frequency"]:
        score += 40

    # 2. 소리 크기 조건: 20점
    if current_event.volume >= saved_features["min_volume"]:
        score += 20

    # 3. 반복 횟수 조건: 30점
    if current_event.repeat_count >= saved_features["min_repeat_count"]:
        score += 30

    # 4. 지속 시간 조건: 10점
    if current_event.duration >= saved_features["min_duration"]:
        score += 10

    return score


def get_band_response(priority: str):
    priority = priority.upper()

    if priority == "HIGH":
        return {
            "vibration_pattern": "strong",
            "display_message": "긴급 알림",
            "display_color": "red"
        }

    elif priority == "MEDIUM":
        return {
            "vibration_pattern": "medium",
            "display_message": "중요 알림",
            "display_color": "yellow"
        }

    else:
        return {
            "vibration_pattern": "short",
            "display_message": "일반 알림",
            "display_color": "blue"
        }


def detect_registered_sound(registered_sounds: list, current_event):
    detected_results = []

    for saved_sound in registered_sounds:
        score = calculate_similarity(saved_sound["features"], current_event)

        if score >= 70:
            band_response = get_band_response(saved_sound["priority"])

            result = {
                "detected": True,
                "sound_id": saved_sound["sound_id"],
                "sound_name": saved_sound["sound_name"],
                "priority": saved_sound["priority"],
                "similarity": score,
                "band_response": band_response
            }

            detected_results.append(result)

    return detected_results