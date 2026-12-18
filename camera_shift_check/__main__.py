import argparse
import sys
from pathlib import Path

from .check import check
from .demo import demo


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Measure industrial camera station health against a reference target."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("check")
    run.add_argument("reference", type=Path)
    run.add_argument("capture", type=Path)
    run.add_argument("--policy", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    example = sub.add_parser("demo")
    example.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            for name, result in demo(args.out).items():
                print(f"{name}: {result['decision']} {', '.join(result['findings'])}")
            return 0
        result = check(args.reference, args.capture, args.policy, args.out)
        print(f"{result['decision']}: {', '.join(result['findings'])}")
        return 0 if result["decision"] == "PASS" else 1
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"camera-shift-check: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
