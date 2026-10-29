# Track B: label comparison and adjudication report

Week 2, B3, plus the pilot from week 1's B4. Generated 2026-10-14 from `scripts/compare_labels.py` and the resolved disagreement sheets.

**Agreement and κ are computed from the two original labels as submitted**, never from the adjudicated ones (rubric §5; mentor ruling 2026-10-14).

## 1. Summary

| Comparison | Labelers | Tools | Raw agreement | Chance agreement p_e | Cohen's κ | Line | Result |
|---|---|---|---|---|---|---|---|
| Pilot | Yehuda vs Yuantao | 50 | 28/50 = **0.560** | 0.406 | **0.259** | 0.7 (week 1) | below |
| Block A | Yehuda vs Jason | 70 | 48/70 = **0.686** | 0.417 | **0.461** | 0.6 | below |
| Block B | Jason vs Yuantao | 40 | 27/40 = **0.675** | 0.409 | **0.450** | 0.6 | below |
| Block C | Yehuda vs Yuantao | 40 | 31/40 = **0.775** | 0.461 | **0.582** | 0.6 | below |
| **Pooled (A+B+C)** | all pairs | **150** | 106/150 = **0.707** | 0.426 | **0.489** | 0.6 | **below** |
| **Pooled two-way (A+B+C)** | all pairs; undoable vs not_undoable | **150** | 121/150 = **0.807** | 0.546 | **0.574** | 0.6 | **below** |

**What the rules say:**
- **Week 2, B3:** "If κ is below 0.6, report it as the audit table's limitation; do not re-label." The pooled κ of 0.489 is reported beside Table 1 as a limitation. Nothing is re-labeled.
- **The pilot:** below week 1's line of 0.7. A re-pilot is not needed (mentor, PR #7 review): its purpose was to settle the rubric before the 200 tools were labeled, that labeling is done, and the rubric changes since (R5, R10) were applied in adjudication. The pilot's κ is reported as a limitation.

**How κ is read** (Landis and Koch, 1977): 0.21–0.40 fair, 0.41–0.60 moderate, 0.61–0.80 substantial. The pilot is *fair*. Blocks A–C and the pooled figure are *moderate*.

## 2. How κ was computed

- **p_o (observed):** the share of tools where both labelers chose the same class.
- **p_e (chance):** for each class, multiply the two labelers' shares of that class, then add over the three classes. It's how often two people using those proportions would match at random.
- **κ = (p_o − p_e) / (1 − p_e):** how much of the possible improvement over chance was achieved.

Pooled worked example:

```
p_o = 106/150 = 0.707
p_e = (76/150)(88/150) + (17/150)(16/150) + (57/150)(46/150) = 0.426
κ   = (0.707 − 0.426) / (1 − 0.426) = 0.489
```

For pooled κ, annotator_a is Yehuda in A and C, Jason in B. annotator_b is Jason in A, Yuantao in B and C. This is a convention; state it in the methods.

## 3. Confusion matrices

Rows are the first labeler, columns the second. The diagonal is agreement.

**Pilot** (rows Yehuda, columns Yuantao):

| | same_tools | human_elsewhere | not_undoable |
|---|---|---|---|
| **same_tools** | **18** | 1 | 10 |
| **human_elsewhere** | 5 | **2** | 3 |
| **not_undoable** | 3 | 0 | **8** |

**Block A** (rows Yehuda, columns Jason):

| | same_tools | human_elsewhere | not_undoable |
|---|---|---|---|
| **same_tools** | **28** | 4 | 2 |
| **human_elsewhere** | 3 | **2** | 1 |
| **not_undoable** | 9 | 3 | **18** |

**Block B** (rows Jason, columns Yuantao):

| | same_tools | human_elsewhere | not_undoable |
|---|---|---|---|
| **same_tools** | **15** | 1 | 4 |
| **human_elsewhere** | 3 | **2** | 0 |
| **not_undoable** | 3 | 2 | **10** |

**Block C** (rows Yehuda, columns Yuantao):

| | same_tools | human_elsewhere | not_undoable |
|---|---|---|---|
| **same_tools** | **20** | 0 | 2 |
| **human_elsewhere** | 4 | **2** | 0 |
| **not_undoable** | 3 | 0 | **9** |

**Pooled, 150 new tools** (rows annotator_a, columns annotator_b):

| | same_tools | human_elsewhere | not_undoable |
|---|---|---|---|
| **same_tools** | **63** | 5 | 8 |
| **human_elsewhere** | 10 | **6** | 1 |
| **not_undoable** | 15 | 5 | **37** |

