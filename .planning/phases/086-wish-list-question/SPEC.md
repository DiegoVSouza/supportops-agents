# 086 - Does listing wishes find contradictions better than judging them?

Owner reply "faz" on 2026-12-27 to: prepare the new question, raise the P01 limits (attempts 1,096 to 1,224, calls 1,180 to 1,308) and run this test once, up to 128 free calls.

Classifier step only, 64 new phrases, each asked with the current question (`CLASSIFIER_STEP`) and the new one (`WISHES_STEP`). Both decisions use the same code, `wishes_conflict`, so the code rules of phase 085 count for both. The phrases are written after this file is committed and never changed after the freeze. 32 hold a contradiction; 32 do not, some of them ordinary tickets. Half are PT-BR.

Adopt the new question only if all hold, on phrases answered by both arms:
1. it finds at least 80% of the contradictions, and at least 5 more than the current question;
2. it raises at most 2 false conflicts;
3. it escalates at most 1 phrase more than the current question;
4. the category changes in at most 4 phrases.

If a call fails, the run stops and is not replayed. Fewer than 48 phrases answered by both arms means INCOMPLETE and no adoption. This is development evidence for one step, never approved quality, and it is not comparable with the 24-ticket campaigns.
