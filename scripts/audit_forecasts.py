#!/usr/bin/env python3
"""Independently audit every forecast in a prospective ledger (read-only). Exit 1 on any failure."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stages.stage16.forecast_audit import audit_ledger  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--report", default=None)
    args = ap.parse_args(argv)
    verdict = audit_ledger(args.ledger)
    text = json.dumps(verdict, indent=2, sort_keys=True)
    print(text)
    if args.report:
        Path(args.report).write_text(text + "\n", encoding="utf-8")
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
