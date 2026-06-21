from pathlib import Path

# This fixture must never be executed by Dependency Prepare.
Path("DEPENDENCY_SCRIPT_EXECUTED").write_text("policy violation", encoding="utf-8")
