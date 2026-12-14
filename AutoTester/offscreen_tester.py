"""
Program 1, OFF SCREEN (route 2): tests a project without touching your screen, mouse or keyboard.

Qt programs: their real windows are built and drawn, but never shown; clicks and typing go to the widgets through Qt.
Console programs: run as commands with their answers typed in, and what they print is read.
Each step runs in a process of its own, saves pictures, and the results are written into the project's to-do and testing
documents as Claude's own marks ([~] 🤖 ✅ / ~ / ❌ / ✍️); your own marks always win.

    OFFSCREEN_TEST.bat                    every step
    python offscreen_tester.py --list     the steps, and how many open to-do items have no test yet
    python offscreen_tester.py --only 82-1 82-4
    python offscreen_tester.py --live     the project's real data instead of a copy (the steps may change it)
Report: results\\report_offscreen.md, pictures in results\\pictures.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autotest_core

if __name__ == "__main__":
    autotest_core.main(Path(__file__).resolve(), onscreen=False)
