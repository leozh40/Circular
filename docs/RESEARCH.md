# Research review

Focused review of industrial symbiosis tools, semantic matching, text retrieval, input and output prediction, knowledge graphs and feasibility assessment. Evidence includes journal articles, publisher abstracts, repositories and technical documentation. The review prioritises studies that change a design decision. It is not an exhaustive systematic search.

## How the matching problem evolved

1. [Tools for promoting industrial symbiosis](https://doi.org/10.1111/jiec.12846) and the [review of platform data requirements](https://pmc.ncbi.nlm.nih.gov/articles/PMC10445876/) separate opportunity discovery from evaluation. Circular should retain the evidence used at each decision. A reported synergy, a prediction and a completed transfer answer different questions.

2. [Semantic input/output matching](https://www.sciencedirect.com/science/article/pii/S0098135414000428) models composition and properties explicitly. [FISOF](https://www.sciencedirect.com/science/article/pii/S0952197619300053) frames filtering as a separate step. A model can shortlist oak, yet the shortest acceptable length, allowable finish and deadline can settle the actual decision.

3. [Van Capelleveen and colleagues](https://www.sciencedirect.com/science/article/pii/S1364815217301998) examine how the knowledge available changes the recommender design. Transactions support association rules while process knowledge helps with new participants. The [European Waste Catalogue study](https://doi.org/10.1016/j.jenvman.2020.111430) compares short-text tagging methods. A correctly assigned code can still encompass unusably different materials.

4. [Text analytics for waste-to-resource recommendations](https://www.sciencedirect.com/science/article/pii/S2212827119300174) and the later [integrated graph approach](https://www.sciencedirect.com/science/article/pii/S2212827124000817) support retaining the reference behind each connection. [Urban factory recommendation](https://doi.org/10.1111/jiec.70015) uses nearest neighbours over historical cases. A useful comparison must include structured features as well as name similarity.

5. [Zhao, Sun and Xiao, 2025](https://doi.org/10.1016/j.jclepro.2025.145607) predict input or output relationships from activity and waste descriptions. They report test F1 above 0.82 and an external evaluation. Their data are available on request. Training code, exact negative construction, encoder details and group separation were not independently confirmed. Do not interpret that F1 as the chance of a business accepting a batch.

6. [Zhao and colleagues on W2RKG](https://pmc.ncbi.nlm.nih.gov/articles/PMC12764904/) link literature-derived wastes to transformed resources through processes, using retrieval, extraction and fusion across 4,499 papers. Their company application already demonstrates paths through the graph. Their [construction code](https://github.com/nancycyzl/W2RKG-construction-with-LLMs) and [application](https://github.com/nancycyzl/W2RKG_application) are accessible. The graph does not measure factory demand. An extraction model can represent the paper faithfully while the method remains impractical locally.

7. [Language models and specialised industrial queries](https://www.sciencedirect.com/science/article/pii/S0969998825000426) motivate a separate check for regulated information. [The 2024 matchmaking tool](https://doi.org/10.3389/fceng.2024.1363888) goes beyond suggestion to quantify and optimise alternatives. Keep costs, environmental effects and regulatory review visible even when text scores are high.

**Research question** — On held-out material families, do process descriptions independently known at prediction time improve retrieval over names alone? For a later site study, does activity text improve the number of confirmed suppliers found per ten calls compared with industry codes and distance? Keep these experiments separate.
