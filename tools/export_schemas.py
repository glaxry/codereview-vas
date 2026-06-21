"""Required Contracts-package schema export and drift entry point."""

import argparse

from .generate_contracts import ROOT, generate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failures = generate(check=args.check)
    if failures:
        for failure in failures:
            print(f"drift: {failure.relative_to(ROOT)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
