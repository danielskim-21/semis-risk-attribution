# Borderline cases

O = the 10-K states a realized or specifically identified export-control impact on the company; X = generic risk language. Rubric: [RUBRIC.md](RUBRIC.md). Record decisions in `data/manual/author_review.csv`, then run `python -m src.review apply` and `./run.sh`.

## ADI, 10-K for the August 2022 cutoff

> For example, changes in U.S.-China relations, the political environment or international trade policies and relations could result in further revisions to laws or regulations or their interpretation and enforcement, increased taxation, trade sanctions, the imposition of import or export duties and tariffs, restrictions on imports or exports, currency revaluations, or retaliatory actions, which have had and may continue to have an adverse effect on our business plans and operating results. … In addition, expanded export restrictions may limit our ability to sell to certain Chinese companies and to third parties that do business with those companies. … These restrictions have created and may continue to create uncertainty and caution with our current or prospective customers and may cause them to amass large inventories of our products, replace our products with products from another supplier that is not subject to the export restrictions, or focus on building indigenous semiconductor capacity to reduce reliance on U.S.  
> [ADI|t1|2]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | 'Have had adverse effect' is bundled with tariffs/taxes; export-specific statements say restrictions 'may limit'. |
| Run B | borderline | Bundled trade 'have had' effect; export limits only 'may'; customer uncertainty realized but vague |
| Gemini | not available | |

## KLAC, 10-K for the August 2022 cutoff

> such entities without an export license. … Even if we apply for licenses to sell our products or provide services to companies on Commerce’s U.S. … To date, these rules have not significantly impacted our operations, but we are continually monitoring their impact.  
> [KLAC|t1|3]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Names Entity-listed customers restricting sales without license, but says rules not significantly impacted operations. |
| Run B | borderline | Named entities (SMIC, Huawei, Jinhua) need licenses, but rules 'not significantly impacted' operations |
| Gemini | not available | |

## MCHP, 10-K for the August 2023 cutoff

> software are subject to laws and regulations that govern international trade, including but not limited to the Foreign Corrupt Practices Act, Export Administration Regulations (EAR), International Traffic in Arms Regulations and trade sanctions against embargoed countries and restricted parties, including those administered by the U.S. … Licenses or license exceptions are often required for the shipment of our products to certain countries. … Our inability to timely obtain a license, for any reason, including a delay in license processing due to a federal government shutdown like that which occurred in 2018, or changes in government policies of approval or denial of licenses, could cause a delay in scheduled shipments which could have a material adverse impact on our revenue within the quarter of a shutdown, and in following quarters depending on the extent that license processing is delayed.  
> [MCHP|t2|5]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Names Oct 2022 rule and Huawei/ZTE bans as examples, but states no realized effect on company. |
| Run B | X | Oct 2022, Huawei, ZTE rules listed as examples; no stated effect on Microchip |
| Gemini | not available | |

## MPWR, 10-K for the August 2022 cutoff

> We are also subject to import/export controls, tariffs, and other trade-related regulations and restrictions in the countries in which we have operations or otherwise do business. … In recent years, these controls, tariffs, regulations, and restrictions have had, and we believe may continue to have, a material impact on our business, including our ability to sell products and to manufacture or source components.  
> [MPWR|t1|0]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Contradiction: controls/tariffs 'have had material impact' yet export compliance 'has not materially limited' sales. |
| Run B | X | Export compliance 'has not materially limited' sales; 'material impact' line bundles tariffs |
| Gemini | not available | |

## MPWR, 10-K for the August 2023 cutoff

> As of December 31, 2022 and through the date we filed this Annual Report, there have been a number of additional trade restrictions introduced. … To date, those restrictions have had an immaterial impact on our revenue and operations.  
> [MPWR|t2|8]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Bundled 'material impact' claim conflicts with statement new trade restrictions had immaterial impact. |
| Run B | X | States recent trade restrictions had immaterial impact on revenue and operations |
| Gemini | not available | |

## MTSI, 10-K for the August 2022 cutoff

> (“Huawei”) and many of its affiliates to its Entity List (and subsequently added additional Huawei affiliates), which effectively blocks exports of U.S.  
> [MTSI|t1|2]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Names Huawei Entity List listing as example, but no stated impact on company; key sentence truncated. |
| Run B | X | Huawei listing described but not tied to company; remaining text hypothetical |
| Gemini | not available | |

## MU, 10-K for the August 2023 cutoff

> government has in the past restricted American firms from selling products and software to certain of our customers and may in the future impose similar restrictions on one or more of our significant customers. … These restrictions may not prohibit our competitors from selling similar products to our customers, which may result in our loss of sales and market share. … Even when such restrictions are lifted, financial or other penalties or continuing export restrictions imposed with respect to our customers could have a continuing negative impact on our future revenue and results of operations, and we may not be able to recover any customers or market share we lose, or make such recoveries at acceptable average selling prices, while complying with such restrictions.  
> [MU|t2|2]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Says government has restricted sales to certain of its customers, but impact stated only as possible. |
| Run B | borderline | Past US restrictions hit 'certain of our customers' but sales impact framed hypothetically |
| Gemini | not available | |

## PI, 10-K for the August 2023 cutoff

> Commerce Department recently issued rules regarding semiconductor- and supercomputer-related products and restrictions against sending certain chips and chip-related technology and software to China without an export license. … In addition, after Russia invaded Ukraine, the United States and other countries imposed economic sanctions and export control restrictions against Russia and Belarus, as well as against certain Russian nationals and entities. … We may not always be successful in obtaining necessary export or import licenses, and our failure to obtain required export or import approval for our  
> [PI|t2|0]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Names new chip rules and Russia controls requiring extra diligence, but harm only 'may' occur. |
| Run B | borderline | Names Oct 2022 chip rules requiring extra diligence; lost opportunities only 'may' |
| Gemini | not available | |

## QCOM, 10-K for the August 2023 cutoff

> and Chinese governments, such as tariffs, bans or placing companies on restricted entity lists, have in the past, currently are and could in the future limit or  
> [QCOM|t2|0]

| Labeler | Label | Reason |
|---|---|---|
| Run A | O | Same 'have in the past, currently are' limiting language, though passage truncated. |
| Run B | borderline | Realized-tense 'have in the past, currently are' but passage truncated before object |
| Gemini | not available | |

## TXN, 10-K for the August 2022 cutoff

> Certain countries where we operate have experienced, and other countries may experience, trade tension that affects global trade and macroeconomic conditions through the enactment of tariffs, import or export restrictions, trade embargoes and sanctions, restrictions on cross-border investment and other trade barriers. … Trade tensions impact our ability to deliver products and product support into China, cause Chinese customers to seek alternate suppliers and could otherwise adversely affect our operations and financial results.  
> [TXN|t1|0]

| Labeler | Label | Reason |
|---|---|---|
| Run A | borderline | Present-tense 'trade tensions impact our ability to deliver into China' but not tied to export controls specifically. |
| Run B | borderline | Present-tense 'trade tensions impact' China delivery, but bundled and unspecific to export controls |
| Gemini | not available | |

