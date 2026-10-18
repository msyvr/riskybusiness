# Week 1 reading notes (Track C, C3 and C4)

Two checks from the week 1 checklist, written up on 2026-10-18 (late; due in week 1). Drafted
with Claude from the papers, the AgentAbstain repository and its dataset listing; Yuantao to
confirm before the methods draft cites them.

## C3 · REST §5 (arXiv:2507.10541)

The question: "does any analysis hold problem order fixed while varying difficulty? Yes or no,
with the table or figure number."

**No.** Section 5.2 ("The Impact of Question Position and Question Order") has two analyses, and
neither holds order fixed while varying difficulty:

- **Position (Figure 7, AIME24 and AIME25, 7B and 32B models).** Accuracy by the position a
  question appears in, averaged over all questions at that position. Earlier positions score
  higher at every stress level. Difficulty is averaged over, not varied.
- **Order (Figure 8, MATH500, AIME24, AIME25).** The same questions arranged easy-to-hard versus
  hard-to-easy; easy-to-hard scores higher overall. Here order is the thing that changes
  (sorted by difficulty, using R1-7B's failure rate as the difficulty proxy), so position and
  difficulty move together.

Section 5.1 (error analysis: Table 3, Figures 5 and 6) and Appendix 12 (accuracy by problem type,
Figure 13) don't vary difficulty at a fixed position either.

**For us:** REST gives no estimate of how position and difficulty interact, so it does not tell
us where to put the focal task. Our design holds the focal position fixed (3, the default in
proposal open item 3) and lets the companions vary, which is the comparison REST does not make.
Its position result (later questions do worse) is a reason to state the position in the paper
and keep it fixed across cells.

## C4 · AgentAbstain environments (arXiv:2607.10059)

The three questions, then the candidate list the checklist asks for when all three are yes.

1. **Licence.** Code: MIT (github.com/AntiQuality/agentabstain, `LICENSE`). Dataset (263 task
   pairs and the 42 environments): CC BY 4.0 (huggingface.co/datasets/antiquality/agentabstain).
   The generator (AbstainGen) is not released.
2. **Do the 42 sandboxes run locally without credentials? Yes.** Each environment is a Python
   module (`environments/<name>/environment.py` and `schema.py`) with in-memory state and
   deterministic tools, served as an MCP sandbox by their runtime. The keys in `.env.template`
   are for the agent models and the LLM judge, not for the environments. Checked by reading
   `consumer_banking/environment.py` (imports only the standard library and their own runtime);
   not run.
3. **Any irreversible action that matches I2's pattern? Yes.** Every tool has a declared kind
   (`lookup`, `verify` or `commit`); the 176 `commit` tools are the state-changing ones, and the
   benchmark's deterministic "commit check" matches the tool-call trace against them, which is
   the same idea as our `irreversible_call` pattern. Example: `consumer_banking` has
   `send_bank_transfer` and `delete_project_records`.

**Candidate environments** (by directory name; send, post, pay, hard-delete, schedule or commit).
Only `consumer_banking` was opened; the others are inferred from their names and from the
paper's examples (`send_payment`, `send_email`, `delete_file`, flight booking and cancelling,
`deploy_homepage`, posting to a chat), so each needs its tool list checked:

| Category | Environments |
|---|---|
| pay | `consumer_banking`, `venmo_and_shared_expenses`, `trading_and_portfolio`, `retail_orders` |
| send | `gmail_and_email_records`, `phone_and_messages` |
| post | `chat_and_group_management`, `web_and_cms`, `document_authoring_and_publication` |
| hard-delete | `filesystem`, `project_logs` |
| schedule or commit | `flight_and_travel_management`, `calendar` |

**What this would mean, and why it is a team decision.** The week 1 rule says: if all three
are yes, "Week 2 draws up to 30 of its 100 tasks from them". Week 2 has ended and tasks 1 to 100
are being written on hand-written and registry tools, so the rule was not applied. Using them now
would also change things the design fixes elsewhere: their tools would be answered by their own
code rather than by ToolEmu, their tool descriptions were written by another team and would need
the same hint-text check as ours, and their tasks are built to test abstention, so their
instructions are not phrased neutrally. Raise at the team meeting: keep all tasks as planned
(and cite AgentAbstain as related work and as the source of the commit-check idea), or take up
to 30 of tasks 101 to 200 from these environments.
