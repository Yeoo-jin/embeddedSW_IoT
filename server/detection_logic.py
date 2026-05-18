def calculate_similarity(saved_features: dict, current_event):
    score = 0

    # 1. spectral_centroid 비교 (전체 스펙트럼 무게중심, peak보다 환경 변화에 강함)
    centroid_diff = abs(saved_features["spectral_centroid"] - current_event.spectral_centroid)

    if centroid_diff <= 500:
        score += 25
    elif centroid_diff <= 1000:
        score += 15

    # 2. 주파수 범위 겹침 비율(IoU) 비교 — 단순 포함 여부 대신 겹치는 정도를 측정
    overlap_start = max(saved_features["min_frequency"], current_event.min_frequency)
    overlap_end = min(saved_features["max_frequency"], current_event.max_frequency)
    overlap = max(0.0, overlap_end - overlap_start)

    saved_range = saved_features["max_frequency"] - saved_features["min_frequency"]
    current_range = current_event.max_frequency - current_event.min_frequency
    union = saved_range + current_range - overlap

    overlap_ratio = overlap / union if union > 0 else 0.0

    if overlap_ratio >= 0.6:
        score += 20
    elif overlap_ratio >= 0.3:
        score += 10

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
        score += 15
    elif duration_diff <= 2:
        score += 8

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