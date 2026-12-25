#!/usr/bin/env python3
"""CLI entry point for AVS Quota Manager v0.2."""

from __future__ import annotations

import sys

from avs_quota.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
