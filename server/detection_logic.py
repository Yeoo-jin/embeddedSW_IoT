import numpy as np

# 기존 60은 너무 낮고, 지금처럼 다 90점대 뜨는 문제를 줄이기 위해 조금 올림
SIMILARITY_THRESHOLD = 64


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

    # cosine similarity는 -1~1까지 나올 수 있어서 0~1 범위로 제한
    return max(0.0, min(1.0, similarity))


def distance_similarity(vec1, vec2, scale=80) -> float:
    """
    두 벡터의 실제 값 차이를 반영하는 유사도.
    거리가 가까울수록 1에 가까워지고, 멀수록 0에 가까워진다.
    """
    v1 = np.array(vec1, dtype=float)
    v2 = np.array(vec2, dtype=float)

    if len(v1) != len(v2) or len(v1) == 0:
        return 0.0

    dist = np.linalg.norm(v1 - v2)

    score = 1 / (1 + dist / scale)

    return max(0.0, min(1.0, score))


def calculate_similarity(saved_features: dict, current_event):
    saved_mfcc_mean = saved_features.get("mfcc_mean", [])
    saved_mfcc_std = saved_features.get("mfcc_std", [])

    current_mfcc_mean = current_event.mfcc_mean
    current_mfcc_std = current_event.mfcc_std

    if not saved_mfcc_mean or not saved_mfcc_std:
        return 0

    # 1. 기존 코사인 유사도
    mean_cos = cosine_similarity(saved_mfcc_mean, current_mfcc_mean)
    std_cos = cosine_similarity(saved_mfcc_std, current_mfcc_std)

    # 2. 실제 MFCC 값 차이를 보는 거리 기반 유사도
    mean_dist = distance_similarity(
        saved_mfcc_mean,
        current_mfcc_mean,
        scale=120,
    )
    std_dist = distance_similarity(
        saved_mfcc_std,
        current_mfcc_std,
        scale=60,
    )

    # 기존에는 코사인만 봐서 화재/초인종/전화벨이 전부 90점대로 나옴
    # 그래서 실제 값 차이인 distance 점수를 더 크게 반영
    mfcc_score = (
        mean_cos * 0.10 + std_cos * 0.20 + mean_dist * 0.20 + std_dist * 0.50
    ) * 100

    duration_diff = abs(saved_features.get("duration", 0) - current_event.duration)
    volume_diff = abs(saved_features.get("volume", 0) - current_event.volume)

    penalty = 0

    # 등록 음원 길이와 실제 감지 길이가 너무 다르면 감점
    if duration_diff > 2:
        penalty += 5

    if duration_diff > 4:
        penalty += 10

    # 소리 크기 차이가 너무 커도 감점
    if volume_diff > 15:
        penalty += 5

    if volume_diff > 30:
        penalty += 10

    final_score = mfcc_score - penalty
    final_score = max(0, min(100, final_score))

    return round(final_score)


def get_band_response(priority: str, display_text: str):
    priority = priority.upper()

    if priority == "HIGH":
        return {
            "vibration_pattern": "strong",
            "display_message": display_text,
            "display_priority": priority,
            "display_color": "red",
        }

    elif priority == "MEDIUM":
        return {
            "vibration_pattern": "medium",
            "display_message": display_text,
            "display_priority": priority,
            "display_color": "yellow",
        }

    else:
        return {
            "vibration_pattern": "short",
            "display_message": display_text,
            "display_priority": priority,
            "display_color": "blue",
        }


def detect_registered_sound(registered_sounds: list, current_event):
    """
    등록된 여러 음원 중 similarity가 가장 높은 1개만 감지 결과로 반환한다.
    기준 점수 미만이면 감지 실패 처리한다.
    """

    best_result = None
    best_score = 0

    for saved_sound in registered_sounds:
        score = calculate_similarity(saved_sound["features"], current_event)

        print(f"[비교] {saved_sound['sound_name']} similarity = {score}")

        if score > best_score:
            band_response = get_band_response(
                saved_sound["priority"],
                saved_sound["display_text"],
            )

            best_score = score
            best_result = {
                "detected": True,
                "sound_id": saved_sound["sound_id"],
                "sound_name": saved_sound["sound_name"],
                "priority": saved_sound["priority"],
                "display_text": saved_sound["display_text"],
                "similarity": score,
                "band_response": band_response,
            }

    # 가장 높은 점수도 기준치 미만이면 감지 안 된 것으로 처리
    if best_result is None or best_score < SIMILARITY_THRESHOLD:
        print(f"[감지 실패] best_score = {best_score}")
        return []

    print(f"[최종 감지] {best_result['sound_name']} similarity = {best_score}")

    return [best_result]
