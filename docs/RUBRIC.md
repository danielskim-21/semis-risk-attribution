# Labeling task: export-control disclosure in 10-K filings

Context: The U.S. announced sweeping export controls on advanced semiconductors / chipmaking equipment to China on October 7, 2022 (with earlier rules on Huawei, SMIC, the Entity List, military end users, etc.). For each company-year below you get every 10-K paragraph that mentions export controls.

Label each company-year (one 10-K) with:
- label:
  - O = SPECIFIC: the filing states an impact on THIS company that has already happened (e.g. "has limited our markets", "reduced our sales", "we were required to obtain a license for product X", "we stopped shipping"), OR names a specific rule/date, product, customer or dollar amount affecting this company.
  - X = GENERIC: only says export controls / trade restrictions could or may affect the business, without a realized or specifically identified impact on the company. A statement that rules have NOT significantly impacted the company is X.
  - borderline = genuinely ambiguous; explain why.
- level: 0 = generic, 1 = specific but qualitative, 2 = specific with a quantified amount or named products.
- evidence_pid: the pid of the single most decisive paragraph.
- reason: <= 20 words.

Judge each filing on its own text. Do not use outside knowledge about what happened to the company.
Output: a CSV with header ticker,period,label,level,evidence_pid,reason — one row per company-year, all company-years included.
