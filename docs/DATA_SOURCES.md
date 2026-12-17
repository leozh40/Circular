# Data sources and permissions

## 006D · Training choices

[Source decisions and five wood destination checks](../experiments/006d_retrain/README.md#how-we-used-the-source-evidence). Only the two Chilean generator releases entered the destination fits. Eight [case annotations](../experiments/006d_retrain/additions.json) entered the separate recipient activity experiment. The staged US and vocabulary sources stayed out of both models.

## 006C · Local review files

[Extraction rules, provenance, translation limits and checksums](../experiments/006c_pipeline/README.md). The three staged files are excluded from Git and model training. Use 006D to decide eligibility by task.

## 006B · Worldwide search

[Catalogue of 64 sources](../experiments/006b_sources/sources.csv) · [Six file audits and usage limits](../experiments/006b_sources/README.md). Keep transfer reports, completed uses, research pathways and regional totals separate. No new training or redistribution of the underlying files.

## Experiment 006 · International cases

[The source register](../experiments/006_transfer/README.md#what-was-added) links 33 public-source annotations across eight EU countries and Japan. Each includes a source and limitations. Fourteen EU records entered the experimental fit and three remain context. Keep the 16 Japanese records out of training. These annotations summarise reports and documented uses. Check source terms before expanding extraction, redistributing underlying content or deploying commercially.

## Files inspected

| Source | Size and fields | Appropriate use |
|---|---|---|
| [W2RKG application data](https://github.com/nancycyzl/W2RKG_application/tree/main/data_utils) | Whole aggregated JSON, 9,968,428 bytes. 33,679 rows with waste, transforming_process, transformed_resource and reference. 686 blank references, 7 blank processes. | Weak evidence for ranking published transformation outputs. Exclude missing provenance. Audit product and property confusion. |
| [Extraction annotations](https://github.com/nancycyzl/W2RKG-construction-with-LLMs/blob/main/extraction_groundtruth.json) | 50 objects containing abstract, reference and lists of waste, process and output terms. | Check extraction on a small sample. Some source papers already appear in the graph. Avoid redistributing abstracts. |
| [MAESTRI case profiles](https://github.com/nancycyzl/W2RKG_application/blob/main/data_utils/Maestri_profiles_case1.json) | 23 named entries with waste and resource lists. | Demonstrate directionality. Too small and interconnected to estimate performance across new industries. |

Both repositories display Apache 2.0. Keep code notices and check permissions on embedded and third-party material independently before product training or distribution. The download fingerprint and first audit are in the experiment log.

## Experiment 004 · Inspected on 16 December 2026

| Source | Use | Boundary |
|---|---|---|
| [Davis and Aid historical exchanges](https://github.com/isdata-org/Industrial-Symbiosis-Word-Vectors) | 738 records in the research archive, 239 candidate by-products. Fit and evaluate historical recipient labels across parks. | This snapshot covers only part of [ISDATA](https://isdata.org/). Verify underlying permissions before commercial use or redistribution. |
| [SYMBA v3](https://zenodo.org/records/15703413) | Villanueva-Rey et al., 2025, CC BY 4.0. Index 115 approaches, 26 methodologies and 24 platforms. | Descriptions of initiatives. Check original references before counting exchanges. |
| [Pollution Inventory](https://www.data.gov.uk/dataset/cfd94301-a2f2-48a2-9915-e477ca6d8b7e/pollution-inventory) | England, 2024 and 2025. Fit separate rankings of outgoing codes by industry. © Environment Agency copyright and/or database right 2026. | [Conditional licence](https://www.gov.uk/government/publications/environment-agency-conditional-licence/environment-agency-conditional-licence), internal or personal use, one-year permitted period. Check expiry against acquisition and renew or end use in time. Keep source and outputs private. |
| [Company notes](../experiments/004_evidence/disclosures.json) and eight Japan/EU cases | Two UK company reports plus translated and English illustrations, with original links. | Discovery only. Preserve original terms and distinguish a demonstration, an announcement and a reported use. |

[Reproduction notes](../experiments/004_evidence/REPRODUCE.md) identify the source files. The [next experiment](../experiments/004_evidence/README.md) lists the international sources awaiting independent evaluation.

## Catalogue checks pending row inspection

| Source | Coverage and terms | Decision |
|---|---|---|
| [Cambridge MAESTRI](https://doi.org/10.17863/CAM.12608) | 218.04 KB workbook of cases and exchanges. CC BY-SA 4.0 unless otherwise indicated. | Inspect case IDs, activity descriptions, directions and overlap with the 23 profiles. Keep attribution and review share-alike obligations for adaptations. |
| [Waste Data Interrogator 2025](https://environment.data.gov.uk/dataset/e2d4a331-4272-4040-ac0d-086bd2c88f8d) | [About 6,000 regulated sites](https://www.data.gov.uk/dataset/b90c23d6-3bf7-4e6d-9d7b-304dc2640c27/2025-waste-data-interrogator). Received and removed extracts plus summaries. Environment Agency conditional licence, one year, personal or internal use with sublicensing conditions. | Internal regional context only pending clarification. No public raw map. A facility receipt cannot identify a particular workshop’s offcuts. |
| [Companies House](https://www.gov.uk/guidance/companies-house-data-products) and [ONS SIC](https://www.ons.gov.uk/methodology/classificationsandstandards/ukstandardindustrialclassificationofeconomicactivities) | Live-company snapshots, company numbers, registered offices and activity codes. Record the code version and check product-specific reuse conditions. | Build a private lead list. Verify operating sites independently. Exclude officers and home addresses. Never assign observed flows from SIC alone. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Geographic features under ODbL, including attribution and derivative database conditions. | Use attributed basemaps under the chosen tile provider’s terms. Keep confidential site observations separate. |
| [ReLondon](https://relondon.gov.uk/wp-content/uploads/2023/06/Londons-fashion-footprint_report.pdf) and [UK conversion factors](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026) | Sector-level research and versioned greenhouse gas factors. Check licences on each underlying asset. | Context and scenario calculations only. Record year, vehicle type, units and boundary. |

**Next audit** — Record source, version, checksum, access date, rights, expiry, rows per sheet, exact headers, units, nulls, distinct sites and code versions. Check duplicates across papers, projects and cases. Review a stratified sample of 100 graph relationships with two reviewers. Mark direct reuse, conversion required, property mistaken for output, inadequate evidence or other. Publish disagreement counts and preserve corrections.
