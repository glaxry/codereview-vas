"""Local/disposable-environment backup and restore CLI; no production defaults."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

from codereview_mas_operations import BackupComponent, BackupSource, create_backup, restore_backup


def _source(value: str) -> BackupSource:
    component_text, separator, path_text = value.partition("=")
    if not separator:
        raise argparse.ArgumentTypeError("source must use component=path")
    try:
        component = BackupComponent(component_text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"unknown backup component: {component_text}") from error
    return BackupSource(component=component, path=Path(path_text))


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    create = subparsers.add_parser("create")
    create.add_argument("--source", action="append", type=_source, required=True)
    create.add_argument("--archive", type=Path, required=True)
    create.add_argument("--captured-at", type=datetime.fromisoformat, required=True)
    restore = subparsers.add_parser("restore")
    restore.add_argument("--archive", type=Path, required=True)
    restore.add_argument("--destination", type=Path, required=True)
    restore.add_argument("--rto-seconds", type=int, required=True)
    args = parser.parse_args()
    if args.command == "create":
        sources = tuple(args.source)
        backup_result = create_backup(
            sources=sources,
            archive=args.archive,
            captured_at=args.captured_at,
            now=datetime.now(UTC),
        )
        print(backup_result.model_dump_json())
    else:
        recovery_result = restore_backup(
            archive=args.archive,
            destination=args.destination,
            rto_target_seconds=args.rto_seconds,
        )
        print(recovery_result.model_dump_json())
        if not recovery_result.rto_met:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
