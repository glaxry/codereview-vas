"""Regenerate the Python OpenAPI client in a temporary directory and detect drift."""

import filecmp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "apps" / "api" / "generated" / "python"


def _files(root: Path) -> tuple[Path, ...]:
    return tuple(sorted(path.relative_to(root) for path in root.rglob("*.py")))


def _format_generated(root: Path) -> None:
    ruff = shutil.which("ruff")
    if ruff is None:
        raise RuntimeError("ruff is required to normalize the generated Python client")
    subprocess.run(
        [ruff, "format", "--config", str(ROOT / "pyproject.toml"), str(root)],
        check=True,
        capture_output=True,
        text=True,
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "python"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "openapi_python_client",
                "generate",
                "--path",
                str(ROOT / "apps" / "api" / "openapi.json"),
                "--output-path",
                str(output),
                "--overwrite",
                "--meta",
                "none",
                "--config",
                str(ROOT / "tools" / "openapi-python-client-config.yaml"),
            ],
            check=True,
        )
        _format_generated(output)
        expected_files = _files(EXPECTED)
        actual_files = _files(output)
        if expected_files != actual_files:
            print("Python OpenAPI client file set drifted")
            return 1
        drift = [
            path
            for path in expected_files
            if not filecmp.cmp(EXPECTED / path, output / path, shallow=False)
        ]
        if drift:
            for path in drift:
                print(f"drift: {path}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
