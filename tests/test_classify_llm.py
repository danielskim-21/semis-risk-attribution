import json
import sqlite3

from src import classify_llm


def test_invalid_labels_are_not_cached(monkeypatch):
    with sqlite3.connect(":memory:") as con:
        con.executescript("""
            CREATE TABLE passages(ticker, period, pid, text);
            CREATE TABLE labels(ticker, period, label, level, source, note);
            INSERT INTO passages VALUES ('AMD', 't2', 0, 'Export license for named products');
        """)

        def mock_response(passage_id):
            return json.dumps({"passages": [{"id": passage_id, "label": "specific", "level": 2}]})

        monkeypatch.setattr(classify_llm, "call_gemini", lambda *args: mock_response("AMD|t2|99"))
        assert classify_llm.classify(con, sleep_s=0) == (0, 1)
        assert con.execute("SELECT COUNT(*) FROM llm_cache").fetchone() == (0,)

        monkeypatch.setattr(classify_llm, "call_gemini", lambda *args: mock_response("AMD|t2|0"))
        assert classify_llm.classify(con, sleep_s=0) == (1, 1)
        assert con.execute("SELECT ticker, period, label, level FROM labels").fetchall() == [
            ("AMD", "t2", "O", 2)
        ]
