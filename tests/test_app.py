from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
EXAMPLE = "FSELX example · strict definition"


def test_app_runs_and_matches_report(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["0.0%", "31.1%", "+27.0", "+4.1"]
    assert EXAMPLE in [heading.value for heading in app.subheader]

    app.sidebar.radio[0].set_value(app.sidebar.radio[0].options[1]).run()
    assert not app.exception
    assert [metric.value for metric in app.metric][:2] == ["4.1%", "19.8%"]
    assert EXAMPLE not in [heading.value for heading in app.subheader]

    app.sidebar.radio[0].set_value(app.sidebar.radio[0].options[0])
    app.sidebar.radio[1].set_value(app.sidebar.radio[1].options[1]).run()
    assert not app.exception
    assert [metric.value for metric in app.metric][:2] == ["67.2%", "63.1%"]
    assert EXAMPLE not in [heading.value for heading in app.subheader]
