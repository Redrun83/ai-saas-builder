from __future__ import annotations
from typing import List, Dict, Any
from datetime import datetime
import os
from loguru import logger

def _score(status: str) -> float:
    return {
        "pass": 90.0,
        "fail": 10.0,
        "warn": 50.0,
        "unknown": 0.0,
    }.get(status, 0.0)


def run() -> List[Dict[str, Any]]:
    """Run basic AWS security posture checks using boto3 if credentials are present.

    Checks:
    - Root account MFA enabled (maps to Strong authentication)
    - Account password policy strength (maps to Access control)
    """
    results: List[Dict[str, Any]] = []
    integration_name = "AWS"
    try:
        import boto3  # type: ignore
        iam = boto3.client("iam")

        # 1) Root MFA enabled
        try:
            summary = iam.get_account_summary()["SummaryMap"]
            enabled = bool(summary.get("AccountMFAEnabled", 0))
            status = "pass" if enabled else "fail"
            details = f"Root MFA enabled={enabled} at {datetime.utcnow().isoformat()}Z"
        except Exception as e:
            logger.warning(f"AWS root MFA check error: {e}")
            status = "unknown"
            details = f"Unable to determine root MFA: {e}"
        results.append({
            "integration_name": integration_name,
            "check_key": "root_mfa",
            "status": status,
            "details": details,
            "score": _score(status),
            "related_control_title": "Strong authentication and secure communications",
        })

        # 2) Password policy
        try:
            pol = iam.get_account_password_policy()["PasswordPolicy"]
            ok = (
                pol.get("MinimumPasswordLength", 0) >= 14 and
                pol.get("RequireSymbols", False) and
                pol.get("RequireNumbers", False) and
                pol.get("RequireUppercaseCharacters", False) and
                pol.get("RequireLowercaseCharacters", False) and
                pol.get("PasswordReusePrevention", 0) >= 24 and
                pol.get("MaxPasswordAge", 365) <= 90
            )
            status = "pass" if ok else "fail"
            details = f"Password policy check: ok={ok}. Policy={{{k: pol.get(k) for k in ['MinimumPasswordLength','RequireSymbols','RequireNumbers','RequireUppercaseCharacters','RequireLowercaseCharacters','PasswordReusePrevention','MaxPasswordAge']}}}"
        except Exception as e:
            logger.warning(f"AWS password policy check error: {e}")
            status = "warn"
            details = f"No password policy set or unable to fetch: {e}"
        results.append({
            "integration_name": integration_name,
            "check_key": "password_policy",
            "status": status,
            "details": details,
            "score": _score(status),
            "related_control_title": "Access control and asset management",
        })

    except Exception as e:
        # boto3 missing or credentials not configured
        logger.info(f"AWS checks unavailable: {e}")
        results.append({
            "integration_name": integration_name,
            "check_key": "root_mfa",
            "status": "unknown",
            "details": "boto3 or credentials not configured",
            "score": _score("unknown"),
            "related_control_title": "Strong authentication and secure communications",
        })
        results.append({
            "integration_name": integration_name,
            "check_key": "password_policy",
            "status": "unknown",
            "details": "boto3 or credentials not configured",
            "score": _score("unknown"),
            "related_control_title": "Access control and asset management",
        })
    return results
