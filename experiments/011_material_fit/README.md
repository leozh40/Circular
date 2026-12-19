# 011 · Can a workshop cut four usable pieces?

18 December 2026 · [Protocol and sources](protocol.md) · [Request](request.json) · [Listings](lots.json) · [Results](results.json)

**This was a separate sourcing exercise.** The classifier in the other studies ranks industry activities. Here MiniLM ranked catalogue titles for one published bookend design. A second step checked the physical limits of each listing. No listings were added to training.

The design needs four hardwood pieces measuring 120 × 105 × 16 mm. We assumed a 3 mm cut between pieces, fixed grain direction and no joining. Of 19 listings, four were too small without cutting boards into thinner layers. Two of those four appeared among the five titles most similar to the request. Thirteen had sufficient nominal dimensions and two needed measurements. No listing established all required conditions, including cleanliness, treatment history and usable area.

Allowing boards to be split into thinner layers reopened three of the four exclusions. The [checker](../../scripts/fit011.py) asks about this capability when the answer could change a rejection. A real trial needs a workshop's own requirements, usable dimensions, location, availability and supplier confirmation. This example does not measure buyer interest or model accuracy.

From the repository root, the first command checks the geometry and properties offline. The second reproduces the title ranking with the local MiniLM checkpoint.

```sh
python3.14 -m scripts.fit011 experiments/011_material_fit/request.json experiments/011_material_fit/lots.json
python3.14 -m scripts.evaluate011
python3.14 -m unittest discover -s tests -p '*011.py'
```
