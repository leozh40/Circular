# 018A · What changed after adding 121 training examples?

22 December 2026. Compare the original MiniLM neural ranker with 612 and 733 examples. Use the same frozen text vectors, six input features, five seeds, optimiser, schedule and supported-activity rule as 015. Only the training bank changes, including the candidate vocabulary it supplies. No structured properties, identity fields or new model settings enter either fit. Do not read or score any reserve files. Keep 006 as the reference.

## Fixed comparisons

Preserve the five connected-group folds from 013 for the first 612 rows. Assign the 80 new groups independently by sorting their IDs by SHA-256 and taking positions modulo five. Save the fold number for each row in the hash-checked 017B order before scoring. Within each fold, evaluate both models on exactly the same questions. The earlier model trains only on the remaining original rows. The larger one also trains on the remaining additions. Each model excludes all linked rows for training features. The 180 historical questions stay separate and are scored with each entire bank.

Require exact replay of all original ensemble and individual neural seed top fives and best recorded ranks from 013 for both the original 612 and the historical 180. Count every unavailable use as a miss. The primary comparison is paired top-five hits on the same 733 grouped questions. Also report the original 612, new 121 and historical 180 separately. Record first hits, top-ten hits, reciprocal rank through five, seed sensitivity and results by historical family. Separate gains due to newly supported answers from changes on previously supported questions. Report a paired 95% bootstrap interval resampling connected groups. This interval conditions on the fitted models. The groups have informed dataset development and are not an independent final test.

After scoring, measure the opportunity to compare known input properties across folds for a recorded use. This label-dependent diagnostic must never become a feature or filter. Freeze these folds for later comparisons. Do not change the default from this experiment.
