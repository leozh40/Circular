# Data dictionary

| Record | Minimum fields |
|---|---|
| Site and activity | Private site ID, organisation ID, operating area, verified process, source, date, activity code and version. |
| Claim | Subject, relation, object, source ID, evidence kind, date, expiry, reviewer, training permission and publication permission. |
| Lot | Batch ID, site, species, finish, treatment, contamination, moisture if relevant, usable dimensions in mm per group, count, weight in kg, collection window and existing use. |
| Requirement | Receiving site, end use, allowed species, minimum finished dimensions plus machining allowance, defects allowed, quantity, frequency, deadline and budget. |
| Decision | Lot and requirement IDs, evidence available at ranking time, model version, rank, unknowns, status, reason and next review date. |
| Outcome | Separate confirmations, quote, actual costs per party, weight accepted, rejected portion, intended and actual use, date and repeat. |

Store reported, inferred, synthetic and independently verified evidence separately. A dated refusal applies only to that specification and time. Missing replies remain unknown. Transaction records require independent evidence of collection or receipt. Never overwrite the original prediction with the later answer.
