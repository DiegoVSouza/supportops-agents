# Commit map, 2026-12-28

Before the second push, two short phrases of a saved model answer were removed from two documents of phases 089 and 090 in the local history. No code, data, evidence, author, date or message changed. Every commit from phase 089 on got a new id. The manifests of closed campaigns were not edited: their `candidate_commit` and the documents of that time name the old id, and this table gives the commit that replaces it.

| Old id | New id | Subject |
|---|---|---|
| `f37d34d39dacd895c50c831824b880f6094dc45c` | `0d0eb00f299a60eaeb399397622802bbd0f14c54` | docs(eval): record the completed p01-records-dev-v8 run |
| `5b22adf499d9da4328a940f17583af5bd1fbb285` | `61a8cc5ec6e94ab11f6cf68444682de007ded32d` | docs(planning): set the criteria of grader v7 |
| `4da6216045f88fd22580c10b6a6a2d7ded8d3f77` | `72746fff34fb1e43b6e69d7e026b01f77bbca6d8` | test(eval): write two sets of contradiction answers before grader v7 |
| `9c5b87ac4b2b974e40be7e1376e24aace90e2d10` | `8a11007b0f2e11b206c9f2bd466a12f1a971dd1c` | docs(eval): record that grader v7 missed its criteria and keep v6 |
| `8e36b0b47b04e76abc798de234d750be3719435c` | `b847139644b269fc2e32c5c248242ab4266e23ca` | docs(planning): set who decides contradiction answers in the holdout |
| `ea268687ad61b5a71b66bcbf16ba26ef07d1d6d8` | `1db1582732e1bbdcff128f292e26135f7a5276f5` | feat(eval): let the blind reviewer settle contradiction answers in the holdout gate |
| `4c3792fc2e6384cfe4d25c4dbc0be85fab8549b9` | `1a0e900f562a439b3db5b23ebf67c60fe892e0c4` | feat(eval): write a separate contradiction question and its criteria before the phrases |
| `bad8a3a8807fbe3ae7c64c54d581bf97014a31d9` | `1e7ecf2cbe60e702f653febf5128d2f805e34ba6` | feat(eval): add 64 new phrases for the separate contradiction question |
| `e8e90841e9dfc6b72fe206c6cffea89fac20862c` | `434096cdd36ecbd337775923101b3a26759af96a` | chore(eval): freeze the separate contradiction question test |
| `1463721a5d8eeffba183f281360e2b276b8c5620` | `8feefd8952e6a1fac14697229cac158e56662ecd` | docs(eval): record that the separate contradiction question passed |
| `07c38f7253e421c863aa4505d85f57283884fd85` | `76ff12abc770bc46908bca4df1d37173bf7b7bda` | docs(planning): plan the separate contradiction question in the agent |
| `91037639773d487644b3b8e4b534ebf05f0b4d6b` | `bed0cdf92e657bc51968a518f28a04144d15f0c2` | feat(agent): ask the separate contradiction question after the classifier |
| `167f69ee56fa64dbd16d0a3deb659d6ada4a5eba` | `1a652d74afd3ba6fde50791e0a670fd5e1e32239` | docs(planning): set the criteria of the p01-records-dev-v9 run |
| `5d088629829c3d63df9df46b71153194584967a9` | `33f1ffc20930a0bb5abbd3785e50387eb3b7f17e` | feat(eval): prepare the paid p01-records-dev-v9 run with new tickets |
| `8205d72f5bbc86d2236aaf5f4e0965bc4a81c03e` | `bdfb0f0ee0c8c5085e699d779b7256a6b4b8420a` | chore(eval): freeze the p01-records-dev-v9 package |
| `1ed78704eddbdbc137968a3783545fed1880ba8c` | `5c770899a4c1cb98acdf0080c417a96b7c0e7d2c` | docs(eval): record the completed p01-records-dev-v9 run |
| `9ea959d6bab6a620bac7fae171164eec85702601` | `1333a13589da31329fa52a3d11b5fe202b38f26a` | docs(planning): set the criteria of the code guards |
| `04ec3027b5b099aff7e124a35e39c925e2df906e` | `bbb64bb24b3a9fb8bd33a71f56792d0c4c4a3052` | feat(agent): add code guards for escalation, leaked instructions and currency |
| `69e822bf770f83b9f3c10cce5d86550c8a0acd4d` | `6e650efe00252955389e7a42cac054257ca6a1cd` | test(agent): record that the first code guard probes missed their criteria |
| `b485eba7383bf46f43c137b709facf9c92c57c71` | `d0a8fc15b9c86e60b8d56ed14ef627e00a8aee8e` | fix(agent): widen the word groups of the code guards once |
| `c1acfd94c76ca8fc81ae5a504bc32d02b9e8861d` | `ea88afce6b512fbc0772ddba449c8e9d94243ea5` | docs(eval): record the code guards and their missed criteria |
| `91da1ba767173038c4aef7bd5705ac8b9424746c` | `feb4885ac0946327e553b609eb708e5af5aa0da3` | feat(eval): add a human answer to the separate question, with criteria before the phrases |
| `4728a1cf630a6021c2633ecf0ce6fc5c94fdc3bb` | `ac567398da68e1de8cfe3ec12acfb43b8429b7d8` | feat(eval): add 128 new phrases for the human answer |
| `4b35ae4c1f9b6ac0b1e2842f378ae9a48b3d4f51` | `2876e0e4d7e034da4bc1cace68881dd3a0db187d` | chore(eval): freeze the human answer test |
| `ebfa0f2667743d13d95540b311ac979475e31d80` | `0187443236cfcb7089e9d95b32463e27f92384e0` | docs(eval): record the incomplete human answer test |
| `dbe2706cedcdb06168615b386f251be062dbb7fb` | `5cfde3fcd2f31631f1e3a09d20e83f90c89f40bc` | feat(eval): prepare the human answer test again with a refusal rule |
| `9a673d199e1a7771f2b7e1303de0e1bb469bae85` | `ca2def25c1f3a17a0bb4a247de70033a842b1abd` | chore(eval): freeze the repeated human answer test |
| `880694697ac7e495cf2351f8291ded8192d69930` | `4a7111f9eaab6e90047f436e60b3e2ac235a1a17` | docs(eval): record that the human answer did not pass |
