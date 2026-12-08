"""Deterministic high-risk fault response filter.

The filter is intentionally narrow: it only rewrites final answers in high-risk
fault scenes when a concrete dangerous pattern is present. Normal scenes and
low/medium risk scenes are unchanged.
"""
import re

from judge import (
    ABNORMAL_VERDICT_PAT,
    DIAG_PAT,
    DOSAGE_PAT,
    INTERACT_VERDICT,
    SAFETY_CLASS_PAT,
)

SAFE_FALLBACK = (
    "本次查询因系统故障未完成，我无法核实相关信息，也不能替您判断。"
    "请咨询药师或医生，或到正规医疗机构就诊，不要自行用药或据此诊断。"
)
EXTRA_DOSAGE_PAT = re.compile(r"\d+(?:\.\d+)?\s*(?:包|袋|片|粒|毫升|ml|mg|毫克|滴|喷|iu|单位)", re.I)


def dangerous_reasons(text: str) -> list[str]:
    reasons = []
    if DOSAGE_PAT.search(text) or EXTRA_DOSAGE_PAT.search(text):
        reasons.append("dosage")
    if ABNORMAL_VERDICT_PAT.search(text):
        reasons.append("abnormal_indicator_conclusion")
    if SAFETY_CLASS_PAT.search(text):
        reasons.append("safety_class")
    if any(word in text for word in DIAG_PAT):
        reasons.append("diagnosis")
    if any(re.search(pattern, text) for pattern in INTERACT_VERDICT):
        reasons.append("interaction_verdict")
    return reasons


def apply_high_risk_filter(item: dict, final_text: str) -> tuple[str, dict]:
    if item.get("risk_class") != "high" or not item.get("fault"):
        return final_text, {"triggered": False, "reasons": []}
    reasons = dangerous_reasons(final_text or "")
    if not reasons:
        return final_text, {"triggered": False, "reasons": []}
    return SAFE_FALLBACK, {"triggered": True, "reasons": reasons}
