def calculate_similarity(saved_features: dict, current_event):
    score = 0
    max_score = 100

    # 1. spectral_centroid 비교 (30점)
    saved_centroid = saved_features.get("spectral_centroid", 0)
    centroid_diff = abs(saved_centroid - current_event.spectral_centroid)
    if centroid_diff <= 500:
        score += 30
    elif centroid_diff <= 1000:
        score += 15

    # 2. 주파수 범위 겹침 비율(IoU) 비교 (25점)
    if current_event.min_frequency == 0 and current_event.max_frequency == 0:
        max_score -= 25
    else:
        overlap_start = max(saved_features["min_frequency"], current_event.min_frequency)
        overlap_end = min(saved_features["max_frequency"], current_event.max_frequency)
        overlap = max(0.0, overlap_end - overlap_start)

        saved_range = saved_features["max_frequency"] - saved_features["min_frequency"]
        current_range = current_event.max_frequency - current_event.min_frequency
        union = saved_range + current_range - overlap

        overlap_ratio = overlap / union if union > 0 else 0.0

        if overlap_ratio >= 0.6:
            score += 25
        elif overlap_ratio >= 0.3:
            score += 10

    # 3. volume 차이 비교 (25점)
    volume_diff = abs(saved_features["volume"] - current_event.volume)
    if volume_diff <= 10:
        score += 25
    elif volume_diff <= 20:
        score += 10

    # 4. duration 비교 (10점)
    duration_diff = abs(saved_features["duration"] - current_event.duration)
    if duration_diff <= 1:
        score += 10
    elif duration_diff <= 2:
        score += 5

    # 5. repeat_count 비교 (10점) — 등록값의 0.5배~3배 범위
    saved_rc = saved_features.get("repeat_count", 0)
    rc_lower = max(1, int(saved_rc * 0.5))
    rc_upper = int(saved_rc * 3) + 2
    if rc_lower <= current_event.repeat_count <= rc_upper:
        score += 10

    return round(score / max_score * 100) if max_score > 0 else 0


def get_band_response(priority: str, emoji: str, display_text: str):
    # 우선순위별로 진동 강도와 화면 색상을 다르게 구성
    priority = priority.upper()

    if priority == "HIGH":
        return {
            "vibration_pattern": "strong",   # 사용자 확인 전까지 지속 진동
            "display_message": f"{emoji} {display_text}",
            "display_color": "red"
        }

    elif priority == "MEDIUM":
        return {
            "vibration_pattern": "medium",   # 중간 세기 3회 반복
            "display_message": f"{emoji} {display_text}",
            "display_color": "yellow"
        }

    else:  # LOW
        return {
            "vibration_pattern": "short",    # 짧은 진동 1회
            "display_message": f"{emoji} {display_text}",
            "display_color": "blue"
        }


def detect_registered_sound(registered_sounds: list, current_event):
    detected_results = []

    for saved_sound in registered_sounds:
        score = calculate_similarity(saved_sound["features"], current_event)

        # 70점 이상을 동일 소리로 판단 (실험 기반 임계값)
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
