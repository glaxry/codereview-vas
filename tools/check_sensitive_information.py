"""High-confidence repository secret and evaluation PII scan."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".pytest-tmp",
    ".ruff_cache",
    ".venv",
    "node_modules",
    "__pycache__",
}
SENSITIVE_SUFFIXES = {".key", ".p12", ".pem", ".pfx"}
EXCLUDED_NAMES = {".env"}
SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile("AK" + r"IA[0-9A-Z]{16}"),
    re.compile("-----BEGIN " + r"(?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(r"(?<![A-Za-z0-9])" + "sk-" + r"(?:proj-)?[A-Za-z0-9_-]{20,}"),
    re.compile("gh" + r"[pousr]_[A-Za-z0-9_]{30,}"),
    re.compile("xox" + r"[baprs]-[0-9A-Za-z-]{10,}"),
)
EVAL_PII_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?<![0-9])(?:\+?86[- ]?)?1[3-9][0-9]{9}(?![0-9])"),
    re.compile(
        r"(?<![0-9])[1-9][0-9]{5}(?:19|20)[0-9]{2}(?:0[1-9]|1[0-2])"
        r"(?:0[1-9]|[12][0-9]|3[01])[0-9]{3}[0-9Xx](?![0-9])"
    ),
)


def scan_repository(root: Path) -> tuple[str, ...]:
    failures: list[str] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root)
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        if path.name in EXCLUDED_NAMES:
            continue
        if path.suffix.lower() in SENSITIVE_SUFFIXES or (
            path.name.startswith(".env") and path.name != ".env.example"
        ):
            failures.append(f"sensitive file must not be committed: {relative.as_posix()}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue
        patterns = SECRET_PATTERNS
        if relative.parts and relative.parts[0] == "evals":
            patterns += EVAL_PII_PATTERNS
        for pattern in patterns:
            if pattern.search(text):
                failures.append(
                    f"sensitive content pattern {pattern.pattern!r}: {relative.as_posix()}"
                )
    return tuple(failures)


def main() -> int:
    failures = scan_repository(ROOT)
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
