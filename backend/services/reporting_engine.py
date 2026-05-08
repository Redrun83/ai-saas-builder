from datetime import datetime


def generate_report(controls, evidence_by_control, score_result):
    title = f"# {score_result['regulation']} Readiness Report"
    lines = [title, "", f"Generated at: {datetime.utcnow().isoformat()} UTC", "", f"Overall score: {score_result['overall_score']}/100", f"Overall status: {score_result['status']}", "", "## Control Results", ""]
    for item in score_result["controls"]:
        evidence_items = evidence_by_control.get(item["control_id"], [])
        lines += [f"### {item['title']}", "", f"- Score: {item['score']}/100", f"- Status: {item['status']}", f"- Confidence: {item['confidence']}", f"- Evidence count: {item['evidence_count']}"]
        if evidence_items:
            lines.append("- Evidence:")
            for e in evidence_items:
                lines.append(f"  - {e.filename} | score={e.validation_score} | status={e.analysis_status}")
                if e.missing_requirements:
                    lines.append(f"    - Missing: {e.missing_requirements}")
                if e.remediation_recommendation:
                    lines.append(f"    - Recommendation: {e.remediation_recommendation}")
        else:
            lines.append("- Evidence: none uploaded")
            lines.append("- Recommendation: Upload policy, configuration export, screenshot, or report for this control.")
        lines.append("")
    return "\n".join(lines)