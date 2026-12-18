"""Project settings in one place."""

import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
if GEMINI_API_KEY == "paste-your-key-here":
    GEMINI_API_KEY = ""
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen")

# Holdings dates = N-PORT report dates of the fund (public quarter-end reports).
# Both funds use the same August cutoff for sourcing 10-Ks.
PERIODS = {"t1": "2022-08-31", "t2": "2023-08-31"}  # straddles the Oct 7, 2022 BIS rule
FUND = {
    "name": "Fidelity Select Semiconductors Portfolio (FSELX)",
    "nport_index": {
        "t1": "https://www.sec.gov/Archives/edgar/data/320351/000175272422237821/0001752724-22-237821-index.htm",
        "t2": "https://www.sec.gov/Archives/edgar/data/320351/000175272423239364/0001752724-23-239364-index.htm",
    },
}
BENCHMARK = {
    "name": "iShares Semiconductor ETF (SOXX)",  # passive comparison; nearest N-PORT dates are one month later
    "nport_index": {
        "t1": "https://www.sec.gov/Archives/edgar/data/1100663/000175272422268670/0001752724-22-268670-index.htm",
        "t2": "https://www.sec.gov/Archives/edgar/data/1100663/000175272423264274/0001752724-23-264274-index.htm",
    },
}
TICKERS = {
    "NVDA": r"NVIDIA",
    "AMD": r"ADVANCED MICRO",
    "AMAT": r"APPLIED MATERIALS",
    "LRCX": r"LAM RESEARCH",
    "KLAC": r"^KLA",
    "MU": r"MICRON",
    "INTC": r"INTEL CORP",
    "QCOM": r"QUALCOMM",
    # holdings >= ~0.7% of the fund that file 10-Ks (20-F filers such as TSMC and ASML are excluded)
    "NXPI": r"^NXP",
    "MRVL": r"MARVELL",
    "ON": r"ON SEMICONDUCTOR",
    "MCHP": r"MICROCHIP",
    "AVGO": r"BROADCOM",
    "TER": r"TERADYNE",
    "CDNS": r"CADENCE DESIGN",
    "ADI": r"ANALOG DEVICES",
    "MPWR": r"MONOLITHIC POWER",
    "LSCC": r"LATTICE SEMI",
    "ENPH": r"ENPHASE",
    "CRUS": r"CIRRUS LOGIC",
    "MTSI": r"MACOM",
    "SWKS": r"SKYWORKS",
    "ALGM": r"ALLEGRO MICRO",
    "JBL": r"^JABIL",
    "PI": r"IMPINJ",
    "DIOD": r"^DIODES",
    "MXL": r"MAXLINEAR",
    "TXN": r"TEXAS INSTRUMENTS",
}
RAW = "data/raw"
DB = "data/processed/risk.db"
