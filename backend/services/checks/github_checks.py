from __future__ import annotations
from typing import List, Dict, Any
from datetime import datetime
import os
import json
import httpx
from loguru import logger


def _score(status: str) -> float:
    return {
        "pass": 90.0,
        "fail": 10.0,
        "warn": 50.0,
        "unknown": 0.0,
    }.get(status, 0.0)


def run(integration_config: str | None = None) -> List[Dict[str, Any]]:
    """Run basic GitHub checks using REST API if token is present.

    Checks:
    - Branch protection on main for listed repositories.
    Repos are taken from Integration.config JSON {"repos":["owner/repo", ...]} or env GITHUB_REPOS.
    """
    results: List[Dict[str, Any]] = []
    token = os.getenv("GITHUB_TOKEN", "").strip()
    integration_name = "GitHub"

    repos: List[str] = []
    if integration_config:
        try:
            data = json.loads(integration_config)
            if isinstance(data, dict):
                repos = list(data.get("repos", []))
        except Exception:
            pass
    if not repos and os.getenv("GITHUB_REPOS"):
        repos = [r.strip() for r in os.getenv("GITHUB_REPOS", "").split(",") if r.strip()]

    if not repos:
        # nothing to check
        results.append({
            "integration_name": integration_name,
            "check_key": "branch_protection",
            "status": "unknown",
            "details": "No repositories configured (set Integration.config or GITHUB_REPOS)",
            "score": _score("unknown"),
            "related_control_title": "Secure development and maintenance",
        })
        return results

    if not token:
        results.append({
            "integration_name": integration_name,
            "check_key": "branch_protection",
            "status": "unknown",
            "details": "GITHUB_TOKEN not set",
            "score": _score("unknown"),
            "related_control_title": "Secure development and maintenance",
        })
        return results

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    with httpx.Client(timeout=10.0) as client:
        for repo in repos:
            try:
                url = f"https://api.github.com/repos/{repo}/branches/main/protection"
                r = client.get(url, headers=headers)
                if r.status_code == 200:
                    status = "pass"
                    details = f"Branch protection configured for {repo}@main"
                elif r.status_code == 404:
                    status = "fail"
                    details = f"Branch protection missing for {repo}@main"
                else:
                    status = "warn"
                    details = f"Unexpected status {r.status_code} for {repo}: {r.text[:120]}"
            except Exception as e:
                status = "unknown"
                details = f"Error checking {repo}: {e}"
            results.append({
                "integration_name": integration_name,
                "check_key": f"branch_protection:{repo}",
                "status": status,
                "details": details,
                "score": _score(status),
                "related_control_title": "Secure development and maintenance",
            })
    return results
