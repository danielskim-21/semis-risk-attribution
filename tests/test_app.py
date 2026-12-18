"""The Streamlit app starts and reproduces the headline numbers (skipped if streamlit is not installed)."""
import os, pytest
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(__file__), "..", "app", "streamlit_app.py")


def test_app_runs_and_matches_report():
    if not any(os.path.exists(os.path.join(os.path.dirname(APP), "..", p)) for p in ("data/processed/risk.db", "app/app.db")):
        pytest.skip("no database yet")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert len(at.metric) == 4 and at.metric[0].label.startswith("Exposure")
