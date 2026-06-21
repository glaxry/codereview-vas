"""Build, scan, sign and verify the Phase 1 sandbox image.

Generated evidence is deliberately written below ``.artifacts`` and must not
be committed. Release automation may pass ``--cosign-key`` to use a managed
signing identity. Without it, the command creates a one-run ephemeral key,
retains only its public key and proves local signature verification.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from tools.check_sandbox_baseline import DOCKERFILE, ROOT, validate_runtime, validate_static

DEFAULT_TAG = "codereview-mas-phase1-sandbox:attested"
DEFAULT_OUTPUT = ROOT / ".artifacts" / "sandbox" / "phase1"


def _tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(f"required supply-chain tool is not on PATH: {name}")
    return path


def _run(*args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        args,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "no diagnostic output"
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(args)}: {detail}")
    return result.stdout.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _version(tool: str) -> str:
    output = _run(tool, "version" if Path(tool).name in {"syft", "cosign"} else "--version")
    for line in output.splitlines():
        normalized = line.strip()
        if normalized.startswith(("Version:", "GitVersion:")):
            return normalized
    raise RuntimeError(f"could not parse version output from {tool}")


def _write_statement(
    output_dir: Path,
    *,
    image_tag: str,
    image_digest: str,
    sbom: Path,
    scan: Path,
    signature_mode: str,
) -> Path:
    statement = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "subject": {"image": image_tag, "digest": image_digest},
        "evidence": {
            "sbom": {"format": "spdx-json", "path": sbom.name, "sha256": _sha256(sbom)},
            "vulnerability_scan": {
                "policy": "no fixed HIGH or CRITICAL vulnerabilities",
                "path": scan.name,
                "sha256": _sha256(scan),
            },
        },
        "signature_mode": signature_mode,
        "tools": {
            "syft": _version(_tool("syft")),
            "trivy": _version(_tool("trivy")),
            "cosign": _version(_tool("cosign")),
        },
    }
    destination = output_dir / "attestation-statement.json"
    destination.write_text(json.dumps(statement, indent=2) + "\n", encoding="utf-8")
    return destination


def _sign_and_verify(
    statement: Path,
    output_dir: Path,
    cosign_key: Path | None,
) -> None:
    cosign = _tool("cosign")
    bundle = output_dir / "attestation-statement.sigstore.json"
    public_key = output_dir / "cosign.pub"
    env = dict(os.environ)

    if cosign_key is None:
        with tempfile.TemporaryDirectory(prefix="codereview-mas-cosign-") as temporary:
            prefix = Path(temporary) / "cosign"
            env["COSIGN_PASSWORD"] = secrets.token_urlsafe(32)
            _run(cosign, "generate-key-pair", "--output-key-prefix", str(prefix), env=env)
            shutil.copyfile(prefix.with_suffix(".pub"), public_key)
            _run(
                cosign,
                "sign-blob",
                "--yes",
                "--key",
                str(prefix.with_suffix(".key")),
                "--bundle",
                str(bundle),
                str(statement),
                env=env,
            )
    else:
        public_source = Path(f"{cosign_key}.pub")
        if not public_source.is_file():
            raise RuntimeError(f"Cosign public key is missing: {public_source}")
        shutil.copyfile(public_source, public_key)
        _run(
            cosign,
            "sign-blob",
            "--yes",
            "--key",
            str(cosign_key),
            "--bundle",
            str(bundle),
            str(statement),
            env=env,
        )

    _run(
        cosign,
        "verify-blob",
        "--insecure-ignore-tlog",
        "--bundle",
        str(bundle),
        "--key",
        str(public_key),
        str(statement),
    )


def generate(output_dir: Path, image_tag: str, cosign_key: Path | None) -> Path:
    validate_static()
    validate_runtime(require_rootless_engine=True)
    docker = _tool("docker")
    syft = _tool("syft")
    trivy = _tool("trivy")
    _tool("cosign")
    output_dir.mkdir(parents=True, exist_ok=True)

    _run(docker, "build", "--pull", "-f", str(DOCKERFILE), "-t", image_tag, str(ROOT))
    raw_inspect = _run(docker, "image", "inspect", image_tag)
    inspect = cast(list[dict[str, object]], json.loads(raw_inspect))
    image_digest = str(inspect[0]["Id"])
    if not image_digest.startswith("sha256:"):
        raise RuntimeError(f"Docker returned a non-canonical image digest: {image_digest}")

    sbom = output_dir / "sbom.spdx.json"
    scan = output_dir / "vulnerability-scan.json"
    _run(syft, f"docker:{image_tag}", "-o", f"spdx-json={sbom}")
    _run(
        trivy,
        "image",
        "--scanners",
        "vuln,secret",
        "--severity",
        "HIGH,CRITICAL",
        "--ignore-unfixed",
        "--exit-code",
        "1",
        "--format",
        "json",
        "--output",
        str(scan),
        image_tag,
    )

    signature_mode = "managed-key" if cosign_key else "ephemeral-local-key"
    statement = _write_statement(
        output_dir,
        image_tag=image_tag,
        image_digest=image_digest,
        sbom=sbom,
        scan=scan,
        signature_mode=signature_mode,
    )
    _sign_and_verify(statement, output_dir, cosign_key)
    print(f"sandbox supply-chain attestations: PASS ({output_dir})")
    return statement


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--image-tag", default=DEFAULT_TAG)
    parser.add_argument("--cosign-key", type=Path)
    args = parser.parse_args()
    try:
        generate(args.output_dir.resolve(), args.image_tag, args.cosign_key)
    except (AssertionError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"sandbox supply-chain attestations: FAIL: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
