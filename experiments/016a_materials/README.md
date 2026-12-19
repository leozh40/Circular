# 016A · What the supplier knows

The [vocabulary and extractor](../../scripts/material016.py) describe family, named composition, physical form, lifecycle stage, treatment, condition, contamination and prior use. Each field is a list of controlled values. An empty list means unknown. Multiple materials can coexist. This is a description of evidence, never certification of purity, suitability or safety.

Only the input stream description enters the extractor. Stop before origin or purpose clauses. Prefer residue identity over the production input for ash, slag and effluent. Keep PET, PVC, HDPE and other grades distinct. “Clean” records a claim. “Untreated” makes no contamination claim. Withhold conflicting or uncertain attributes for review. Preserve literal evidence with zero-based, end-exclusive character offsets into the named input.

The rules were developed using the 612 development descriptions. They are English phrase heuristics, sensitive to terminology, compounds and negation. Do not interpret rule coverage as accuracy. Treat any later comparison on these groups as exploratory. Use independent evidence for a prospective test. Leave unknown fields empty at inference.

Run `python3.14 -m unittest discover -s tests -p 'test_material016.py'` from the repository root.
