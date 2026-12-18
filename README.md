# Semiconductor Export-Control Risk Attribution

**▶ Live demo: [semis-risk-dkim.streamlit.app](https://semis-risk-dkim.streamlit.app)** — switch the fund and the label definition, and read the 10-K passages behind each label.

![tests](../../actions/workflows/tests.yml/badge.svg)

**Did a semiconductor fund's exposure to China export-control risk change because its portfolio weights moved, or because the companies it holds started disclosing concrete impacts?**

![Attribution chart](docs/images/attribution.png)

## Problem

An advisor who places client money with an outside fund reviews that fund's risk periodically. Holdings reports show *what* the fund owns, but not how the risks those companies disclose have changed. 10-K risk sections are long and full of boilerplate ("regulations could affect our business"), so a real change in a company's disclosed risk is easy to miss.

This project measures one risk end to end, from SEC filings to a number that can be traced back to the sentence that caused it.

## Case study and result (MVP)

- **Fund:** Fidelity Select Semiconductors Portfolio (FSELX), holdings from Form N-PORT on 2022-08-31 and 2023-08-31. The two dates straddle the U.S. export rules of October 7, 2022.
- **Benchmark:** iShares Semiconductor ETF (SOXX), N-PORT on 2022-09-30 and 2023-09-30 (nearest public dates, one month later).
- **Companies analyzed:** the 28 holdings that file 10-Ks (56 filings; 54 contain export-control passages, 324 passages in all; Diodes has none and is labeled X), about 85% of the fund's net assets. TSMC, ASML, Nova and GlobalFoundries file 20-F and are not labeled yet.

**Finding 1: a yes/no "specific disclosure" flag says almost nothing here.** Before the October 2022 rules, most holdings already described realized impacts from earlier restrictions (Huawei, SMIC, the Entity List). Under that broad definition the fund's exposure was 67.2% in 2022 and 63.1% in 2023.

**Finding 2: a stricter definition isolates the 2022 shift.** Counting only filings that *quantify* the impact or *name affected products*:

| | Aug 2022 | Aug 2023 | Change |
|---|---|---|---|
| FSELX | 0.0% | 31.1% | +31.1pp |
| of which disclosure change* | | | +27.0pp |
| of which weight change* | | | +4.1pp |
| SOXX benchmark | 4.1% | 19.8% | +15.7pp |

\*Average of the two possible orderings of the decomposition. Ordering matters: the disclosure effect is +28.9pp in one and +25.1pp in the other.

**Reading it:** the rise comes from three companies whose 10-Ks began to name products or dollar amounts after the rule: NVDA (A100/H100, +24.2pp), AMD (MI250/MI250X, +3.8pp) and AMAT (up to $2.5 billion lower China sales; tiny weight). By August 2023 the fund held about 11pp more of these companies than the passive ETF, mostly through its NVDA overweight. A weight change is not the same as a trade: weights also move with prices (NVDA rose from 20.5% to 27.9% of the fund).

## Method

1. **Collect** (`src/collect.py`, `src/collect_nport.py`): 10-Ks and N-PORT holdings from SEC EDGAR, with a declared User-Agent and a request rate under SEC's limit. For each holdings date, only 10-Ks filed on or before that date are used (checked in `src/attribution.py`).
2. **Extract** (`src/extract.py`): split each 10-K into paragraphs and keep export-control related ones (54 filings → 324 passages).
3. **Label** each company-year: **O** = realized or specifically identified impact on the company, **X** = generic, **borderline** = ambiguous; plus a level (0 generic, 1 specific qualitative, 2 quantified or named products). Rubric: `docs/RUBRIC.md`.
   - **Reference labels** (`data/manual/labels.csv`): two independent AI annotators (Claude sub-agents) labeled the 54 filings that contain export-control passages, blind to each other (`labels_A.csv`, `labels_B.csv`). Agreement 91%, Cohen's kappa 0.82; the 5 split cases are marked borderline. They agree on all 4 level-2 filings. Pending review by the author.
   - keyword baseline (`src/baseline.py`)
   - LLM classifier, Gemini, passages packed into about 13 requests to fit the free tier, cached (`src/classify_llm.py`)
4. **Classify with PyTorch** (`src/train_classifier.py`): a small neural network on TF-IDF features, evaluated leave-companies-out (GroupKFold by ticker, so test companies are never seen in training). It trains on Gemini's passage labels once they cover at least 90% of passages (distillation of the LLM into a cheap model), otherwise on weak labels from the reference annotation.
5. **Attribute** (`src/attribution.py`, in SQL): with exposure E_t = Σ w_i,t · s_i,t,
   - ordering A: weight effect Σ (w2 − w1) · s1, disclosure effect Σ w2 · (s2 − s1)
   - ordering B: weight effect Σ (w2 − w1) · s2, disclosure effect Σ w1 · (s2 − s1)
   - both sum exactly to E2 − E1 (tested in `tests/test_attribution.py`); the README reports their average.
6. **Explain with RAG** (`src/rag_explain.py` → [`docs/explanation.md`](docs/explanation.md)): numbers come from SQL; TF-IDF retrieval picks the 10-K passages of the companies that drove the change; Gemini writes a short answer that must cite passage ids; a checker rejects citations that were not retrieved and percentages that match neither the computed numbers nor the cited text (tested in `tests/test_rag_verify.py`). Without an API key a template answer is written and labeled as such.

## Evaluation so far

**Company-year labels**

| Labeler | Result | Note |
|---|---|---|
| Second annotator | 91% raw agreement, kappa 0.82 (all 54) | both annotators are the same model family, so shared mistakes are possible |
| Keyword baseline | 36/46 vs reference (borderline excluded) | marks every filing that mentions export controls as exposed, so it misses every generic one |
| Gemini classifier (partial run) | 9 of 10 company-years agree on O/X and on level 2 | first 3 of 13 batches (78 of 324 passages) with `gemini-4-hydrogen`; the API returned 503 "high demand" on later batches. Only disagreement: ALGM 2022 (reference X, Gemini O). Small sample, a different model family used as an outside check |

**Passage classifier** (74 weakly labeled passages from 26 companies, leave-companies-out, 95% bootstrap intervals)

| Model | Accuracy | F1 (specific) |
|---|---|---|
| Keyword baseline | 0.46 | 0.62 [0.51, 0.72] |
| PyTorch MLP on TF-IDF | 0.66 | 0.74 [0.64, 0.83] |

The sample is small and the intervals overlap, so this shows the setup works rather than a settled gap. Rerun after Gemini labels all 324 passages.

## Limitations

- **Labels are AI-assisted and not yet reviewed by the author.** Rubric choices move results: e.g. whether export restrictions on Russia count (NVDA 2022 mentions them) changes the broad-definition numbers.
- About 15% of the fund is not labeled (20-F filers and cash-like holdings). The benchmark is measured one month after the fund.
- 10-Ks are annual, so changes disclosed in 10-Qs or 8-Ks between them are missed.
- Not investment advice.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in SEC_USER_AGENT (name + email, required by SEC) and GEMINI_API_KEY (free key from Google AI Studio)
./run.sh
```

Interactive app (switch fund and label definition, read the 10-K passages behind each label, ask questions if a key is set):

```bash
streamlit run app/streamlit_app.py
```

The same analysis in Snowflake SQL (warehouse setup, `COPY INTO`, views, window functions) is in [`snowflake/`](snowflake/README.md).

Without a Gemini key everything except the LLM labels still runs. With the free tier, the LLM step needs about 13 requests; if the daily quota runs out it stops cleanly and resumes from its cache on the next run.

## Next

- Finish the Gemini run (10 batches left; it resumes from its cache), then retrain the PyTorch model on all 324 passage labels
- Fine-tune a small transformer on Colab and compare accuracy, cost and speed with the LLM and the MLP
- Author review of the 10 borderline filings (`docs/borderline_review.md`, applied with `python -m src.review apply`) and the rubric's scope (China only vs any export controls)
- Label the 20-F filers (TSMC, ASML) to cover the rest of the fund
