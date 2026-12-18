# FSELX attribution example

_Source: template (no LLM)_

FSELX’s flagged share went from 0.0% to 31.1% (+31.1 pp). Disclosure labels contributed +27.0 pp and portfolio weights contributed +4.1 pp. NVDA: disclosure effect +24.2pp, weight effect +3.7pp [NVDA|t2|5]. AMD: disclosure effect +3.8pp, weight effect -0.8pp [AMD|t2|2]. MU: disclosure effect -1.1pp, weight effect +1.1pp [MU|t1|3].

## Verification

Passage IDs and percentage figures: passed.

## Cited filings

- `AMD|t2|2` · [Form 10-K filed 2023-02-27](https://www.sec.gov/Archives/edgar/data/2488/000000248823000047/amd-20221231.htm)

- `MU|t1|3` · [Form 10-K filed 2021-10-08](https://www.sec.gov/Archives/edgar/data/723125/000072312521000065/mu-20210902.htm)

- `NVDA|t2|5` · [Form 10-K filed 2023-02-24](https://www.sec.gov/Archives/edgar/data/1045810/000104581023000017/nvda-20230129.htm)

## SQL output

```text
Exposure Aug 2022: 0.0%
Exposure Aug 2023: 31.1%
Total change: +31.1pp
Disclosure change effect: +27.0pp
Weight change effect: +4.1pp
NVDA: weight 20.5% -> 27.9%, disclosure effect +24.2pp, weight effect +3.7pp
AMD: weight 4.7% -> 3.0%, disclosure effect +3.8pp, weight effect -0.8pp
MU: weight 0.0% -> 2.2%, disclosure effect -1.1pp, weight effect +1.1pp
```
