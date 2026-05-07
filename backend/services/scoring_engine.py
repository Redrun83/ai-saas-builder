def calculate_control_status(score: float) -> str:
    if score >= 80:
        return "OK"
    if score >= 50:
        return "WARNING"
    return "FAIL"


def calculate_nis2_score(controls, evidence_by_control):
    results = []
    total_weight = 0.0
    weighted_score = 0.0

    for control in controls:
        evidence_items = evidence_by_control.get(control.id, [])

        if evidence_items:
            best_evidence_score = max(float(e.validation_score or 0.0) for e in evidence_items)
            confidence = max(float(e.confidence_score or 0.0) for e in evidence_items)
        else:
            best_evidence_score = 0.0
            confidence = 0.0

        weight = float(control.weight or 1.0)
        total_weight += weight
        weighted_score += best_evidence_score * weight

        results.append({
            "control_id": control.id,
            "title": control.title,
            "score": round(best_evidence_score, 2),
            "confidence": round(confidence, 2),
            "status": calculate_control_status(best_evidence_score),
            "evidence_count": len(evidence_items),
        })

    overall_score = round(weighted_score / total_weight, 2) if total_weight else 0.0

    return {
        "regulation": "NIS2",
        "overall_score": overall_score,
        "status": calculate_control_status(overall_score),
        "controls": results,
    }
