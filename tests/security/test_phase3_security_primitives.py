import io
import json
import os
import tarfile
import zipfile
from pathlib import Path

import pytest
from codereview_mas_verification.security import (
    SecurityBoundaryViolation,
    SecuritySeverity,
    build_spdx_sbom,
    normalize_osv_report,
    reject_symlink_escape,
    safe_extract_tar,
    safe_extract_zip,
    scan_secrets,
)


def test_zip_traversal_is_rejected_before_write(tmp_path: Path) -> None:
    archive = tmp_path / "attack.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("../../escaped.txt", "blocked")

    with pytest.raises(SecurityBoundaryViolation):
        safe_extract_zip(archive, tmp_path / "extract")
    assert not (tmp_path / "escaped.txt").exists()


def test_tar_symlink_and_traversal_are_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "attack.tar"
    with tarfile.open(archive, "w") as handle:
        member = tarfile.TarInfo("safe/link")
        member.type = tarfile.SYMTYPE
        member.linkname = "../../secret"
        handle.addfile(member)

    with pytest.raises(SecurityBoundaryViolation):
        safe_extract_tar(archive, tmp_path / "extract")


def test_regular_archive_content_is_extracted(tmp_path: Path) -> None:
    archive = tmp_path / "safe.tar"
    content = b"safe"
    with tarfile.open(archive, "w") as handle:
        member = tarfile.TarInfo("src/module.py")
        member.size = len(content)
        handle.addfile(member, io.BytesIO(content))

    extracted = safe_extract_tar(archive, tmp_path / "extract")
    assert [path.read_bytes() for path in extracted] == [content]


def test_symlink_escape_is_rejected_when_supported(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        os.symlink(outside, root / "escape", target_is_directory=True)
    except OSError:
        pytest.skip("host does not permit unprivileged symlink creation")

    with pytest.raises(SecurityBoundaryViolation):
        reject_symlink_escape(root)


def test_secret_scan_redacts_detected_value(tmp_path: Path) -> None:
    secret = "AKIA" + "1234567890ABCDEF"
    (tmp_path / "config.py").write_text(f"token = '{secret}'", encoding="utf-8")

    findings = scan_secrets(tmp_path)

    assert len(findings) == 1
    serialized = findings[0].model_dump_json()
    assert secret not in serialized
    assert findings[0].severity is SecuritySeverity.HIGH


def test_sbom_contains_hashes_but_not_source_content(tmp_path: Path) -> None:
    (tmp_path / "module.py").write_text("sensitive source", encoding="utf-8")

    sbom = build_spdx_sbom(tmp_path)

    serialized = sbom.model_dump_json()
    assert sbom.format == "SPDX-2.3"
    assert sbom.files[0].path == "module.py"
    assert "sensitive source" not in serialized


def test_osv_output_is_normalized_deterministically() -> None:
    report = json.loads(
        """{
          "results": [{
            "source": {"path": "uv.lock"},
            "packages": [{
              "package": {"name": "demo", "version": "1.0.0"},
              "vulnerabilities": [{
                "id": "OSV-2026-1",
                "database_specific": {"severity": "critical"}
              }]
            }]
          }]
        }"""
    )

    vulnerabilities = normalize_osv_report(report)

    assert len(vulnerabilities) == 1
    assert vulnerabilities[0].vulnerability_id == "OSV-2026-1"
    assert vulnerabilities[0].severity is SecuritySeverity.CRITICAL
