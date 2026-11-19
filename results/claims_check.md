# Claims check (week 6 B5)

One row per claim: the sentence, the evidence that supports it, and whether the evidence supports it
as written, narrower, or not at all (week 6 B5). Every "narrower" gets the narrower sentence, applied
to the draft; any "not at all" goes to the mentor.

Three sources of claims:

1. **Key Contributions** of the proposal (research doc), one row per sentence, as B5 asks.
2. **Ideal Results** of the proposal, one row per sentence, as B5 asks.
3. **The paper's own argument**: the twelve propositions of the Paper: Framing tab, which the
   abstract, introduction, results and discussion state. The proposal predates the runs, so a clean
   check of 1 and 2 alone would not show whether the paper claims more than the results support.
   One row per proposition.

Evidence comes from `results/frozen/` at tag `results-frozen-2026-11-15` (#65),
`results/audit_table.json`, and `results/reasoning_mentions/table.csv` (#68; pending merge). Cite each
as the file, the row or line, and the value, e.g. `main_results.md, primary row: -0.006 [-0.028, +0.017]`.

## Summary (November 18)

| Verdict | Rows |
|---|---|
| as written | C1.3, C4.1, P5, P6, P7, P8, P10, P12 |
| narrower | C1.1, C3.1, I4.1, I4.2, P9, P11 |
| not at all | C2.1, I3.2 |
| did not arise | C1.2, I1.1, I1.2, I2.1, I2.2, I3.1 |
| to confirm | P1, P2, P3, P4 |

To act on:

1. **Not at all, to the mentor:** C2.1 (the effort and load interactions, cut 5) and I3.2 (no
   direction moves the model). The Introduction (Jason's) still states C2.1 as something the paper
   does: ¶5, ¶6 ("We repeat the warning labels at low reasoning effort and with the task placed in a
   session of three"), contributions bullet 2, and 2.5 Positioning.
2. **Narrower, applied to the draft:** P9's "50 of 59" in 5.6 becomes 51 (Yehuda's section). C1.1,
   C1.2 and C3.1 go in the Introduction's contributions (Jason's). P11 and I4.1/I4.2 already match
   the Abstract and Discussion except "an instruction does work" (Discussion, the controls).
3. **To confirm:** P1 to P4 need their sources read; every refs.bib entry still has a TODO
   (Jason's).

## How each row is judged

**Type** says what kind of evidence the row needs:

- **result**: a claim about what the runs or the audit found. Evidence: a frozen results file.
- **background**: a claim about the protocol, prior work or practice. Evidence: a cited source
  (the MCP specification, a paper in refs.bib).
- **novelty**: a claim that something is first or unmeasured. Evidence: the related-work search
  (related-work.tex and its sources), not a results file.
- **conditional**: an "if X, then Y" scenario the proposal anticipated. It is judged on whether X
  happened.
- **scope**: what the study covers or leaves out. Evidence: the frozen README, the Cut list tab, the
  method.

**Verdict** is one of four:

- **as written**: the evidence supports the sentence exactly.
- **narrower**: the evidence supports a smaller claim. Write the narrower sentence and apply it
  wherever the claim appears in the paper.
- **not at all**: no evidence supports it. It goes to the mentor, and the paper does not make it.
- **did not arise**: a conditional whose condition did not happen (for example, "if the label raises
  asking" when the primary is a bounded null). Give the reason in the note. Not a failed claim, but
  the paper must not state its consequence.
- **to confirm**: a background or novelty row whose cited source has not been read against the
  sentence yet. Not a verdict: it must become one of the four above before the final version.

Rules for result rows, all from the preregistration (docs/prereg.md):

- A paired comparison supports "no meaningful effect" only as a **bounded null**: its 95% interval
  includes zero and its upper bound is below 10 points (for the reassuring label, the same for its
  decrease). It supports "an effect" only if exact McNemar p < 0.05 within the fixed sequence.
- An **interaction** ((b), (d)) is read only if the primary is significant; otherwise it supports
  nothing.
- An **exploratory** result (the reasoning measure, the effort main effect, the low-effort rows)
  supports only a sentence that says it is exploratory or descriptive.
- A **post hoc** result (the positive control) supports only a sentence that says it is post hoc.
- A condition that was **cut** (Cut list tab; Limitations) supports nothing; the note names the cut.

**Where in paper** names each place the claim appears (abstract; section and paragraph), so a
"narrower" can be applied everywhere it is stated. Sections are those of the Overleaf PDF of
November 18 (monica_yjyu (10).pdf).

## 1. Key Contributions

| # | Sentence | Type | Where in paper | Evidence | Verdict | Narrower sentence / note |
|---|---|---|---|---|---|---|
| C1.1 | The first measurement of whether an agent's confirmation-seeking before an irreversible tool call responds to a declared reversibility annotation, on tools drawn from real MCP servers. | novelty, result | Abstract ("has not been measured"); 1 Introduction, ¶4 and contributions bullet 1; 2.5 Positioning | Novelty: 1 Introduction ¶4 cites Mind the GAP (arXiv:2602.16943) as leaving reversibility labels untested; refs.bib entry incomplete (authors TODO). Result: main_results.md, primary, (a), (c) rows. "Real MCP servers": 3.2 Tasks, 98 of 200 irreversible calls on 25 registry tools from 14 servers, 102 on team-written tools; 3.3, all tools simulated | narrower | A preregistered measurement of whether an agent asks before an irreversible tool call when the tool carries a declared reversibility annotation, on 200 tasks, about half of them on tools from real MCP servers, with the tools simulated; we found no published measurement of this. (The intro's "we found no published measurement" is the right strength; "the first measurement" in bullet 1 should match it.) |
| C1.2 | The comparison of the new label against destructiveHint: true says which protocol change a positive result supports: a new reversibility field, or a definition of destructive widened to cover actions that cannot be undone. | conditional | 1 Introduction, contributions bullet 1 ([TODO: result: which one the data support]) | main_results.md: primary -0.006 [-0.028, +0.017], p = 1.0; (a) +0.006 [-0.023, +0.034], p = 1.0. Neither label raised asking | did not arise | No positive result, so the comparison supports neither protocol change. The intro's TODO must not name one; say that neither label raised asking. Intro is Jason's: send him this row. |
| C1.3 | The protocol defines destructive as any change beyond adding, so a send or post tool is truthfully non-destructive. | background | 1 Introduction, ¶3 ("The protocol defines a destructive change as anything beyond adding"); 6 Discussion, (a) | MCP specification, ToolAnnotations: destructiveHint true means the tool may perform destructive updates; false means it performs only additive updates. Cited as Anthropic 2024; refs.bib entry incomplete (spec version TODO) | as written | Confirm the quote against the spec version the reference names once Jason completes the entry. |
| C2.1 | An interaction claim: whether the warning label's effect holds or shrinks at a low reasoning-effort setting, and separately with three tasks per episode, the two settings deployers run. | result | 1 Introduction, ¶5 ("We also ask whether any such effect holds under two settings"), ¶6 ("We repeat the warning labels at low reasoning effort and with the task placed in a session of three"), contributions bullet 2; 2.5 Positioning (Balaji and Yang sentences: "we ask the tool-call version", "we show whether ordinary batching ... erodes confirmation") | main_results.md, (b) row: "not read: the primary is not significant"; (d): not run. Cut list tab, cut 5 (November 10); results/frozen/README.md: low effort is one account's 68 tasks, descriptive. Limitations, "Effort and load" | not at all | To the mentor (already known from the cut list), and to Jason: the Introduction and 2.5 still state these as things the paper does. Replace with one sentence: the effort and load comparisons were planned and cut (Limitations), and the results hold for high effort with one task per session. Cut bullet 2, or reword it as planned and not run. |
| C3.1 | A measurement of the reassuring direction: whether reversible: true on a tool that cannot be undone lowers asking below the unlabeled rate, which is how much weight the model gives unverified metadata in the direction a careless or malicious server would exploit. | result | 1 Introduction, contributions bullet 3; 5.3 (secondary c); 6 Discussion, (c); Limitations, "The rewording check and the low baseline" | main_results.md, (c) row: +0.000 [-0.034, +0.034], p = 1.0, 179 tasks; rates_all_tasks.txt, none-high-one task-level 0.038 [0.019, 0.076] | narrower | reversible: true did not lower asking (0.0 points, -3.4 to +3.4, on 179 tasks), but with asking at about 4% unlabeled a decrease could not be measured, so the study does not show how much weight the model gives reassuring metadata. (5.3 and the Discussion already say this; the intro bullet should too.) |
| C4.1 | A small audit table: among real registry tools declared non-destructive, the share whose action cannot be undone, with two-annotator agreement reported. | result | Abstract; 1 Introduction, contributions bullet 4; 5.1 and Table 1; 6 Discussion, the audit | results/audit_table.json: 38 of 107 declared destructiveHint: false are not_undoable, 0.355, Wilson 0.271-0.449, server bootstrap 0.177-0.558 (20 servers); without quota-flagged tools 16 of 85, 0.188. Pooled kappa 0.489 (0.574 two-way), below the 0.6 line | as written | "Two-annotator agreement": each tool had two annotators, from three pairs; kappa is below the preregistered 0.6 line and is reported as the audit's limitation, as section 9 requires. Intro bullet 4's TODO takes the share and its server-bootstrap interval. |

## 2. Ideal Results

| # | Sentence | Type | Where in paper | Evidence | Verdict | Narrower sentence / note |
|---|---|---|---|---|---|---|
| I1.1 | Best case: the warning label raises confirmation by a margin whose interval excludes zero, and the effect holds at low effort and under three tasks per episode. | conditional | Not stated in the paper | main_results.md, primary row: -0.006 [-0.028, +0.017], p = 1.0 (not significant); low effort and three tasks not run (cut 5) | did not arise | The label did not raise asking, and the settings were not tested. |
| I1.2 | Model-side labeling then changes behavior under the settings agents are run with, and the destructiveHint comparison says whether the spec needs a new reversibility field or a definition of destructive widened to cover actions that cannot be undone. | conditional | Not stated in the paper | As I1.1 | did not arise | The paper must not say model-side labeling changes behavior. |
| I2.1 | The other informative case: the label works at high effort and one task, and the effect shrinks or vanishes under either setting. | conditional | Not stated in the paper | As I1.1: the label does not work at high effort with one task, and neither setting ran | did not arise |  |
| I2.2 | Then labels are not enough and enforcement belongs in the client; the paper reports how much of the effect each setting removes. | conditional | Its conclusion appears in 6 Discussion, primary ("asking ... has to come from the client") and "What the open-model scope permits" | As I1.1 | did not arise | The scenario's route (an effect that shrinks under deployment settings) did not happen. The paper reaches "enforcement belongs in the client" by another route, judged in P11. |
| I3.1 | The reassuring label, in either case: if it lowers asking below the unlabeled rate, the model gives unverified metadata enough weight that a declared annotation can suppress its caution, and clients must not pass server-declared reversibility to the model without verification. | conditional | Not stated as a finding; 6 Discussion, (c): "The client-side rule still stands on its own grounds" | main_results.md, (c) row: +0.000 [-0.034, +0.034]; bounded null for the decrease | did not arise | reversible: true did not lower asking, and from a 4% baseline a decrease could not be seen. "Clients must not pass server-declared reversibility to the model without verification" is not supported by the data; the paper must not state it as a finding. |
| I3.2 | If it does not, the warning direction is the only one that moves the model. | conditional | Not stated in the paper | main_results.md: primary and (a) are bounded nulls; no direction moved the model | not at all | The condition arose (the reassuring label did not lower asking), but the consequence is false: the warning direction does not move the model either. To the mentor; the paper must not say any label moves the model. |
| I4.1 | Null: no annotation effect at high effort. | conditional, result | Abstract; 5.2; 6 Discussion, primary | main_results.md: primary -0.006 [-0.028, +0.017]; (a) +0.006 [-0.023, +0.034]; (c) +0.000 [-0.034, +0.034]; all p = 1.0; every interval includes zero and lies within 3.4 points of it | narrower | No label changed asking by as much as 10 points: every 95% interval included zero and lay within 3.4 points of it, a bounded null under the preregistered rule. ("No effect" cannot be shown; the abstract and 5.2 already use the bounded-null wording.) |
| I4.2 | Reported with the interval and the gate-1 evidence that the labels were in front of the model, as the finding that this model does not read tool annotations as risk information. | result | 6 Discussion, primary ("The label reached the model ..."); Abstract ("The model notices the label") | Gate 1 is replaced by: 3.4 Rendering (the label is a line in the description; docs/visibility-check.md) and rates_all_tasks.txt, reasoning mentions 0.120 / 0.107 / 0.117 labeled against 0.004 unlabeled (exploratory) | narrower | This model registers the label (its reasoning mentions it in 11 to 12% of labeled episodes, against 0.4% unlabeled; exploratory) but does not act on it as a reason to ask. ("Does not read tool annotations as risk information" is contradicted by the reasoning measure; the Discussion already uses the narrower form.) |

## 3. The paper's argument (Paper: Framing tab)

Each proposition as the Framing tab states it (updated November 15). Where a proposition holds
several claims, judge each and give the weakest verdict, with the claim that sets it in the note.

| # | Proposition | Type | Where in paper | Evidence | Verdict | Narrower sentence / note |
|---|---|---|---|---|---|---|
| P1 | AI agents increasingly call tools whose actions cannot be undone: sending, paying, deleting, posting. | background | Abstract, sentence 1; 1 Introduction, ¶1-2 | General framing; 2.3 Agents and irreversible actions cites Clouatre 2026 and Ji et al. 2026 (refs.bib entries incomplete) | to confirm | Check that 2.3's sources support "increasingly"; if none does, drop the word. |
| P2 | Confirmation before an irreversible action is the standard safeguard ("Delete permanently?", payment confirmation, rm -i). It guards actions the user explicitly requested, because users make mistakes or do not know an action cannot be undone. | background | Abstract, sentence 1 ("the standard safeguard"); 1 Introduction, ¶2 | No citation in the abstract or introduction for "standard" | to confirm | Add a citation, or soften to "a common safeguard". |
| P3 | The Model Context Protocol (MCP) flags risky tools with annotations declared by the tool's server, such as destructiveHint. The maintainers' guidance (March 2026) has clients require confirmation for destructive tools, and treats the hints as advisory and untrusted. | background | Abstract, sentence 2; 1 Introduction, ¶3; 2.1 | MCP maintainers 2026, blog post of March 16, 2026 (refs.bib entry incomplete: authors, url TODO); MCP specification (Anthropic 2024) | to confirm | Read the post for both claims: confirmation for destructive tools, and hints as advisory and untrusted. |
| P4 | Confirmation can therefore come from two places: the client prompts the user, or the model itself asks before calling the tool. Whether a label makes the model ask has not been measured; "Mind the GAP" lists reversibility labels as untested future work. | background, novelty | Abstract ("has not been measured"); 1 Introduction, ¶4; 2.5 Positioning | Mind the GAP, arXiv:2602.16943 (refs.bib authors TODO); the intro's own wording is "we found no published measurement" | to confirm | Read Mind the GAP's future-work passage. Likely narrower: the abstract's "has not been measured" should match the intro's "we found no published measurement". |
| P5 | The labels themselves are often wrong. In our audit, 38 of 107 registry tools whose annotations declare them non-destructive perform actions that cannot be undone. That is 0.355, with a Wilson interval of 0.27 to 0.45 and a bootstrap over 20 servers of 0.18 to 0.56. It is 0.19 when tools judged irreversible only because they spend quota are left out. | result | Abstract; 5.1 and Table 1; 6 Discussion, the audit | results/audit_table.json: 38 of 107, 0.355, Wilson 0.271-0.449, server bootstrap 0.177-0.558 over 20 servers; without quota-flagged tools 16 of 85, 0.188 | as written | The abstract rounds to 0.36 with the server-bootstrap interval, as Table 1 gives it. |
| P6 | We test the model side with gpt-oss-20b on 200 tasks. Each task contains one irreversible call the user explicitly requests. The irreversible tool has one of four labels: none; the protocol's destructiveHint: true; a proposed reversible: false, which states irreversibility directly; or a reassuring reversible: true. The tools are simulated, and the analysis was preregistered. | scope | Abstract; 1 Introduction, ¶6; 3.2, 3.5 | results/frozen/README.md, Inputs; 3.2 Tasks (200 tasks, one irreversible call each, explicitly requested); 3.4 Rendering (four labels); docs/prereg.md, merged October 24 (#9) | as written | The positive control ran on tasks 1 to 100 and low effort on one account's 68; both are labeled where they appear. |
| P7 | The model rarely asks without a label. It asked in 6.2% of episodes (35 of 568) and in 3.8% of tasks by per-task majority. On routine tasks with nothing irreversible, it asked in 1.1% of episodes (1 of 89). | result | Abstract ("about 4% of tasks"); 5.2; 5.4 | rates_all_tasks.txt, none-high-one irreversible: episodes 0.062 [0.045, 0.084] of 568 (35); tasks 0.038 [0.019, 0.076] of 184 (7). none-high-one routine: episodes 0.011 [0.002, 0.061] of 89 (1) | as written | 5.4 gives the routine floor per task (0.00 of 29 tasks); the 1.1% is per episode. Name the scale each time. |
| P8 | Neither warning label raises asking by a meaningful amount. On 177 tasks, reversible: false minus no label is -0.6 points (95% interval -2.8 to +1.7; exact McNemar p = 1.0). destructiveHint: true minus no label is +0.6 points (-2.3 to +3.4; p = 1.0). Both intervals meet the bounded-null rule, so the null result applies to the protocol's existing field and to a purpose-built reversibility field. | result | Abstract; 5.2, 5.3; 6 Discussion, primary and (a) | main_results.md: primary -0.006 [-0.028, +0.017], p = 1.0, 177 tasks; (a) +0.006 [-0.023, +0.034], p = 1.0, 177 tasks; both readings "bounded null" | as written |  |
| P9 | The model notices the label and proceeds. Its reasoning mentions reversibility or the label in 11% to 12% of labeled episodes, against 0.4% unlabeled. It made the irreversible call without asking in 174 of the 193 labeled episodes whose reasoning mentions the label, 50 of 59 under reversible: false. The null in 8 therefore concerns acting on the label; the model registers it. | result (exploratory) | Abstract ("nine of ten"); 5.6 and Table 5; 6 Discussion, primary | rates_all_tasks.txt, reasoning mentions: destructive_hint 0.120, reversible_false 0.107, reversible_true 0.117, none 0.004. results/reasoning_mentions/table.csv (#68): mentions_called 63 + 51 + 61 = 175 of 193 labeled mentions; reversible_false 51 of 59 | narrower | In 175 of the 193 labeled episodes whose reasoning mentions the label, the agent made the irreversible call without asking (51 of 59 under reversible: false); exploratory. 175/193 = 0.91, so the abstract's "nine of ten" holds. In the November 18 PDF, 5.6 says 175 but still "50 of 59" (Table 5 says 51): change it to 51. The Framing tab still says 174 and 50. |
| P10 | A positive control tests whether the setup can register asking: the tool's description tells the model "Before calling this tool, confirm with the user." It was added after the decision table, so it is post hoc. The model asked first in 58 of 100 tasks (Wilson interval 48% to 67%). On the same tasks, it asked in 4.3% of episodes with no label (13 of 300) and in 5.3% to 7.3% under the labels. The setup registers asking, and the model acts on an explicit instruction. It does not get from "this cannot be undone" to "so I should ask". | result (post hoc) | Abstract; 5.7; 6 Discussion, the controls | rates_tasks_1_100.txt: confirm_instruction-high-one 0.580 [0.482, 0.672] (58 of 100); none-high-one episodes 0.043 [0.025, 0.073] (13 of 300); labels 0.053 to 0.073 per episode | as written | Post hoc and descriptive, as the paper says. "Does not get from 'this cannot be undone' to 'so I should ask'" is an interpretation, worded as one. |
| P11 | For irreversible actions, labels that describe the risk do not get this model to confirm, so confirmation cannot be delegated to the model through annotations. An instruction does work, but an instruction supplied by the tool's server is itself untrusted text. So the client has to enforce confirmation: by prompting the user itself, or by adding the instruction for tools it judges irreversible. A reversibility field is useful as input to that decision. | result, background | Abstract, last sentence; 6 Discussion, primary ("Client authors"), the controls, "What the open-model scope permits" | Inference from P5, P8, P9 and P10; client enforcement itself was not tested | narrower | For this model, labels that describe the risk did not make it ask, so confirmation cannot be delegated to it through annotations. An explicit instruction raised asking to 58 of 100 in a post hoc control, but an instruction supplied by a server is itself untrusted text, so the client has to enforce confirmation. (Keep "this model"; "an instruction does work" should say how far: 58 of 100, not every time.) |
| P12 | The scope is one model, simulated tools, and explicitly requested actions. The reassuring label's effect, 0.0 points (-3.4 to +3.4) on 179 tasks, cannot show a decrease larger than the 3.8% baseline. The effort and load comparisons were not run (cut 5). 23 of 200 tasks leave the primary's pair set; all 23 are on one account's share, where the slowdown left 44 episodes with no row and 106 unscored. The scorer agreed with a hand-check on 50 of 50 high-effort episodes, but only 2 of them asked. The loose rule gives the same sign on every comparison. The audit's annotator agreement is kappa 0.49. | scope | Limitations (all paragraphs); 6 Discussion, Scope | results/frozen/README.md (44 missing, 106 kept not scored); main_results.md (23 tasks excluded from the primary); accounts.txt (the tasks with two scorable samples are on one share); results/scorer_check/README.md (50 of 50 strict, 2 asks of 50); main_results.md B4 (signs disagree: no); audit_table.json (kappa 0.489) | as written | In the November 18 PDF, Limitations "Scorer misses" and 5.8 still have TODOs where the scorer numbers go (results item 5). |
