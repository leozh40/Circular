# 011 · Can we rule out unsuitable lots before a workshop makes enquiries?

Use [Axminster's bookend design](https://www.axminstertools.com/blogs/ideas-advice/make-handmade-bookends), step 1, as a proxy for a single workshop order. It calls for four square-ended pieces of any hardwood measuring 120 × 105 × 16 mm. The [request](request.json) adds Circular's solid, clean, untreated conditions. Assume 120 mm follows the grain, a 3 mm saw cut between neighbouring blanks, and one lot per order. Permit planing down, but no rotating, joining or splitting thickness into multiple layers. No extra edge or planing allowance. These are optimistic assumptions for rejecting impossible sizes.

This is a desk study. The E17 workshop has supplied no cut list. Do not apply a geographic filter, infer present availability, send messages, or claim to measure lead quality, accuracy or time saved.

## Candidate selection

Use every row without an explicit out-of-stock badge on the captured [Scottish Wood turning blanks page](https://scottishwood.co.uk/product-category/boards-offcuts/blanks/). Retain distinct sizes with identical titles. Include three additional [ash bundles](https://scottishwood.co.uk/product-tag/ashoffcuts/) with individual dimensions available from the product pages and one [London oak bundle](https://hub.reneematerials.co.uk/products/kiln-dried-oak-offcuts-bundle) sold by weight to test missing measurements. This is a convenience sample selected after inspecting sources and before ranking. Archive the inputs, including uncertainties.

Assume solid hardwood from timber type and catalogue context. Use one board per single item and the largest reported width where a range is given. Leave sizes unknown for packs without individual dimensions. Treat listed dimensions as outer limits. Never guarantee a usable rectangle from the listing. Drying and planing establish neither treatment history nor cleanliness.

## Comparison

1. Rank titles against the fixed query by cosine similarity using the existing frozen MiniLM encoder. Break ties by ID. The historical classifier predicts industries and cannot rank individual boards.
2. Apply the same order to every lot. Separate rejections. Show confirmed fits first, then unresolved lots with sufficient reported dimensions, then those needing measurement. Keep title rank within each tier.
3. Count impossible lots overall and among the first five titles. Report how many have enough nominal dimensions, lack measurements or pass every check. Report zero confirmed if evidence is missing. These are rule outputs, without an independent outcome label.

Keep historical training data, reserved questions and production defaults outside this study. A later trial requires a dated order, location and independently checked supplier answers, including availability. Compare confirmed viable leads and elapsed time to the first one against an unfiltered list on the same orders.
