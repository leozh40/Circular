# Data sources and permissions

## Files inspected

| Source | Size and fields | Appropriate use |
|---|---|---|
| [W2RKG application data](https://github.com/nancycyzl/W2RKG_application/tree/main/data_utils) | Whole aggregated JSON, 9,968,428 bytes. 33,679 rows with waste, transforming_process, transformed_resource and reference. 686 blank references, 7 blank processes. | Weak evidence for ranking published transformation outputs. Exclude missing provenance. Audit product and property confusion. |
| [Extraction annotations](https://github.com/nancycyzl/W2RKG-construction-with-LLMs/blob/main/extraction_groundtruth.json) | 50 objects containing abstract, reference and lists of waste, process and output terms. | Check extraction on a small sample. Some source papers already appear in the graph. Avoid redistributing abstracts. |
| [MAESTRI case profiles](https://github.com/nancycyzl/W2RKG_application/blob/main/data_utils/Maestri_profiles_case1.json) | 23 named entries with waste and resource lists. | Demonstrate directionality. Too small and interconnected to estimate performance across new industries. |

Both repositories display Apache 2.0. Keep code notices and check permissions on embedded and third-party material independently before product training or distribution. The download fingerprint and first audit are in the experiment log.

## Catalogue checks pending row inspection

| Source | Coverage and terms | Decision |
|---|---|---|
| [Cambridge MAESTRI](https://doi.org/10.17863/CAM.12608) | 218.04 KB workbook of cases and exchanges. CC BY-SA 4.0 unless otherwise indicated. | Inspect case IDs, activity descriptions, directions and overlap with the 23 profiles. Keep attribution and review share-alike obligations for adaptations. |
| [SYMBA v3](https://zenodo.org/records/15703413) | 428.8 kB workbook. CC BY 4.0. European solutions with five readiness dimensions. MD5 a767e01a0fceb00534f40115b9291f24. | Audit actual rows, status and duplicates. Readiness is a weighted assessment, not observed acceptance. |
| [ISDATA](https://isdata.org/) | Case repository, coding tools and data integration. Bulk export, current count and licence unconfirmed. | Ask the maintainers for a versioned snapshot, definitions and rights. |
| [Waste Data Interrogator 2025](https://environment.data.gov.uk/dataset/e2d4a331-4272-4040-ac0d-086bd2c88f8d) | [About 6,000 regulated sites](https://www.data.gov.uk/dataset/b90c23d6-3bf7-4e6d-9d7b-304dc2640c27/2025-waste-data-interrogator). Received and removed extracts plus summaries. Environment Agency conditional licence, one year, personal or internal use with sublicensing conditions. | Internal regional context only pending clarification. No public raw map. A facility receipt cannot identify a particular workshop’s offcuts. |
| [Pollution Inventory](https://www.data.gov.uk/dataset/cfd94301-a2f2-48a2-9915-e477ca6d8b7e/pollution-inventory) | Annual archives covering 2013–2025. Large regulated sites and waste sent off site. [Conditional terms](https://dsp.environment.data.gov.uk/dataset/695ac7e1-d465-11e4-abfc-f0def148f590). | Inspect activity, site, year, code and tonnage before considering a separate industrial output model. Reporting thresholds and transfer sites distort labels. |
| [Companies House](https://www.gov.uk/guidance/companies-house-data-products) and [ONS SIC](https://www.ons.gov.uk/methodology/classificationsandstandards/ukstandardindustrialclassificationofeconomicactivities) | Live-company snapshots, company numbers, registered offices and activity codes. Record the code version and check product-specific reuse conditions. | Build a private lead list. Verify operating sites independently. Exclude officers and home addresses. Never assign observed flows from SIC alone. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Geographic features under ODbL, including attribution and derivative database conditions. | Use attributed basemaps under the chosen tile provider’s terms. Keep confidential site observations separate. |
| [ReLondon](https://relondon.gov.uk/wp-content/uploads/2023/06/Londons-fashion-footprint_report.pdf) and [UK conversion factors](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026) | Sector-level research and versioned greenhouse gas factors. Check licences on each underlying asset. | Context and scenario calculations only. Record year, vehicle type, units and boundary. |

**Next audit** — Record source, version, checksum, access date, rights, expiry, rows per sheet, exact headers, units, nulls, distinct sites and code versions. Check duplicates across papers, projects and cases. Review a stratified sample of 100 graph relationships with two reviewers. Mark direct reuse, conversion required, property mistaken for output, inadequate evidence or other. Publish disagreement counts and preserve corrections.
