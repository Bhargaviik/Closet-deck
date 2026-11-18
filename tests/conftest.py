import sys
from pathlib import Path

# Let the tests import the files in src/ (config.py, consent.py).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
