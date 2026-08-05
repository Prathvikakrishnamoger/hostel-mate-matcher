"""
Matching engine: hard constraints (filter) + weighted cosine similarity (rank)
+ explainable per-factor breakdown + friction-point flags.
"""
import numpy as np
from db import FACTORS, HARD_CONSTRAINTS

# Encoding maps for categorical text -> numeric 0/1
ENCODERS = {
    "sleep_schedule": {"Early Riser": 0.0, "Night Owl": 1.0},
    "food_habit": {"Vegetarian": 0.0, "Non-Vegetarian": 1.0},
    "cooks_at_home": {"No": 0.0, "Yes": 1.0},
    "study_style": {"Silent": 0.0, "Background Noise/Music": 1.0},
    "study_time": {"Early Studier": 0.0, "Night Studier": 1.0},
    "smoking": {"No": 0.0, "Yes": 1.0},
}

# Friendly labels for explainability output
FACTOR_LABELS = {
    "sleep_schedule": "Sleep schedule",
    "cleanliness": "Cleanliness",
    "food_habit": "Food habit",
    "cooks_at_home": "Cooking at home",
    "study_style": "Study style (noise)",
    "study_time": "Study time",
    "noise_tolerance": "Noise tolerance",
    "guest_frequency": "Guest frequency",
    "smoking": "Smoking",
}


def encode_factor(factor: str, profile: dict) -> float:
    val = profile[factor]
    if factor in ENCODERS:
        return ENCODERS[factor][val]
    if factor == "cleanliness":
        return (profile["cleanliness"] - 1) / 4.0       # 1-5 -> 0-1
    if factor == "noise_tolerance":
        return (profile["noise_tolerance"] - 1) / 4.0
    if factor == "guest_frequency":
        return (profile["guest_frequency"] - 1) / 4.0
    raise ValueError(f"Unknown factor {factor}")


def vectorize(profile: dict) -> np.ndarray:
    return np.array([encode_factor(f, profile) for f in FACTORS], dtype=float)


def passes_hard_constraints(a: dict, b: dict, require_same_block: bool = True,
                             require_same_budget: bool = True) -> tuple[bool, list]:
    """Returns (passes, reasons_failed)."""
    reasons = []
    if a["gender"] != b["gender"]:
        reasons.append("Different gender preference")
    if require_same_block and a["hostel_block"] != b["hostel_block"]:
        reasons.append("Different hostel block")
    if require_same_budget and a["budget_range"] != b["budget_range"]:
        reasons.append("Different budget range")
    return (len(reasons) == 0, reasons)


def mutual_weights(a: dict, b: dict) -> np.ndarray:
    """Average each student's self-reported importance (1-5) for each factor,
    then normalize to sum to 1 so it acts as a weight vector."""
    w = np.array([
        (a["weights"].get(f, 3) + b["weights"].get(f, 3)) / 2.0
        for f in FACTORS
    ], dtype=float)
    return w / w.sum()


def weighted_cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray, weights: np.ndarray) -> float:
    """Weighted cosine similarity: treat sqrt(weight) as a scaling factor on each
    dimension, then compute standard cosine similarity on the scaled vectors."""
    scale = np.sqrt(weights)
    a_scaled = vec_a * scale
    b_scaled = vec_b * scale
    denom = (np.linalg.norm(a_scaled) * np.linalg.norm(b_scaled))
    if denom == 0:
        return 1.0  # both vectors are all-zero -> treat as identical
    # Note: raw vectors can be 0 for a "0" encoded category, so similarity here
    # is defined as 1 - normalized weighted distance instead of dot-product cosine,
    # which behaves better when values legitimately sit at 0.
    dist = np.sqrt(np.sum(weights * (vec_a - vec_b) ** 2))
    max_dist = np.sqrt(np.sum(weights * 1.0 ** 2))  # worst case: all factors maximally different
    similarity = 1 - (dist / max_dist)
    return float(similarity)


def explain_match(a: dict, b: dict, weights: np.ndarray) -> dict:
    """Return per-factor agreement info + friction-point flags for the UI."""
    breakdown = []
    friction_points = []
    for i, f in enumerate(FACTORS):
        va, vb = encode_factor(f, a), encode_factor(f, b)
        diff = abs(va - vb)
        agree = diff <= 0.26  # within ~1 point on a 5-scale, or same category
        breakdown.append({
            "factor": FACTOR_LABELS[f],
            "a_value": a[f],
            "b_value": b[f],
            "agree": agree,
            "importance": round((a["weights"].get(f, 3) + b["weights"].get(f, 3)) / 2, 1),
        })
        if not agree and weights[i] > (1.0 / len(FACTORS)):  # above-average weight & mismatched
            friction_points.append(
                f"{FACTOR_LABELS[f]} differs ({a[f]} vs {b[f]}) and both marked it important — "
                f"worth a conversation before moving in."
            )
    return {"breakdown": breakdown, "friction_points": friction_points}


def find_matches(target: dict, candidates: list[dict], top_n: int = 5,
                  require_same_block: bool = True, require_same_budget: bool = True) -> list[dict]:
    """Main entry point: filter by hard constraints, rank by weighted similarity."""
    results = []
    vec_target = vectorize(target)
    for cand in candidates:
        if cand["id"] == target["id"]:
            continue
        ok, failed_reasons = passes_hard_constraints(
            target, cand, require_same_block, require_same_budget
        )
        if not ok:
            continue
        w = mutual_weights(target, cand)
        vec_cand = vectorize(cand)
        score = weighted_cosine_similarity(vec_target, vec_cand, w)
        explanation = explain_match(target, cand, w)
        results.append({
            "student": cand,
            "score": round(score * 100, 1),
            "breakdown": explanation["breakdown"],
            "friction_points": explanation["friction_points"],
        })
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]
