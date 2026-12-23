"""Checks 1 and 2 of test_safe_upgrade.py (what and why are written there): a power cut at 17 moments of an Upgrade; the program starts, and Upgrade again installs the whole version."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upgrade_lab import *
ups = cuts("up")
bad = [c[:4] for c in ups if c[3] not in (VERSION, "99.0") or c[5]]
report("1 a power cut at every moment of an Upgrade: the program starts", not bad and any(c[2] == 9 for c in ups), bad or [c[:4] for c in ups])
bad = [c for c in ups if c[2] == 9 and c[4] != ("99.0", [], 0)]
report("2 Upgrade again after each cut installs the whole version", not bad and any(c[4] for c in ups), bad)
print("\n".join(res))
