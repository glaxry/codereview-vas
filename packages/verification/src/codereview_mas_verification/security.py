"""Bounded Phase 3 security primitives with redacted, auditable output."""

from __future__ import annotations

import hashlib
import re
import stat
import tarfile
import zipfile
from collections.abc import Mapping, Sequence
from enum import StrEnum
from pathlib import Path, PurePosixPath

from codereview_mas_contracts.base import NonEmptyText, ShortText, StrictModel
from pydantic import Field


class SecuritySeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityBoundaryViolation(ValueError):
    """Raised before an archive or symlink can escape its assigned root."""


class SecurityFinding(StrictModel):
    rule_id: ShortText
    severity: SecuritySeverity
    path: NonEmptyText
    summary: NonEmptyText


class SbomFile(StrictModel):
    path: NonEmptyText
    sha256: ShortText
    size_bytes: int = Field(ge=0)


class SbomDocument(StrictModel):
    format: str = Field(pattern=r"^SPDX-2\.3$")
    files: tuple[SbomFile, ...]


class OsvVulnerability(StrictModel):
    vulnerability_id: ShortText
    package: ShortText
    version: ShortText
    severity: SecuritySeverity


_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("secret.aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("secret.github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,255}\b")),
    (
        "secret.private_key",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ),
    (
        "secret.assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"]"
            r"[A-Za-z0-9_./+\-=]{16,}['\"]"
        ),
    ),
)


def _safe_target(root: Path, member_name: str) -> Path:
    normalized = PurePosixPath(member_name.replace("\\", "/"))
    if normalized.is_absolute() or ".." in normalized.parts:
        raise SecurityBoundaryViolation(f"unsafe archive member: {member_name!r}")
    target = (root / Path(*normalized.parts)).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        message = f"archive member escapes destination: {member_name!r}"
        raise SecurityBoundaryViolation(message) from exc
    return target


def safe_extract_zip(archive: Path, destination: Path) -> tuple[Path, ...]:
    """Extract regular ZIP files without following links or traversal paths."""

    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(archive) as handle:
        for member in handle.infolist():
            file_type = (member.external_attr >> 16) & 0o170000
            if file_type == stat.S_IFLNK:
                raise SecurityBoundaryViolation(f"ZIP symlink rejected: {member.filename!r}")
            target = _safe_target(destination, member.filename)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with handle.open(member) as source, target.open("wb") as output:
                while chunk := source.read(64 * 1024):
                    output.write(chunk)
            extracted.append(target)
    return tuple(extracted)


def safe_extract_tar(archive: Path, destination: Path) -> tuple[Path, ...]:
    """Extract only regular TAR files and directories inside destination."""

    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with tarfile.open(archive, mode="r:*") as handle:
        for member in handle.getmembers():
            target = _safe_target(destination, member.name)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                raise SecurityBoundaryViolation(f"non-regular TAR member rejected: {member.name!r}")
            source = handle.extractfile(member)
            if source is None:
                raise SecurityBoundaryViolation(f"unreadable TAR member: {member.name!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with source, target.open("wb") as output:
                while chunk := source.read(64 * 1024):
                    output.write(chunk)
            extracted.append(target)
    return tuple(extracted)


def reject_symlink_escape(root: Path) -> None:
    """Reject links whose resolved target is outside the assigned workspace."""

    resolved_root = root.resolve()
    for path in root.rglob("*"):
        if not path.is_symlink():
            continue
        try:
            path.resolve(strict=False).relative_to(resolved_root)
        except ValueError as exc:
            message = f"symlink escapes workspace: {path.relative_to(root)}"
            raise SecurityBoundaryViolation(message) from exc


def scan_secrets(
    root: Path,
    *,
    paths: Sequence[Path] | None = None,
    max_files: int = 2_048,
    max_bytes_per_file: int = 2 * 1024 * 1024,
) -> tuple[SecurityFinding, ...]:
    """Scan bounded text inputs and report rule/location only, never secret values."""

    findings: list[SecurityFinding] = []
    files_seen = 0
    candidates = paths if paths is not None else tuple(root.rglob("*"))
    for path in sorted(candidate for candidate in candidates if candidate.is_file()):
        resolved = path.resolve()
        if not resolved.is_relative_to(root.resolve()):
            raise SecurityBoundaryViolation(f"secret scan path escaped root: {path}")
        files_seen += 1
        if files_seen > max_files:
            break
        if path.stat().st_size > max_bytes_per_file:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        relative = resolved.relative_to(root.resolve()).as_posix()
        for rule_id, pattern in _SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(
                    SecurityFinding(
                        rule_id=rule_id,
                        severity=SecuritySeverity.HIGH,
                        path=relative,
                        summary="potential credential material detected; value redacted",
                    )
                )
    return tuple(findings)


def build_spdx_sbom(root: Path, *, max_files: int = 10_000) -> SbomDocument:
    """Build a bounded file-level SPDX inventory without embedding source text."""

    entries: list[SbomFile] = []
    for index, path in enumerate(
        sorted(candidate for candidate in root.rglob("*") if candidate.is_file()), start=1
    ):
        if index > max_files:
            raise ValueError(f"SBOM file budget exceeded: {max_files}")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            while chunk := handle.read(64 * 1024):
                digest.update(chunk)
        entries.append(
            SbomFile(
                path=path.relative_to(root).as_posix(),
                sha256=digest.hexdigest(),
                size_bytes=path.stat().st_size,
            )
        )
    return SbomDocument(format="SPDX-2.3", files=tuple(entries))


def normalize_osv_report(report: Mapping[str, object]) -> tuple[OsvVulnerability, ...]:
    """Normalize the documented OSV JSON output shape into deterministic findings."""

    normalized: list[OsvVulnerability] = []
    raw_results = report.get("results", ())
    if not isinstance(raw_results, Sequence) or isinstance(raw_results, (str, bytes)):
        raise ValueError("OSV results must be a sequence")
    for result in raw_results:
        if not isinstance(result, Mapping):
            raise ValueError("OSV result must be an object")
        source = result.get("source", {})
        if not isinstance(source, Mapping):
            source = {}
        package_name = str(source.get("path", "unknown-package"))
        packages = result.get("packages", ())
        if not isinstance(packages, Sequence) or isinstance(packages, (str, bytes)):
            continue
        for package in packages:
            if not isinstance(package, Mapping):
                continue
            package_info = package.get("package", {})
            if isinstance(package_info, Mapping):
                package_name = str(package_info.get("name", package_name))
                package_version = str(package_info.get("version", "unknown"))
            else:
                package_version = "unknown"
            vulnerabilities = package.get("vulnerabilities", ())
            if not isinstance(vulnerabilities, Sequence) or isinstance(
                vulnerabilities, (str, bytes)
            ):
                continue
            for vulnerability in vulnerabilities:
                if not isinstance(vulnerability, Mapping):
                    continue
                vulnerability_id = str(vulnerability.get("id", "OSV-UNKNOWN"))
                severity = _osv_severity(vulnerability)
                normalized.append(
                    OsvVulnerability(
                        vulnerability_id=vulnerability_id,
                        package=package_name,
                        version=package_version,
                        severity=severity,
                    )
                )
    return tuple(
        sorted(normalized, key=lambda item: (item.vulnerability_id, item.package, item.version))
    )


def _osv_severity(vulnerability: Mapping[str, object]) -> SecuritySeverity:
    database_specific = vulnerability.get("database_specific", {})
    if isinstance(database_specific, Mapping):
        raw = str(database_specific.get("severity", "")).lower()
        if raw in SecuritySeverity:
            return SecuritySeverity(raw)
    return SecuritySeverity.HIGH
