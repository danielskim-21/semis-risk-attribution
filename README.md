# Semiconductor Export-Control Risk Attribution

[Live demo](https://semis-risk-dkim.streamlit.app) · [Example with sources](docs/explanation.md) · [Labeling rubric](docs/RUBRIC.md)

This project measures the share of a semiconductor fund's net assets in holdings with specific export-control disclosures in their 10-Ks. It splits the change between disclosure labels and portfolio weights.

## Results

| Fund and criterion | 2022 | 2023 | Change |
|---|---:|---:|---:|
| FSELX, quantified impact or named products | 0.0% | 31.1% | +31.1 pp |
| FSELX, any specific impact | 67.2% | 63.1% | −4.2 pp |
| SOXX, quantified impact or named products | 4.1% | 19.8% | +15.7 pp |

Changes use unrounded values. FSELX holdings are from August 31 in each year. SOXX holdings are from September 30 and use the same August 10-K cutoffs. The labeled holdings account for 86% and 83% of FSELX net assets at the two dates.

Under the stricter criterion, **+27.0 pp** came from changes in disclosure labels and **+4.1 pp** from changes in portfolio weights. NVIDIA contributed +24.2 pp to the disclosure effect, AMD +3.8 pp, and Micron −1.1 pp. The fund's Micron weight rose from zero to 2.2%, adding +1.1 pp to the weight effect. Weight changes reflect any changes in position values or net assets, including price moves.

![FSELX contributions by company and effect](docs/images/attribution.png)

The result describes annual filings. NVIDIA had already reported the A100/H100 license requirement in an [August 31, 2022 Form 8-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581022000146/nvda-20220826.htm). The study omits 8-Ks, 10-Qs, and 20-Fs and does not estimate the effect of the October 2022 rule.

## Method

1. Download SEC Form N-PORT holdings and select each issuer's latest 10-K filed on or before the August snapshot. A keyword filter found 324 candidate passages across 54 of the 56 filings for 28 issuers.
2. Assign filing-level labels with two blinded Claude annotation runs. They agreed on 49 of 54 filings (Cohen's κ = 0.82, [src/agreement.py](src/agreement.py)). The reference set marks five disagreements and five shared ambiguous cases as borderline. The attribution uses these reference labels, which are pending human review ([src/review.py](src/review.py) lists the borderline cases).
3. In [SQLite](src/attribution.py), compute the flagged share as Σ(weight × flag). Average both calculation orders. The weight effect uses the change in weight times the average flag. The disclosure effect uses the change in flag times the average weight.
4. For the optional [Gemini explanation](src/rag_explain.py), retrieve the labeled evidence and TF-IDF matches. Check cited passage IDs and percentage figures against the provided sources. These checks cover IDs and values, with interpretation left to the reader. The public demo ships with a template example.

## Classifier evaluation

Five-fold cross-validation held out entire companies. The 74 passage labels from 26 companies were derived from the Claude annotations. The intervals resample companies and describe uncertainty against those labels.

| Model | Accuracy | Specific-class F1 | 95% interval |
|---|---:|---:|---:|
| Keyword rule | 0.46 | 0.62 | 0.36–0.90 |
| PyTorch MLP on TF-IDF | 0.65 (mean of 10 seeds) | 0.73 (mean; range 0.72–0.76) | 0.47–0.98 (seed 0) |

MLP accuracy and F1 are means over 10 random seeds. Other library versions can shift it further (one external rerun got 0.70). Results here used Python 3.12, PyTorch 2.15 and scikit-learn 1.9. The sample is too small to establish a reliable performance gap. A separate partial Gemini run labeled 78 of 324 passages. It agreed with the reference on O/X for 9 of 10 eligible filings. The app uses neither classifier's predictions for its headline numbers.

## Run locally

From the project root, use Python 3.12. The demo reads the bundled SQLite snapshot and needs no credentials.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt
python -m streamlit run app/streamlit_app.py
```

To rebuild from EDGAR, install `requirements.txt`, copy `.env.example` to `.env`, set `SEC_USER_AGENT` to your name and email, and run `./run.sh`. Gemini is optional. Set `GEMINI_API_KEY` and a model available to that key to enable it. Run `python -m pytest -q` with the project dependencies installed to test against the bundled data.

See [Snowflake SQL](snowflake/README.md) for a port of the attribution queries checked locally in DuckDB.
