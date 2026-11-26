import sys
from pathlib import Path

# Let the tests import the files in src/ (config.py, consent.py, analytics.py)
# and tools/ (utm_builder.py).
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import pytest

import config


@pytest.fixture(autouse=True)
def ignore_local_secrets(monkeypatch):
    """Make every test ignore .streamlit/secrets.toml.

    Why: config.py reads a switch from the environment first and then from the
    Streamlit secrets file. On my laptop that file switches consent and GA4 ON, so
    tests that check "the switch is OFF by default" would fail on my machine but pass
    on any other. With this fixture the secrets file looks empty during tests, and a
    test that needs a switch ON sets it itself with monkeypatch.setenv(...).
    autouse=True means pytest applies it to every test without being asked.
    """
    monkeypatch.setattr(config, "_from_streamlit_secrets", lambda name: None)
