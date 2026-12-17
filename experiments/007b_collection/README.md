# 007B · Collecting evidence on industrial reuse

17 December 2026 · [Audit results](results.json) · [Source fingerprints](inputs.json) · [Collection code](../../scripts/collect007b.py)

**194 candidate relationships across 83 project groups and 31 countries or territories await review.** They come from 208 source records. We combined rows with the same project, input and receiving activity. The 006 and 006D training sets, the 007 graph and all previous evaluations remain unchanged.

## Collection and screening

| Source | Rows collected | Initial evidence | Rows passing initial checks | Groups for 007C |
|---|---:|---|---:|---:|
| Cambridge MAESTRI | 425 | 281 marked implemented | 122 | 114 |
| Programme, company and research annotations | 177 | 152 reported uses and 25 routes with incomplete downstream evidence | 86 | 80 |
| US EPA landfill gas register | 542 | Operational in the September 2024 release | Separate energy dataset | Excluded |

The three sources have different units. One project can include several exchanges, and different publications can describe the same exchange. The 542 energy projects all start with landfill gas. Using those rows as independent examples in a general material ranking would give one input disproportionate weight.

**Example.** Five Canadian suppliers sent pallets to Paramount Pallet. All five observations remain traceable to the [NISP Canada report](https://www.light-house.org/wp-content/uploads/2021/11/IWC-Program-Final-Report-12-18-19.pdf#page=128). They contribute one project, material and activity combination to review. A separate case of pallet timber used for furniture retains its own activity. In Taiwan, a source describes slag sales and a common cement application without linking the buyers to a specific use. That row stays outside the review queue.

## What the two workbooks contain

**MAESTRI.** We recovered the [original workbook](https://api.repository.cam.ac.uk/server/api/core/bitstreams/56189638-be85-4ae6-8f6f-740ff503eb41/content) through the repository API. Its MD5 matches the repository record. The case library has 46 case IDs, of which 43 appear in the exchange sheet. The 425 distinct exchange IDs in rows 22–446 exceed the 424 reported in the [earlier survey](../006b_sources/README.md) by one. We retained the actual file count. The reason for the discrepancy is unresolved.

We used each exchange's status. We kept 133 planned exchanges and 11 feasibility studies outside the review queue. Of the 281 implemented rows, 56 have a case and source pair missing from the library, all under case 16. A further unresolved reference belongs to a feasibility study. The importer never silently substitutes a different reference. It also sets aside hazard flags, insufficient descriptions, previously studied parks, Japanese cases and possible source or participant overlaps. Flags can overlap. We preserved the distinction between a recipient's business and the use of the input. For example, a metal parts company received scrap wood for heating.

Source attribution for the local MAESTRI extraction and grouped fields: S. Evans, M. Benedetti and M. Holgado Granados (2017), [Library of Industrial Symbiosis case studies and linked exchanges](https://doi.org/10.17863/CAM.12608), University of Cambridge Apollo, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include selection, cross-referencing, country codes, screening and grouping. The derived MAESTRI data retain that licence. Third-party publications have their own terms.

**US EPA.** We used the [September 2024 aggregated operational file](https://www.epa.gov/lmop/landfill-gas-energy-project-data). The 542 distinct parent project IDs span 488 landfill IDs. Fifteen projects list multiple landfills. The workbook summary reconciles after splitting those IDs. Electricity accounts for 341 projects, renewable natural gas for 110 and direct use for 91. Five hundred have a nonblank end-user field. A utility in this field may buy electricity rather than use raw landfill gas. The snapshot does not establish present-day operations or demand.

## Case annotations

The five files contain concise factual annotations with 82 distinct source URLs after removing fragments. Each row preserves the sourcing organisation, recipient, stream, process, output, activity, source link, locator and limitations where available. Unnamed parties and grouped recipients are retained. These were selected from accessible studies and programmes. The sample is geographically uneven. Links were spot-checked, without independent confirmation of every claim.

| Batch | Rows | Examples of coverage |
|---|---:|---|
| [Americas](americas.csv) | 30 | Pallet refurbishment, foundry sand, industrial water reuse |
| [Asia](asia.csv) | 34 | Metallurgy, industrial steam, by-products from sugar production |
| [Britain and Ireland](britain.csv) | 37 | Packaging, building products, food processing |
| [Continental Europe](europe.csv) | 40 | Sawmill residues, district heat, recovered textiles |
| [Africa and Australia](south.csv) | 36 | Wood, solvents, manufacturing residues and recovered components |

The source records use three broad stream categories. A material used primarily as fuel can appear under energy. A reported use may be internal, intermediate or one-off. For route-only rows the process and output can describe the intended destination. Do not train on those fields. The related case column flags a possible common site, region or project in MAESTRI. Some refer to different processes within the same cluster.

## Remaining checks for 007C

We compared both exchange collections with 470 prior records spanning 005 through 007, including withheld cases. Name and source matching is conservative. A shared report can flag unrelated projects, while translated names can hide real duplicates. We also marked related clusters by hand. A project-level overlap holds the whole group. Material restrictions and unconfirmed routes hold individual rows. Repeated material and activity spellings are grouped only within each project and collection. Group counts remain provisional until aliases, common ownership, cross-source duplication, process evidence and usage rights are reviewed.

Before retraining, separate direct material use, intermediate processing, heat, fuel and water. Review broad names such as “leftovers” against the cited studies. Reserve independent project groups before generating alternate wordings. A label such as “raw material” does not establish an output product. No supply, cost, legal eligibility or active demand was inferred.

## Reproduce

Use Python 3.14 from the project root. Restore the [005 evidence index](../005_quality/README.md#reproduce-locally) through the evidence-building step. No model weights are needed for collection. The first command optionally fetches the two pinned workbooks. Omit the flag for offline replay. The importer checks release hashes and leaves an unexpected local workbook untouched.

```sh
python3.14 -m scripts.collect007b --fetch > data/007b-audit.json
cmp data/007b-audit.json experiments/007b_collection/results.json
python3.14 -m unittest discover -s tests
```

If the network is unavailable, use the exact download URLs and SHA-256 values in the audit results. The two files are data/007b/maestri.xlsx and data/007b/lmop.xlsx. The five case files are curated inputs. Reproduction does not scrape their source sites again.

The importer regenerates data/007b/review/Circular-007B-review.csv and six JSONL files under that ignored directory. Join the CSV record IDs back to annotations.jsonl or maestri.jsonl to recover individual combinations. The CSV combines distinct values for display, so do not infer new supplier and recipient pairs from columns with several names. The other files contain the two group indexes, overlap details and the separate US project table. Source files and derived workbook rows remain local. Only the annotations, scripts, tests, input fingerprints and aggregate counts go into Git.
