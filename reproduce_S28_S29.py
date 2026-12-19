"""Compatibility entry point for commands used before supplement renumbering."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("reproduce_S24_S36.py")), run_name="__main__")
