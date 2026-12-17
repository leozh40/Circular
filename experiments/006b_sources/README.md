# 006B · Worldwide data for Circular

17 December 2026 · Source discovery and six file audits. **Zero new examples entered training.** The 006 model and its 16 Japanese evaluation cases are unchanged.

[Filter the 64 sources](sources.csv) by geography, language and role. Each entry describes the evidence, scale, access method, rights and main limitation. The primary URL leads to the source. The optional resource is a file, supporting document or licence. The register includes existing benchmarks for overlap checks, as well as new leads. Programmes, reports and databases can describe the same events. Never add their headline counts.

## Where to start

| Question | First source | Evidence and decision |
|---|---|---|
| Who received this material? | [Chile, SINADER industrial generators](https://datosretc.mma.gob.cl/dataset/residuos) | Start here. The 2025 workbook gives a material code, two facility IDs, reported or estimated tonnage and treatment. Some destinations handle material on its way to another site. |
| Did a customer actually use it? | [South Africa, GreenCape WISP](https://greencape.co.za/assets/WISPCase-Study_Recycled_plastic_crates_2_7_20-v2.pdf) | West Coast Plastics supplied recycled HDPE pellets for crate manufacture. The programme reports 35 tonnes across four orders. Retain the source and dates. This is evidence of past demand for a particular grade. |
| Which industries can use it and how? | [Cambridge, MAESTRI](https://www.repository.cam.ac.uk/items/9d6fc244-33f4-4db8-bb5f-024113e5a2f1) | A [published study](https://www.mdpi.com/2071-1050/12/3/952) reports 424 exchanges across 46 cases. Cambridge's workbook returned HTTP 503. The [online case library](https://maestri-spire.eu/symbiosis-space/library-case-studies/) was accessible. Check status, end use and overlap before counting new cases. |
| What else is this material called? | [Zahir Barahmand, DataverseNO](https://doi.org/10.18710/WEZMJE) | Use the dictionary for candidate synonyms and the [related research collection](https://doi.org/10.18710/JM6U7B) for conversion pathways. Check a sample against the original studies. |
| How can we test transfer records elsewhere? | [US EPA TRI, Basic Plus](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-plus-data-files-calendar-years-1987-present) | Separate benchmark for chemical transfers. Some receivers are brokers. Keep it separate from ordinary wood, plastic and manufacturing offcuts. |
| Where do we look next? | [Taiwan and Japan](regions/asia.json), [Australia and the Pacific](regions/oceania.json), [Europe](regions/europe.json) | Taiwan lists authorised uses, Japan lists approved food recycling plans, NSW documents industrial projects and England reports waste handling. Use permissions, plans and bulk statistics to find candidates. Require independent evidence of use. |

## What the files contain

### Chile

[Workbook audit](chile_audit.json) · The 2025 generator file has 261,011 outgoing records across 335 LER codes. Of these, 252,403 have positive tonnage and two distinct, usable facility IDs. They connect 9,360 origin IDs to 946 destination IDs. We checked ID format only. A pair counts once per filter, even when it appears on several rows.

| Filter on those 252,403 rows | Rows | Distinct directed pairs | Destinations |
|---|---:|---:|---:|
| All | 252,403 | 32,552 | 946 |
| Recycling at any treatment level | 53,728 | 10,185 | 498 |
| Wood in description and recycling | 2,149 | 526 | 85 |
| Code 17 02 01 and recycling | 274 | 103 | 27 |
| Explicit nonhazardous wood recycling treatment | 45 | 23 | 5 |

These filters overlap. The broad search uses the words *madera* and *reciclaje*. Mixed loads and treated wood can appear. The final two rows apply independent filters, one by code and the other by treatment. Verify grade, contamination, processing and recipient role before suggesting any match.

In the [2024 recipient workbook](https://datosretc.mma.gob.cl/es/dataset/destinatarios-de-residuos-industriales-no-peligrosos), all 36,834 incoming rows repeat the same facility ID at both ends. The 331 distinct non-self pairs in the 39,395 rows come from outgoing records before the tonnage filter. Keep these years and reporting roles separate. The recipient file cannot independently confirm the 2025 network.

### United States, research, Australia and Brazil

- [US EPA audit](tri_audit.json) · File 3A for 2024 contains 107,613 chemical and destination records from 12,857 reporting IDs. Of these, 84,396 rows have a plausible RCRA receiver ID, giving 24,838 distinct reporter and receiver ID pairs. Reconcile the two ID systems before counting distinct businesses. Reported units include grams and pounds. No quantities were summed.
- [Research audit](resources_audit.json) · The combined feedstock table contains 152,548 mentions across 129,911 source record IDs. Of these mentions, 21,378 are labelled waste and 28,076 by-product. The related dictionary has 48,027 distinct keys, including 15,875 labelled waste or by-product. Its reported membership totals 152,498, leaving a difference of 50 to investigate. Use one view at a time. Record IDs may share a paper.
- [Australia](https://www.dcceew.gov.au/environment/protection/waste/publication/national-waste-resource-recovery-report-2024) · The 2024 database has 15,057 rows with year, jurisdiction, type and tonnage across 14 reporting years and 81 types. Its latest year is 2022–23. Keep national totals separate from the state and territory figures.
- [Brazil](https://dados.mma.gov.br/pt_BR/dataset/mtr-nacional) · The 3,128-byte CSV describes the MTR database and says API access is by request. No shipment rows were obtained. No access request was sent.

## How to use the catalogue

The 64 entries cover 9 sources in Africa and West Asia, 11 in the Americas, 11 in the rest of Asia, 16 in Europe, 7 in Oceania and 10 international sources. These counts describe our search coverage. They do not measure the prevalence of industrial reuse.

| Primary role | Sources | Use |
|---|---:|---|
| Exchange | 16 | Inspect each reported case for a completed exchange and a specific use. |
| Transfer | 13 | Trace handling, destination or treatment at the available level of detail. |
| Supply | 10 | Estimate material availability by industry or place. |
| Transformation | 5 | Research material names, processes and possible outputs. |
| Discovery | 12 | Find programmes, potential recipients, further data or publications. |
| Context | 8 | Compare regions and prioritise research. |

Rights are recorded as displayed by providers where available. Public access alone does not establish permission for training or redistribution. Check the exact release and intended use, including attribution and any share-alike obligations. Keep downloads and facility-level data out of Git. Preserve the original text alongside translations and flag uncertain terms. Check for duplicate papers, facilities and cases across MAESTRI, ISDATA, 004–006 and translated sources.

## Proposed next test

Start with the 23 Chilean pairs explicitly reporting nonhazardous wood recycling. Inspect the five destinations and check which act as intermediaries, which process wood and which make a documented product. Record unknowns. Expand to the 103 code-based pairs only after checking overlap. For 007, use the reviewed cases to test whether Circular rejects incompatible recipients such as a glass processor suggested for wood. Keep both the 006 Japanese examples and any overlapping cases out of training.

For a later ranking experiment, obtain an earlier generator year with compatible fields and rights. Train on earlier years and evaluate on later cases, reporting results separately for unseen facilities. Compare top-five retrieval with a simple popularity baseline. Treat unobserved combinations as unknown. Measure documented end use separately from recovery of a reported transfer.

## Reproduce

Use Python 3.14 from the project root. The catalogue and synthetic tests run offline without raw files. The audits require the six downloads below. Use the corresponding resource URL in [sources.csv](sources.csv) and save each under the indicated name in the ignored directory `data/006b/`. Compare the SHA-256 values with the audit JSON files before comparing counts. Publishers may replace files.

| Local filename | Source and release |
|---|---|
| generators.xlsx | Chile RETC SINADER Generación industrial, 2025 |
| chile.xlsx | Chile RETC SINADER Destinatarios finales, 2024 |
| us_2024.zip | US EPA TRI Basic Plus 2024 national archive, file 3A |
| labels.zip | Barahmand feedstock labels, DataverseNO file 268839 |
| australia.xlsx | National Waste and Resource Recovery Database 2024 |
| brazil.sample | MMA SINIR Manifesto de Transporte de Resíduos Nacional, complete metadata CSV |

```sh
python3.14 -m scripts.catalogue006b
python3.14 -m unittest discover -s tests
python3.14 -m scripts.chile006b --recipient data/006b/chile.xlsx --generator data/006b/generators.xlsx --out experiments/006b_sources/chile_audit.json
python3.14 -m scripts.tri006b data/006b/us_2024.zip > experiments/006b_sources/tri_audit.json
python3.14 -m scripts.resources006b > experiments/006b_sources/resources_audit.json
```
