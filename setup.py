#!/usr/bin/env python3
"""Entrypoint for the rn-template modular setup orchestrator (`orchestrator/`).

Usage:
    python3 setup.py                       # interactive wizard / 11-category menu
    python3 setup.py --status --json       # read-only project status as JSON
    python3 setup.py --schema              # JSON schema for --config files
    python3 setup.py --dry-run             # preview changes without modifying files
    python3 setup.py --help                # list all flags

All logic lives in focused modules under `orchestrator/`. See `orchestrator/README.md`.
"""

from orchestrator.cli import main

if __name__ == "__main__":
    main()
