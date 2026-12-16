# Circular 004 · From a waste description to a shortlist

16 December 2026 · [Run the experiment](REPRODUCE.md) · [Recipient scores](recipient.json) · [Research scores](hybrid.json)

**Start with the material and show the evidence behind each suggested use.** The most useful prediction for Circular is who to investigate next. The most valuable new data would tell us exactly what a recipient needs and what they accepted or rejected.

For example, a joiner near Blackhorse Lane has clean hardwood offcuts. A [documented donation](https://www.persimmonhomes.com/corporate/media/news/2024/housebuilder-donates-wood-to-help-future-construction-site-workers/) suggests a training workshop might use small pieces to practise joints. We would still need the workshop’s minimum dimensions, species, quantity, collection window and delivered cost. Only the workshop can confirm that it wants this batch.

**What happened when we tried it?** Both full-data methods ranked a paper mill first for “clean hardwood offcuts”. Neither suggested the training workshop in the company example. This example illustrates a gap in coverage. We lack an observed outcome for that particular query. For the pilot, show direct reuse separately from industrial conversion and display the source for each proposed route.

## What belongs in training?

| Question | Evidence used in 004 | Decision |
|---|---|---|
| What might a business report sending off site? | Two annual English Pollution Inventory workbooks | Learn waste-code frequencies by regulated industry. Use for questions to ask a site. No inference about stock, price or available tonnes. |
| What could the material become? | W2RKG relationships extracted from papers | Test output ranking. Keep references, distinguish direct reuse from processing and check properties mistakenly recorded as products. |
| Who has used similar material? | Davis and Aid’s historical industrial park records | Compare similar-material search and a fitted model on whole unseen parks. Names and industry descriptions still need separating. |
| Where can we check a claim? | 165 European initiatives, eight bilingual examples and two UK company reports | Search separately by evidence type. Keep each source link and limitation. No additional training labels from these 175 entries. |
| Would a local recipient take this batch? | No confirmed local outcomes yet | Collect dated requirements, responses, costs, collections and repeats separately. Unknown demand stays unknown. |

These units cannot be added to give a count of trades. A single exchange may appear in a paper, company report and government scheme.

## Results and decisions

A **top-five hit** means at least one recorded answer appeared among five suggestions. **Recall at five** measures the fraction of all recorded answers retrieved, averaged over queries. A permit may list many codes. Getting one right can still leave most unknown. Scores across the three questions measure different things.

### 1. Who has used it?

We took 280 by-product entries from 738 records. Removing 41 without a usable material left 239. Another 44 lacked a recipient label. Collapsing 40 repeated observations left 155 distinct park, material and recipient combinations. That gave us **128 material questions in 14 parks** with 82 distinct recipient labels.

Each round held out one whole park, including all years of Kwinana. The only input to the ranking was a material name. MiniLM converted the words into numbers using its existing weights. Similarity search retrieved labels associated with the closest materials. Ridge regression learned how to weight those numbers for each label. The saved demonstration model was refitted on all parks only after evaluation.

| Method | Hits in 128 | Top-five hit rate | Recall at five | Hits on 102 queries with unseen material |
|---|---:|---:|---:|---:|
| Five most common labels | 7 | 5.47% | 4.30% | 5 |
| Exact material, then popularity | 6 | 4.69% | 3.91% | 5 |
| Similar material search | 23 | 17.97% | 14.09% | 18 |
| MiniLM with ridge regression | 24 | 18.75% | 15.26% | 17 |

**Keep similar-material search as the reference method.** Giving each park equal weight, ridge led search by 1.88 percentage points in hit rate. The 95% interval from resampling parks spanned −2.97 to +6.55 points. The evidence does not establish a reliable advantage. This is an exploratory comparison across only 14 groups.

The biggest constraint is vocabulary. In **77 of 128 questions** every recorded recipient label was absent from the training parks. Neither method could return any of those answers. Some labels name a firm and others describe an activity. We should standardise the activities before judging harder models. A missing recorded link can also mean incomplete documentation.

### 2. Which waste codes might appear?

We trained on 2024 and scored 2025. Sector and subsector frequencies borrow information from broader groups when there are few examples. The comparison always returns the five most frequent codes from the training data. We also evaluated 2025 with five folds that keep linked operators and postcodes together.

The sector approach improved both hit rate and average recall against frequency, including on the smaller subset with no observed permit, operator or postcode link to 2024. The all-permit test includes many repeat sites. Names and postcodes can change, so “unlinked” is only an approximation. Below-threshold reports count as code presence without a numeric volume. No tonnage was predicted. The restricted figures and predictions stay local.

**Use this for regulated-site screening.** Small workshops are poorly represented. We cannot infer a particular workshop’s supply or a clean hardwood grade from a broad code.

### 3. What can the material become?

We trained on 974 inputs and reused the 430 development questions from [003](../003_semantic/README.md). Three frequent outputs plus two distinct semantic choices hit **71 of 430** (16.51%). Frequency alone hit **74** (17.21%). The combined method gained 19 and lost 22. Its paired 95% interval for the change was −3.51 to +2.10 percentage points. All 709 reserved questions remain unscored.

**Keep the simple benchmark.** Review the underlying papers and label quality before testing another architecture. A paper can show that a process works under specific conditions. A match to a paper’s label says little about whether the process works economically for a workshop.

### 4. What does the evidence actually say?

A search for either **コーヒーかす** or **spent coffee grounds** retrieves the same three curated examples. A [Japanese research team](https://doi.org/10.3775/jie.100.55) demonstrated moulded parts. [Starbucks Japan](https://stories.starbucks.co.jp/stories/2025/togane2025/) reports a cattle-feed route. An [Italian case](https://circulareconomy.europa.eu/platform/en/good-practices/azienda-agricola-mannu-mushrooms-and-fertiliser-coffee-grounds) describes mushroom production. Treat each claim independently. The search uses supplied aliases and literal terms. It cannot translate new text automatically.

## Next experiment · Can we find a useful recipient faster?

1. **Fix the labels first.** Review the 82 recipient terms and the 44 missing rows. Record the original string, proposed activity, evidence, reviewer and unresolved cases. Keep company identity separate. Freeze a mapping before scoring. Re-run on the same parks and report any change in coverage alongside hit rate. A broader label can make the test easier.
2. **Freeze an independent test.** Seek previously unseen cases from [MAESTRI](https://doi.org/10.17863/CAM.12608), EU business reports and [Japan’s certified food recycling plans](https://www.maff.go.jp/j/shokusan/recycle/syokuhin/s_hourei/keikaku.html). Deduplicate across DOI, facility, project, translated name and year. Verify the material and direction from the underlying account. Keep related cases together. Membership of the same scheme alone gives no pairwise link. Exclude all examples used to design this experiment from the new test.
3. **Expand one source at a time.** Add company cases with named uses, then reviewed paper relationships from [DataverseNO](https://doi.org/10.18710/JM6U7B) or [J-STAGE](https://www.jstage.jst.go.jp/static/pages/JstageServices/TAB3/-char/en). Start with 100 reviewed relationships. Track permission, original language, units, process, technical conditions and scale. Compare each addition against search on the same held-out questions. Use [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/env_wasgen/default/table) and [Japanese national figures](https://www.env.go.jp/recycle/waste/sangyo.html) for regional context after reconciling industry definitions and years. These additional sources have not been used to fit 004.
4. **Run the London pilot in parallel.** Ask for a recurring cutting list and check two historical batches. Apply dimensions, treatment, timing, transport, costs and lawful handling checks before ranking eligible lots. Log declined, unknown, agreed, collected and repeated outcomes separately. Compare time to a confirmed lead with manual search and track the share of first-five leads that qualify. After five substantive recipient interviews without recurring need, revisit the material.
5. **Decide on adoption.** Require improvement over similarity search on independently held-out cases, with a paired interval above zero, and useful time savings in the pilot. Retain a source and a reason for every recommendation. Keep the simpler method while the evidence is inconclusive. Japan is a useful language and transfer test. A market-entry decision would also require local customer and competitor research.

See the [data dictionary](../../docs/DATA_DICTIONARY.md) for the records required to link a claim to a real outcome.
