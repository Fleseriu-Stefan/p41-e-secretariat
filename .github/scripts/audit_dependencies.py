"""Use pip-audit to find advisories and GitHub to classify their severity."""

import json
import os
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

SEVERITY = {"unknown": 0, "low": 1, "medium": 2, "moderate": 2, "high": 3, "critical": 4}


def github_json(path):
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"https://api.github.com/advisories{path}", headers=headers)
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def advisory_severity(advisory):
    identifiers = {advisory["id"], *advisory.get("aliases", [])}
    severities = {"unknown"}
    for identifier in sorted(identifiers):
        if identifier.startswith("GHSA-"):
            try:
                severities.add(github_json(f"/{quote(identifier, safe='')}")["severity"])
            except HTTPError as error:
                if error.code != 404:
                    raise
        elif identifier.startswith("CVE-"):
            query = urlencode({"cve_id": identifier, "ecosystem": "pip"})
            severities.update(item["severity"] for item in github_json(f"?{query}"))
    return max(sorted(severities), key=SEVERITY.__getitem__)


def report_dependencies(dependencies):
    blocking = findings = 0
    for package in dependencies:
        if "skip_reason" in package:
            raise ValueError(f"pip-audit skipped {package['name']}: {package['skip_reason']}")
        for advisory in package["vulns"]:
            severity = advisory_severity(advisory)
            print(f"{severity.upper():8} {package['name']} {package['version']} {advisory['id']}")
            findings += 1
            blocking += severity in {"high", "critical"}
    print(f"pip-audit: {findings} findings across {len(dependencies)} packages, {blocking} high/critical.")
    return int(bool(blocking))


def main(requirements):
    audit = subprocess.run(
        [
            sys.executable, "-m", "pip_audit", "--requirement", requirements,
            "--format", "json", "--aliases", "on", "--progress-spinner", "off",
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    if audit.returncode not in {0, 1} or not audit.stdout:
        raise ValueError(f"pip-audit did not complete (exit {audit.returncode}).")
    return report_dependencies(json.loads(audit.stdout)["dependencies"])


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except (ValueError, KeyError, URLError) as error:
        sys.exit(f"Dependency audit could not complete: {error}")
