from src.rag_explain import verify

PASSAGES = [
    {"id": "NVDA|t2|4", "text": "license requirement for A100 and H100 ... about $400 million"},
    {"id": "AMD|t2|2", "text": "MI250 shipments require a license"},
]
NUMBERS = "Exposure Aug 2022: 0.0%\nExposure Aug 2023: 31.1%\nNVDA: disclosure effect +24.2pp"


def test_accepts_supported_answer():
    r = verify("Exposure rose from 0.0% to 31.1%, +24.2pp from NVDA [NVDA|t2|4].", PASSAGES, NUMBERS)
    assert r["ok"]


def test_rejects_unknown_citation_and_invented_number():
    r = verify("Exposure hit 45.0% [NVDA|t2|99].", PASSAGES, NUMBERS)
    assert r["unknown_ids"] == ["NVDA|t2|99"] and r["unsupported_numbers"] == ["45.0%"] and not r["ok"]


def test_requires_at_least_one_citation():
    assert not verify("Exposure rose to 31.1%.", PASSAGES, NUMBERS)["ok"]


def test_number_must_match_whole_percentage_in_cited_text():
    passages = [
        {"id": "AMAT|t2|12", "text": "In fiscal 2022 sales fell; up to 1% lower gross margin and A100 parts"}
    ]
    assert verify("Margin may fall 1% [AMAT|t2|12].", passages, "")["ok"]
    r = verify("Sales fell 20% [AMAT|t2|12].", passages, "")  # '20' only appears inside '2022'
    assert r["unsupported_numbers"] == ["20%"] and not r["ok"]


def test_percentage_check_preserves_units_and_sign():
    passages = [{"id": "MU|t1|3", "text": "Huawei represented about 10 percent of revenue."}]
    numbers = "Exposure 2022: 0.0%\nMU: disclosure effect −1.1pp"
    supported = verify("Huawei represented 10% and the effect was -1.1 pp [MU|t1|3].", passages, numbers)
    assert supported["ok"]
    wrong = verify("Increased by +1.1 pp, or 10 pp in 2022. That was 2022% [MU|t1|3].", passages, numbers)
    assert wrong["unsupported_numbers"] == ["+1.1 pp", "10 pp", "2022%"]
