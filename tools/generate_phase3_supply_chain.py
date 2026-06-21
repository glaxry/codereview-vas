"""Generate Phase 3 SBOM, vulnerability, OSV, secret and Cosign evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codereview_mas_verification.security import scan_secrets

IMAGE = "codereview-mas-verifier:phase3"
TRIVY = "aquasec/trivy@sha256:e2b22eac59c02003d8749f5b8d9bd073b62e30fefaef5b7c8371204e0a4b0c08"
OSV_SCANNER = (
    "ghcr.io/google/osv-scanner@"
    "sha256:bf249317dcf838cf9e47f370cfd4dd4178d875bba14e3ce74d299c5bf1b129a1"
)
COSIGN = (
    "gcr.io/projectsigstore/cosign@"
    "sha256:c77247c92f4dfea851c70555738226498393e34e2f9ca83cb959e51c230e4ad7"
)


def _run(argv: list[str], *, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(64 * 1024):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _rfc3339(value: str) -> datetime:
    normalized = re.sub(r"(\.\d{6})\d+(?=Z$)", r"\1", value).replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def require_current_trivy_db(metadata_path: Path, *, now: datetime) -> dict[str, object]:
    _require(metadata_path.is_file(), "Trivy DB metadata is unavailable")
    value = json.loads(metadata_path.read_text(encoding="utf-8"))
    _require(isinstance(value, dict), "Trivy DB metadata must be an object")
    next_update = value.get("NextUpdate")
    _require(isinstance(next_update, str), "Trivy DB metadata has no NextUpdate timestamp")
    _require(now < _rfc3339(next_update), "Trivy DB cache is expired; refresh before acceptance")
    return cast(dict[str, object], value)


def _fixed_vulnerabilities(report: object) -> tuple[str, ...]:
    if not isinstance(report, dict):
        return ()
    found: list[str] = []
    results = report.get("Results", ())
    if not isinstance(results, list):
        return ()
    for result in results:
        if not isinstance(result, dict):
            continue
        vulnerabilities = result.get("Vulnerabilities", ()) or ()
        if not isinstance(vulnerabilities, list):
            continue
        for vulnerability in vulnerabilities:
            if not isinstance(vulnerability, dict):
                continue
            if vulnerability.get("FixedVersion"):
                found.append(str(vulnerability.get("VulnerabilityID", "UNKNOWN")))
    return tuple(sorted(found))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path(".artifacts/phase3"))
    parser.add_argument(
        "--refresh-trivy-db",
        action="store_true",
        help="explicitly refresh the persistent Trivy DB before an offline scan",
    )
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)

    inspect = _run(["docker", "image", "inspect", IMAGE])
    _require(inspect.returncode == 0, "Phase 3 image has not been built")
    image = json.loads(inspect.stdout)[0]
    image_digest = str(image["Id"])

    sbom = _run(["docker", "sbom", IMAGE, "--format", "spdx-json"])
    _require(sbom.returncode == 0, f"SBOM generation failed: {sbom.stderr[-1000:]}")
    sbom_path = output / "phase3-image.spdx.json"
    sbom_path.write_text(sbom.stdout, encoding="utf-8")
    json.loads(sbom.stdout)

    trivy_cache = output / "trivy-cache"
    trivy_cache.mkdir(parents=True, exist_ok=True)
    cache_mount = f"{trivy_cache}:/cache"
    if args.refresh_trivy_db:
        refresh = _run(
            [
                "docker",
                "run",
                "--rm",
                "--volume",
                cache_mount,
                TRIVY,
                "image",
                "--cache-dir",
                "/cache",
                "--db-repository",
                "ghcr.io/aquasecurity/trivy-db:2",
                "--skip-version-check",
                "--download-db-only",
            ]
        )
        _require(refresh.returncode == 0, f"Trivy DB refresh failed: {refresh.stderr[-1000:]}")
    trivy_db = trivy_cache / "db" / "trivy.db"
    _require(
        trivy_db.is_file(),
        "Trivy DB cache unavailable; run once with --refresh-trivy-db, then rerun the Gate",
    )
    trivy_metadata = require_current_trivy_db(
        trivy_cache / "db" / "metadata.json", now=datetime.now(UTC)
    )
    trivy = _run(
        [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--volume=/var/run/docker.sock:/var/run/docker.sock",
            "--volume",
            cache_mount,
            TRIVY,
            "image",
            "--cache-dir",
            "/cache",
            "--scanners",
            "vuln",
            "--severity",
            "HIGH,CRITICAL",
            "--ignore-unfixed",
            "--skip-db-update",
            "--skip-version-check",
            "--offline-scan",
            "--format",
            "json",
            IMAGE,
        ]
    )
    _require(trivy.returncode == 0, f"Trivy execution failed: {trivy.stderr[-1000:]}")
    trivy_report = json.loads(trivy.stdout)
    trivy_path = output / "phase3-image.trivy.json"
    trivy_path.write_text(
        json.dumps(trivy_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    fixed_vulnerabilities = _fixed_vulnerabilities(trivy_report)

    repository = Path.cwd().resolve()
    osv = _run(
        [
            "docker",
            "run",
            "--rm",
            "--volume",
            f"{repository}:/src:ro",
            OSV_SCANNER,
            "scan",
            "source",
            "--lockfile",
            "/src/uv.lock",
            "--format",
            "json",
        ]
    )
    _require(osv.returncode in {0, 1}, f"OSV scanner failed: {osv.stderr[-1000:]}")
    osv_report = json.loads(osv.stdout)
    osv_path = output / "uv-lock.osv.json"
    osv_path.write_text(json.dumps(osv_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    tracked = _run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    _require(tracked.returncode == 0, "cannot enumerate tracked files for secret scan")
    tracked_paths = tuple(repository / item for item in tracked.stdout.split("\0") if item)
    secret_findings = scan_secrets(repository, paths=tracked_paths, max_files=20_000)
    secret_path = output / "repository-secrets.json"
    secret_path.write_text(
        json.dumps(
            [finding.model_dump(mode="json") for finding in secret_findings],
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    provenance = {
        "cosign_image": COSIGN,
        "image": IMAGE,
        "image_digest": image_digest,
        "osv_report_digest": _sha256(osv_path),
        "sbom_digest": _sha256(sbom_path),
        "secret_report_digest": _sha256(secret_path),
        "trivy_db_digest": _sha256(trivy_db),
        "trivy_db_next_update": trivy_metadata["NextUpdate"],
        "trivy_report_digest": _sha256(trivy_path),
    }
    provenance_path = output / "provenance.json"
    provenance_path.write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    mount = f"{output}:/work"
    password = secrets.token_urlsafe(32)
    environment = f"COSIGN_PASSWORD={password}"
    private_key = output / "phase3-local.key"
    try:
        keygen = _run(
            [
                "docker",
                "run",
                "--rm",
                "--env",
                environment,
                "--volume",
                mount,
                COSIGN,
                "generate-key-pair",
                "--output-key-prefix",
                "/work/phase3-local",
            ]
        )
        _require(
            keygen.returncode == 0,
            f"Cosign key generation failed: {keygen.stderr[-1000:]}",
        )
        sign = _run(
            [
                "docker",
                "run",
                "--rm",
                "--env",
                environment,
                "--volume",
                mount,
                COSIGN,
                "sign-blob",
                "--yes",
                "--key",
                "/work/phase3-local.key",
                "--output-signature",
                "/work/provenance.sig",
                "/work/provenance.json",
            ]
        )
        _require(sign.returncode == 0, f"Cosign signing failed: {sign.stderr[-1000:]}")
        verify = _run(
            [
                "docker",
                "run",
                "--rm",
                "--volume",
                mount,
                COSIGN,
                "verify-blob",
                "--key",
                "/work/phase3-local.pub",
                "--signature",
                "/work/provenance.sig",
                "/work/provenance.json",
            ]
        )
        _require(verify.returncode == 0, f"Cosign verification failed: {verify.stderr[-1000:]}")
    finally:
        private_key.unlink(missing_ok=True)

    summary = {
        "cosign_verified": True,
        "fixed_high_critical_vulnerabilities": fixed_vulnerabilities,
        "image_digest": image_digest,
        "osv_exit_code": osv.returncode,
        "secret_findings": len(secret_findings),
        "signature_identity": "local-ephemeral-acceptance-key",
        "trivy_db_digest": _sha256(trivy_db),
        "trivy_db_next_update": trivy_metadata["NextUpdate"],
    }
    (output / "supply-chain-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    _require(not fixed_vulnerabilities, "fixed High/Critical vulnerabilities detected")
    _require(not secret_findings, "secret findings detected")
    _require(osv.returncode == 0, "OSV vulnerabilities detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
