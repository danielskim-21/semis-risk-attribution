from src.rag_explain import verify

PASSAGES = [{"id": "NVDA|t2|4", "text": "license requirement for A100 and H100 ... about $400 million"},
            {"id": "AMD|t2|2", "text": "MI250 shipments require a license"}]
NUMBERS = "Exposure Aug 2022: 0.0%\nExposure Aug 2023: 31.1%\nNVDA: disclosure effect +24.2pp"

def test_accepts_supported_answer():
    r = verify("Exposure rose from 0.0% to 31.1%, +24.2pp from NVDA [NVDA|t2|4].", PASSAGES, NUMBERS)
    assert r["ok"]

def test_rejects_unknown_citation_and_invented_number():
    r = verify("Exposure hit 45.0% [NVDA|t2|99].", PASSAGES, NUMBERS)
    assert r["unknown_ids"] == ["NVDA|t2|99"] and r["unsupported_numbers"] == ["45.0%"] and not r["ok"]

def test_requires_at_least_one_citation():
    assert not verify("Exposure rose to 31.1%.", PASSAGES, NUMBERS)["ok"]
