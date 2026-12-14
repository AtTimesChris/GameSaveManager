"""
Program 2, ON SCREEN (route 1): tests what needs the real screen, mouse and keyboard.

The same steps as the off-screen tester, but the windows are shown and the mouse and keyboard are really used through
Windows (clicks land where the screen shows the button; typing goes where the keyboard really is). Console programs open in
their own console window and get real key presses. Pictures are of the real screen.

LEAVE THE PC ALONE WHILE IT RUNS. Hold Esc to stop it at once.

    ONSCREEN_TEST.bat                     every step
    python onscreen_tester.py --only 74-1 802-3
Report: results\\report_onscreen.md, pictures in results\\pictures.
"""
import sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autotest_core

if __name__ == "__main__":
    if "--child" not in sys.argv and "--list" not in sys.argv:
        print("On-screen test: the mouse and keyboard will be used. Leave the PC alone; hold Esc to stop.")
        for n in (5, 4, 3, 2, 1):
            print(f"  starting in {n}…", flush=True); time.sleep(1)
    autotest_core.main(Path(__file__).resolve(), onscreen=True)
