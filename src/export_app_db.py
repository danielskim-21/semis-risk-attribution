"""Copy the tables the Streamlit app needs into app/app.db, so the hosted demo runs without
downloading anything (data/processed/ is not committed)."""

import os
import sqlite3

from src.config import DB

OUT = "app/app.db"
if __name__ == "__main__":
    if os.path.exists(OUT):
        os.remove(OUT)
    con = sqlite3.connect(OUT)
    con.execute("ATTACH DATABASE ? AS src", (DB,))
    for t in ("holdings", "filings", "passages", "labels"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    con.commit()
    con.execute("DETACH DATABASE src")
    con.execute("VACUUM")
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")
