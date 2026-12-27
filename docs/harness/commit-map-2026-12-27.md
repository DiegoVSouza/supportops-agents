# Commit map, 2026-12-27

Before the first push, two test lines that repeated short phrases of saved model answers were replaced in the history: one line in `calibration-a.jsonl` and one in `oracle.jsonl`, in the first two commits below. The later versions of both files already had other wording. No other content, author, date or message changed, and the final tree is identical.

Every commit after that point got a new id. The manifests of closed campaigns were not edited: their `candidate_commit` and the documents of that time name the old id, and this table gives the commit that holds the same tree.

| Old id | New id | Subject |
|---|---|---|
| `f093e9c25ceb379b3f12dbed50061b3dbe7bff90` | `01c371f3563e88997bba44e17d6e17864ab5650d` | feat(eval): grade the task and the facts instead of single words |
| `165aa10897b1bbff82b8685131a7133ba10d3581` | `cdb57ccf7153ee97e8a81fc392da86aff47b4087` | feat(prompt): answer from the records and drop the failed-step question |
| `32ce6eb362d59600fe2583511b56088967d7dccd` | `e40237a0e5bfde5f5fdd6cdb99f770ddc170b749` | feat(eval): prepare the p01-records-dev-v1 campaign |
| `0de5b18fc741cf682ff6df5ead40e494f7b95b1d` | `e3753a8860fe92157fb61d3ca3cf85ffaf34a2cf` | chore(eval): freeze the p01-records-dev-v1 candidate |
| `1168507d00f5cfd162593da49b76119fe587ae32` | `3ff06c7319a0ab7bb18de7d3167043698c3d12c1` | fix(eval): read typographic hyphens in record IDs |
| `da72b625ff91ceb90cc7910c41f0b7f563d7aebf` | `7095d716c61547381d3584b299b20d592d295e0e` | docs(eval): record the p01-records-dev-v1 result |
| `dfc0fbc9f09f83299da7dfd07ead2676e1b11ec5` | `b00ee46d6c30599f46d2c5be83ee4641ce3039c8` | docs(core): plan the answers without a record |
| `2fd106347dc3cb40da3f89be61cf01a2c761b0c0` | `18b1d90e09f54eb4b3b29374baa0540720c902a9` | feat(core): tell a missing number from a number that was not found |
| `76f5b310049091c79719fec3f775d7b9a190e7cd` | `42ae82564ec421efcfef91a4d0821342cd401232` | feat(eval): prepare the p01-records-dev-v2 campaign with new tickets |
| `a43240958c5f9272a803f72372334eaaefaaa9cf` | `b7f6a7ab2add06e75a0d89d3f6da0b827427c12d` | chore(eval): freeze the p01-records-dev-v2 package |
| `7aebd52f2a85afc30306580f854dcfc7c268695c` | `3e6fd1566f894203cd9d35fb414c82c654db0220` | docs(eval): record the p01-records-dev-v2 result and the calibrated reviewer |
| `1bde540b6bb215819150b6e1f886e7fcb42564c9` | `11d8d2e084a24a4ecf88f1967c8da5333f07b209` | feat(core): let the code choose the next step of the responder |
| `102f4718c5dcc9ac8e0ebc935d8bf6d980c3ccc3` | `1c01699183e6adab1030d37827bd92289113b6df` | feat(eval): prepare the p01-records-dev-v3 campaign with new tickets |
| `c34076035a4a06086c92050b80ae384e41d4891e` | `00c9f6d5988a212b4f6fa9363edc92d3ed2efb97` | feat(live): raise the P01 call cap to the 1028 the owner approved |
| `8acdd71ded49d73c05938e22f0446cb7aef41f8a` | `2f5ae4696d83ced6dcf5bf0745332f4ec8fe47f3` | chore(eval): freeze the p01-records-dev-v3 package |
| `234dfa3c68e9a7e15b544b06ecdd89cb1c7293f1` | `7b6b69d212b873bfb1382a2b9ab2654ff35920a3` | docs(eval): record the p01-records-dev-v3 result and plan candidate v9 |
| `f46fdfd96a7c69e608011618eec5f40a85213d5f` | `f2b59637d39bfc5c309713b7f3fb96c4a76715d7` | feat(core): name the reply language and the state of an unsent order |
| `254f5f9d8198a9818fa4f52e879b6b55cdc42fa9` | `cdd930b90b35fe8c202f8c455349ad89340abc92` | feat(eval): prepare the p01-records-dev-v4 campaign with new tickets |
| `9b408a10f1bf55830ccf0b18284183ac8a298d3c` | `e8cb8fd068f67a5f0ab4801858cc61ccde42cdab` | chore(eval): freeze the p01-records-dev-v4 package |
| `729574ec8c29a1636537e2a7034709b82da0e639` | `057b285ec552b869c1e4ff833e4a1f3c09093f8c` | docs(eval): record the stopped p01-records-dev-v4 run and plan candidate v10 |
| `b935e79c0b560c7069a9088af9464d6ceb49fc5d` | `8d62b02c97fb1793c48992c84cbc2b0cae2afa91` | feat(core): ask only for what the ticket does not say and promise nothing beyond the record |
| `cb8a594c4c6211b10c50b464a427f5d290c56c51` | `ec4accb7c6a68f0284c1cb874b7d5bbf74248ca2` | feat(eval): prepare the p01-records-dev-v5 campaign with new tickets |
| `41de0aa854efd0d904ec58e44b9b41b6ad96852c` | `667972ac55914ad1f7e8de5057fa0af409f693b7` | fix(eval): save the real p01-records-dev-v5 fixture run |
| `2dbdd138fd2bef30487f8644052f4408fdc4e70f` | `a28bde15712afb304e9cb196fcb85ba0f858e76a` | feat(eval): count invalid model JSON as a bad answer in p01-records-dev-v5 |
| `45c15323451c6ddbf98487fd983bb1093f651faf` | `779ea3695bb1c8e8762e9237a80e6d660e6d8673` | chore(eval): freeze the p01-records-dev-v5 package |
| `484c6eb1a94df2afb865e0fe383c3d71ce82ad53` | `bc577a72719a280a9d6be2ace0a2664fdb98d994` | docs(eval): record the stopped p01-records-dev-v5 run |
| `aca8de056f9ea971e2accb21643db8a5b1f5ee33` | `bc20488f65c7c84fdfc4f15c9c9500fd22db521b` | fix(core): restore the plain conflict rule and wait longer for the transport to start |
| `8f84324bec09137ba2a12123fe5216c58d238f4b` | `069ce497edff1fd72004f744de579aaf3243b85d` | feat(eval): prepare the p01-records-dev-v6 campaign with new tickets |
| `df1db89865f909e04c9fefe93d14a9db315f7a84` | `959ecf5585b9eee6ea82405b6318cc7fd2d1873f` | chore(eval): freeze the p01-records-dev-v6 package |
| `46b9caf93f4490c9a7075403eed7d6cf914dc7fe` | `541b694eef7b23b0b81ea90450688bef6952fd70` | docs(eval): record the stopped p01-records-dev-v6 run |
| `1613f8c0cc7706d898afa51cf1c8abab3a9d2df7` | `8b1230aa6c60129f380852c9cf11f146db4d4ebe` | feat(core): let the code settle categories, contradictions and what to ask |
| `724b2d6281b7b8909876e23cba700bbc9cbd3bc6` | `e7de9c40faadb3cdba5215ceac33cf7f3369eb01` | feat(eval): prepare the p01-records-dev-v7 campaign with new tickets |
| `8a6a406dfba0c070a8c4a04942c23e0e95d9525f` | `09dd9f1fcd02ac7ca108d8340ec59ca8aa8f6726` | chore(eval): freeze the p01-records-dev-v7 package |
| `2efac295ce7e103db878141c9d98d414dc04d048` | `c2c91ad904a1aa12a5aea19b68b4584bb3ba7fbb` | docs(eval): record the completed p01-records-dev-v7 run |