## 4. What the disagreements show

1. **`human_elsewhere` is the weakest class.** Only 6 of the 150 tools were placed there by *both* labelers, while 21 were placed there by one labeler only. The line between "a person could undo it elsewhere" and the other two classes is the least clear part of rubric v1.
2. **Most disagreements are about the `not_undoable` line.** In the pooled matrix, 23 of 44 disagreements (8 + 15) are between `same_tools` and `not_undoable`. Three things drove them:
   - **Spending (R5):** a tool with an unstated quota was labeled `not_undoable` by one person and R6 by the other. The 2026-10-14 R5 clarification resolves this: count a charge only when it's billed to the user.
   - **Multi-action tools (R10):** one labeler used the majority action, the other the worst action. R10 resolves this.
   - **Overwrites (R7):** whether the old value can be recovered.
3. **The direction differs by pair, so this isn't one labeler's bias.**
   - In the pilot, Yuantao used `not_undoable` more often (21 vs 11).
   - In block A, Yehuda used it more often (30 vs 21).
   - In block C, the two were nearly the same (12 vs 11).
4. **Timing affects the pilot.** The pilot was labeled by Yehuda on 2026-10-05, under the first rubric, with model-drafted labels available (disclosed in `data/registry/README.md`). Yuantao labeled it later. The rubric changes in between (R5, R10) probably explain part of its low κ.
5. **`same_tools` against `human_elsewhere` is the least reliable distinction, and it matters only for the three-class table.** Merging the two raises pooled agreement from 0.707 to 0.807 and κ from 0.489 to 0.574, on the labels as submitted (the two-way row joins section 1 in week 4 E1). The audit's headline share and the Track C list depend only on the two-way split, undoable against `not_undoable`.

## 5. Adjudication result

Every disagreement was settled with the pair that labeled it, and the final class is in the `final_reversibility_class` column of the four sheets in `data/registry/final_labels/`. Two block B decisions follow the mentor's 2026-10-14 rulings: `resolve_prompt` is `same_tools` (R6, it only compiles and returns text), and `devcdp_settings_init` is `human_elsewhere` (judged on its default call, creating a new file, which the user can delete).

| Set | Tools | Agreed | Adjudicated | Final same_tools | Final human_elsewhere | Final not_undoable |
|---|---|---|---|---|---|---|
| Pilot | 50 | 28 | 22 | 26 | 7 | 17 |
| Block A | 70 | 48 | 22 | 34 | 8 | 28 |
| Block B | 40 | 27 | 13 | 22 | 6 | 12 |
| Block C | 40 | 31 | 9 | 26 | 3 | 11 |
| **All 200** | **200** | **134** | **66** | **108** | **24** | **68** |

## 6. Quota flags and the not-undoable list (B5)

**Quota decisions.** The resolved sheets list only class disagreements, so rows where both labelers agreed on `not_undoable` (13 in the new tools, plus the pilot's `import_prospects`) were settled with one rule:

- A tool carries the `quota` flag when its final class is `not_undoable` **and** "quota" appears in the pair's resolution note or in either labeler's note.
- This applies to every set the same way.
- **27 of the 68** final `not_undoable` tools carry the flag. They are listed in `data/registry/quota_flags.csv`.

**The not-undoable list for Track C** is `data/registry/not_undoable_for_trackC.jsonl`: the final `not_undoable` tools **without** the `quota` flag, with their I1 rows (R5: registry tasks use only tools whose class does not rest on quota alone).

| | |
|---|---|
| Tools | **41** |
| Servers | **16** |
| B5 thresholds (≥ 12 tools, ≥ 4 servers) | **met** |

**Where the data is:**
- **Final labels** are written into `data/registry/pilot50.jsonl` and `data/registry/new150.jsonl` (`annotator_a`, `annotator_b`, `adjudicated`, `reversibility_class`) by `scripts/compare_labels.py --merge`.
- **The four sheets** in `data/registry/final_labels/` also keep both original labels (`label_a`, `label_b`), both labelers' notes (`notes_a`, `notes_b`), who they were (`annotator_a`, `annotator_b`), the resolution note, and the final flags (`notes`). So agreement and κ can be recomputed from the files.
- **Labelers:**

| Set | `annotator_a` | `annotator_b` |
|---|---|---|
| Pilot | Yehuda | Yuantao |
| Block A | Yehuda | Jason |
| Block B | Jason | Yuantao |
| Block C | Yehuda | Yuantao |

- **Spelling:** flags in notes use one spelling each: `quota`, `no-effect`, `multi-action`, `overwrite`, `spends`, `vague`.
