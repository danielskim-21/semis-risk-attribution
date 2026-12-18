#!/usr/bin/env bash
# Full pipeline. Run from the project folder with the virtual environment active.
set -e
python -m src.collect           # 10-Ks for 27 companies at 2 dates (SEC EDGAR)
python -m src.collect_nport     # fund and benchmark holdings (Form N-PORT)
python -m src.extract           # export-control passages
python -m src.db                # SQLite database
python -m src.baseline data/processed/risk.db
python -m src.classify_llm      # Gemini labels; skipped without a key, resumes if the daily quota runs out
python -m src.review sheet      # borderline cases for author review -> docs/borderline_review.md
python -m src.attribution data/processed/risk.db
python -m src.train_classifier  # PyTorch classifier, leave-companies-out evaluation
python -m src.rag_explain       # RAG explanation with citation checks -> docs/explanation.md
python -m src.export_app_db     # small copy of the database for the Streamlit demo
python -m src.export_csv        # CSVs for the Snowflake version (snowflake/)
python -m src.report            # data/processed/contributions.csv + docs/images/attribution.png
python -m pytest -q tests
