# Borderline review

Decide **O** (the 10-K describes a realized or specifically identified export-control impact on this company) or **X** (generic risk language only). Full rubric: docs/RUBRIC.md.

Write your answers in `data/manual/author_review.csv` (column `author_label`, and `author_level` 0/1/2 if O), then run `python -m src.review apply` and `./run.sh`.

Note: the headline result (strict level 2) does not depend on these rows; they change only the broad (level 1+) numbers.

## 1. ADI t1 (10-K used for Aug 2022)

> For example, changes in U.S.-China relations, the political environment or international trade policies and relations could result in further revisions to laws or regulations or their interpretation and enforcement, increased taxation, trade sanctions, the imposition of import or export duties and tariffs, restrictions on imports or exports, currency revaluations, or retaliatory actions, which have had and may continue to have an adverse effect on our business plans and operating results. … In addition, expanded export restrictions may limit our ability to sell to certain Chinese companies and to third parties that do business with those companies. … These restrictions have created and may continue to create uncertainty and caution with our current or prospective customers and may cause them to amass large inventories of our products, replace our products with products from another supplier that is not subject to the export restrictions, or focus on building indigenous semiconductor capacity to reduce reliance on U.S.  
> — passage [ADI|t1|2]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | 'Have had adverse effect' is bundled with tariffs/taxes; export-specific statements say restrictions 'may limit'. |
| Rater B | borderline | Bundled trade 'have had' effect; export limits only 'may'; customer uncertainty realized but vague |
| Gemini | O (level 1) | |
| Suggestion | X | The realized 'have had' effect covers tariffs and taxes together; the export-specific sentence only says 'may limit'. |
| **You** | ☐ O ☐ X | |

## 2. KLAC t1 (10-K used for Aug 2022)

> such entities without an export license. … Even if we apply for licenses to sell our products or provide services to companies on Commerce’s U.S. … To date, these rules have not significantly impacted our operations, but we are continually monitoring their impact.  
> — passage [KLAC|t1|3]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Names Entity-listed customers restricting sales without license, but says rules not significantly impacted operations. |
| Rater B | borderline | Named entities (SMIC, Huawei, Jinhua) need licenses, but rules 'not significantly impacted' operations |
| Gemini | not run yet | |
| Suggestion | X | Names Entity-List customers, but says the rules 'have not significantly impacted our operations', which the rubric counts as generic. |
| **You** | ☐ O ☐ X | |

## 3. MCHP t2 (10-K used for Aug 2023)

> software are subject to laws and regulations that govern international trade, including but not limited to the Foreign Corrupt Practices Act, Export Administration Regulations (EAR), International Traffic in Arms Regulations and trade sanctions against embargoed countries and restricted parties, including those administered by the U.S. … Licenses or license exceptions are often required for the shipment of our products to certain countries. … Our inability to timely obtain a license, for any reason, including a delay in license processing due to a federal government shutdown like that which occurred in 2018, or changes in government policies of approval or denial of licenses, could cause a delay in scheduled shipments which could have a material adverse impact on our revenue within the quarter of a shutdown, and in following quarters depending on the extent that license processing is delayed.  
> — passage [MCHP|t2|5]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Names Oct 2022 rule and Huawei/ZTE bans as examples, but states no realized effect on company. |
| Rater B | X | Oct 2022, Huawei, ZTE rules listed as examples; no stated effect on Microchip |
| Gemini | not run yet | |
| Suggestion | X | Lists the Oct 2022 rule and Huawei/ZTE only as examples; no effect on Microchip is stated. |
| **You** | ☐ O ☐ X | |

## 4. MPWR t1 (10-K used for Aug 2022)

> We are also subject to import/export controls, tariffs, and other trade-related regulations and restrictions in the countries in which we have operations or otherwise do business. … In recent years, these controls, tariffs, regulations, and restrictions have had, and we believe may continue to have, a material impact on our business, including our ability to sell products and to manufacture or source components.  
> — passage [MPWR|t1|0]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Contradiction: controls/tariffs 'have had material impact' yet export compliance 'has not materially limited' sales. |
| Rater B | X | Export compliance 'has not materially limited' sales; 'material impact' line bundles tariffs |
| Gemini | not run yet | |
| Suggestion | X | Says export compliance 'has not materially limited' sales. |
| **You** | ☐ O ☐ X | |

## 5. MPWR t2 (10-K used for Aug 2023)

