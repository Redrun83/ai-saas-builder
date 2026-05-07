from datetime import datetime


def generate_nis2_report(controls, evidence_by_control, score_result):
    lines = []

    lines.append("# NIS2 Readiness Report")
    lines.append("")
    lines.append(f"Generated at: {datetime.utcnow().isoformat()} UTC")
    lines.append("")
    lines.append(f"Overall score: {score_result['overall_score']}/100")
    lines.append(f"Overall status: {score_result['status']}")
    lines.append("")
    lines.append("## Control Results")
    lines.append("")

    for control_result in score_result["controls"]:
        control_id = control_result["control_id"]
        evidence_items = evidence_by_control.get(control_id, [])

        lines.append(f"### {control_result['title']}")
        lines.append("")
        lines.append(f"- Score: {control_result['score']}/100")
        lines.append(f"- Status: {control_result['status']}")
        lines.append(f"- Confidence: {control_result['confidence']}")
        lines.append(f"- Evidence count: {control_result['evidence_count']}")

        if evidence_items:
            lines.append("- Evidence:")
            for evidence in evidence_items:
                lines.append(f"  - {evidence.filename} | score={evidence.validation_score} | status={evidence.analysis_status}")
                if evidence.missing_requirements:
                    lines.append(f"    - Missing: {evidence.missing_requirements}")
                if evidence.remediation_recommendation:
                    lines.append(f"    - Recommendation: {evidence.remediation_recommendation}")
        else:
            lines.append("- Evidence: none uploaded")
            lines.append("- Recommendation: Upload policy, configuration export, screenshot, or report for this control.")

        lines.append("")

    return "\n".join(lines)
