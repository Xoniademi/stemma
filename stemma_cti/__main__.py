"""Read a claim on stdin and certify its independent provenance paths."""
import argparse
import json
import sys

from . import assess
from ._input import decode, require


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--at", type=int, required=True, help="UTC Unix seconds")
    p.add_argument("--remove", action="append", default=[], metavar="g:GROUP|r:REPORT")
    args = p.parse_args()
    try:
        data = sys.stdin.buffer.read(4194305)
        require(len(data) <= 4194304, "limit")
        result = assess(decode(data), args.at, args.remove)
    except (ValueError, RecursionError, OSError):
        print("Invalid history, withdrawal or resource limit", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["meets"] else 3


if __name__ == "__main__":
    sys.exit(main())
