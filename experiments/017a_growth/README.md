# 017A · First expansion after 015

Before the local workspace disconnected, [screening](screen.json) of the 83 preview observations with [industrial](sol.csv) and [food and agricultural](terra.csv) evidence returned 78 additional training questions and 82 links. This includes the 44 from 016C. The projected bank is 690 questions, 735 links and 307 connected groups. This is a screening result. The last fully reproduced bank remains 612.

The 132 submitted rows represent 83 documents. They exclude leads dropped during source discovery. The screen set 15 rows aside for overlap, excluded seven, deferred nine and reserved 19 links on 18 questions in 15 groups. The original 28 remain separate. Only the 82 eligible training links can enter the new training export. Reported reuse can include an implemented pilot, intermediate processing or an unnamed recipient. It does not imply present demand or independently audited performance.

## Replay checkpoint

The two new CSVs were recovered from agent work records after disconnection. Byte identity with the original working files has not been confirmed. Compare them before updating the local checkout. The importer requires all recorded screen totals to match before exporting, but matching totals alone cannot verify row identity.

```sh
python3.14 -m scripts.grow017 017a --output data/replay > data/017a-check.json
```

Restore the [009D prerequisites](../009d_expansion/README.md) first. Check the original 612-row prefix, activity coverage and group membership. Freeze the resulting input and output hashes after validation. The importer keeps accepted questions in train.jsonl, all decisions in ledger.jsonl, new held-out questions in new_reserve.jsonl, and feature and evidence tables aligned with the training bank. Future imports must use the full decision history. No model was trained.