> As of December 31, 2022 and through the date we filed this Annual Report, there have been a number of additional trade restrictions introduced. … To date, those restrictions have had an immaterial impact on our revenue and operations.  
> — passage [MPWR|t2|8]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Bundled 'material impact' claim conflicts with statement new trade restrictions had immaterial impact. |
| Rater B | X | States recent trade restrictions had immaterial impact on revenue and operations |
| Gemini | not run yet | |
| Suggestion | X | Says new trade restrictions had an 'immaterial impact' on revenue and operations. |
| **You** | ☐ O ☐ X | |

## 6. MTSI t1 (10-K used for Aug 2022)

> (“Huawei”) and many of its affiliates to its Entity List (and subsequently added additional Huawei affiliates), which effectively blocks exports of U.S.  
> — passage [MTSI|t1|2]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Names Huawei Entity List listing as example, but no stated impact on company; key sentence truncated. |
| Rater B | X | Huawei listing described but not tied to company; remaining text hypothetical |
| Gemini | not run yet | |
| Suggestion | X | Huawei listing is described but not tied to MACOM. |
| **You** | ☐ O ☐ X | |

## 7. MU t2 (10-K used for Aug 2023)

> government has in the past restricted American firms from selling products and software to certain of our customers and may in the future impose similar restrictions on one or more of our significant customers. … These restrictions may not prohibit our competitors from selling similar products to our customers, which may result in our loss of sales and market share. … Even when such restrictions are lifted, financial or other penalties or continuing export restrictions imposed with respect to our customers could have a continuing negative impact on our future revenue and results of operations, and we may not be able to recover any customers or market share we lose, or make such recoveries at acceptable average selling prices, while complying with such restrictions.  
> — passage [MU|t2|2]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Says government has restricted sales to certain of its customers, but impact stated only as possible. |
| Rater B | borderline | Past US restrictions hit 'certain of our customers' but sales impact framed hypothetically |
| Gemini | not run yet | |
| Suggestion | O | Says the U.S. 'has in the past restricted' sales to certain of its customers: a realized, company-specific restriction. |
| **You** | ☐ O ☐ X | |

## 8. PI t2 (10-K used for Aug 2023)

> Commerce Department recently issued rules regarding semiconductor- and supercomputer-related products and restrictions against sending certain chips and chip-related technology and software to China without an export license. … In addition, after Russia invaded Ukraine, the United States and other countries imposed economic sanctions and export control restrictions against Russia and Belarus, as well as against certain Russian nationals and entities. … We may not always be successful in obtaining necessary export or import licenses, and our failure to obtain required export or import approval for our  
> — passage [PI|t2|0]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Names new chip rules and Russia controls requiring extra diligence, but harm only 'may' occur. |
| Rater B | borderline | Names Oct 2022 chip rules requiring extra diligence; lost opportunities only 'may' |
| Gemini | not run yet | |
| Suggestion | X | New rules only require extra diligence; harm is 'may'. |
| **You** | ☐ O ☐ X | |

## 9. QCOM t2 (10-K used for Aug 2023)

> and Chinese governments, such as tariffs, bans or placing companies on restricted entity lists, have in the past, currently are and could in the future limit or  
> — passage [QCOM|t2|0]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | O | Same 'have in the past, currently are' limiting language, though passage truncated. |
| Rater B | borderline | Realized-tense 'have in the past, currently are' but passage truncated before object |
| Gemini | not run yet | |
| Suggestion | O | 'have in the past, currently are ... limit' is realized and present tense, though the sentence is cut off. |
| **You** | ☐ O ☐ X | |

## 10. TXN t1 (10-K used for Aug 2022)

> Certain countries where we operate have experienced, and other countries may experience, trade tension that affects global trade and macroeconomic conditions through the enactment of tariffs, import or export restrictions, trade embargoes and sanctions, restrictions on cross-border investment and other trade barriers. … Trade tensions impact our ability to deliver products and product support into China, cause Chinese customers to seek alternate suppliers and could otherwise adversely affect our operations and financial results.  
> — passage [TXN|t1|0]

| Opinion | Label | Reason |
|---|---|---|
| Rater A | borderline | Present-tense 'trade tensions impact our ability to deliver into China' but not tied to export controls specifically. |
| Rater B | borderline | Present-tense 'trade tensions impact' China delivery, but bundled and unspecific to export controls |
| Gemini | not run yet | |
| Suggestion | X | Present-tense impact is from 'trade tensions' in general, not export controls specifically. |
| **You** | ☐ O ☐ X | |

