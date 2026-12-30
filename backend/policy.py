"""Versioned operating points for live challenges only."""
from math import isfinite
from .config import THRESHOLD


def operating_points(report):
    points = report["candidates"]["xgb7"]["validation"]["points"]
    result = {}
    for name, source, expected in (
        ("security", "far5", 0.7984293699264526),
        ("balanced", "balanced", THRESHOLD),
    ):
        point = points[source]
        if point["threshold"] != expected or not all(
            0 <= point[k] <= 1 for k in ("far", "frr")
        ):
            raise RuntimeError("Inconsistent Phase 6 operating point")
        result[name] = dict(policy=name, policy_version="v1",
                            threshold=point["threshold"], far=point["far"], frr=point["frr"])
    if result["security"]["far"] > 0.05:
        raise RuntimeError("Security operating point exceeds validation target")
    return result


def decide(score, threshold):
    if not isfinite(score) or not 0 <= threshold <= 1:
        raise ValueError("Invalid decision inputs")
    return score >= threshold
