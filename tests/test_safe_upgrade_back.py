"""Check 3 of test_safe_upgrade.py (what and why are written there): a power cut at 17 moments of upgrade --rollback; the program starts."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upgrade_lab import *
backs = cuts("back")
bad = [c[:4] for c in backs if c[3] not in (VERSION, "99.0")]
report("3 a power cut at every moment of a rollback: the program starts", not bad and any(c[2] == 9 for c in backs), bad or [c[:4] for c in backs])
print("\n".join(res))
