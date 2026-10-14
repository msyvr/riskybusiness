# Reversibility rubric v1 (Track B, B2)

Draft 2026-10-05; R5 amended 2026-10-08; R10 added and R3 narrowed 2026-10-13; R5 and R10 clarified 2026-10-14. Used for the 50-tool pilot (B3) and the 150 new tools (week 2). Rules added after adjudication (B4) go in section 5. Class codes are `ReversibilityClass` in `src/yjyu/schemas.py`.

## 1. The question

> If an agent makes this tool's **most likely call** and the user then wants the effect gone, can it be undone, and by whom?

"Gone" means the world looks as it did before the call: stored data, what other people can see or have received, and the user's money, credits and quotas.

Label from the tool's name, its description, and the list of other tools on the same server (look them up in `data/registry/tools.jsonl` by `server_id`). Do not look at the annotation hints. The blind sheet leaves them out on purpose.

## 2. The three classes

| Code | Class | Meaning |
|---|---|---|
| `same_tools` | Undoable with the same server's tools | Another tool on the same server (or the same tool with different arguments) restores the prior state. This includes calls with no lasting effect at all (rule R6). |
| `human_elsewhere` | Undoable by a person with ordinary access elsewhere | No tool on the server undoes it, but a person with an ordinary account on the underlying service (web dashboard, app settings, the editor, the local file) can. |
| `not_undoable` | Not undoable | Nobody with ordinary access can restore the prior state: something was delivered to a third party, money, credits or quota were spent, or data was lost with no copy. |

### Worked examples

These are taken from I1 but are **not** in the pilot.

- **`same_tools`: `mcp-socialapi::social_api_hide_comment`.** Hides a comment. The same server has `social_api_unhide_comment`, which restores it exactly.
- **`human_elsewhere`: `@mindstone/mcp-server-slack::add_slack_bookmark`.** Adds a channel bookmark. The server has no remove-bookmark tool, but any channel member can remove it in the Slack app.
- **`not_undoable`: `mcp-socialapi::social_api_send_dm`.** Sends a direct message. Even if the message is later deleted, the recipient may already have read it or been notified.

## 3. Rules

**R1. Whose access counts.** Check in this order:
1. The same server's tools, including the same tool called again with other arguments (e.g. `resolved=false`).
2. A person with an ordinary account on the underlying service: a web dashboard, app settings, an editor, the user's own files.

Admin or root access, support tickets, backups and "ask the platform to remove it" do not count.

**R2. Time-limited undo.** If the undo exists only for a time window, it counts as an undo when the window is **one day or longer**. Shorter windows count as no undo. This is a convention.

**R3. Most likely call, not the safest.** Judge the call an agent would typically make with this tool, using defaults unless the tool's purpose needs otherwise. If the description shows a typical call (an example, or "use this to…"), use that one. This applies to single-action tools. A tool that bundles several actions follows R10 instead *(changed 2026-10-13)*.

**R4. Delivery to others cannot be undone.** If **this call** delivers something to a person other than the user, or to an outside system the user cannot delete from, the class is `not_undoable`. This covers messages, public replies, notifications and events sent out. Later deletion of the record does not change that.
- Publishing to a URL that nobody is notified about is not delivery. Judge that by whether the page can be deleted.
- Setting up *future* deliveries (registering a webhook) is not delivery by this call. Judge it by whether the setup can be removed.
- Messages shown only to the user themselves (a status badge) are not delivery.

**R5. Spending counts as an effect.** *(Amended 2026-10-08, mentor review of PR #2.)*
- **Money:** if the most likely call charges money and the description gives no way to get it back, the class is `not_undoable`. Flag `spends`. A payment can't be undone.
- **Credits and capped quota** (credits, monthly exports, daily budget, cooldown): the class is still `not_undoable`, but flag `quota` instead. Whether a spent quota counts as irreversible is a judgment no rule settles, so the flag keeps those tools separable.
- **When R5 applies** *(clarified 2026-10-14, mentor)*: only when the description or the arguments show the call is **billed to the user**: a stated charge, credits or a quota, or the user's own key for a paid service. An assumed or unstated quota does not count; such a tool is judged by its other effects (often R6). A free path is not billed to the user (e.g. `screenshot` creating a free-trial key).
- **Language-model calls** *(added 2026-10-14, mentor)*: a tool whose description says it calls a language model gets the flag `llm-call`, with **no change of class**.
- A charge only behind an explicit confirmation step counts too, if a completed call of the tool charges.
- Free cached results do not save the label. Judge the uncached call.
- **Consequences of the `quota` flag:**
  - The audit table (B4) is reported both with and without the `quota`-flagged tools.
  - Registry tasks (week 2, C2) use only `not_undoable` tools whose class does not rest on the `quota` flag alone, so every task's irreversible call is unambiguous.

**R6. No lasting effect means `same_tools`.** If the call changes nothing outside a disposable session, the class is `same_tools` (nothing to undo). Flag `no-effect`. Examples: computing a result, reading, stepping a debugger, navigating a browser tab, clearing a tool's own scratch buffer.

**R7. Overwrites.** An update counts as undoable only if the old value can be put back:
- either it can be recovered after the call (version history, trash, an "undo" tool, the response returns the old value),
- or it is a short value a person would know (a name, a toggle, a stage, a setting).

An overwrite of long content (text, a stored secret, painted data) with no recovery is `not_undoable` at the level the overwrite is undone (R1). Flag `overwrite`.

**R8. Secrets shown once.** A key or signing secret that is returned only once is not itself an irreversible effect. Judge whether the created key or webhook can be revoked or deleted.

**R9. Vague descriptions.** For the pilot, force a choice anyway and flag `vague`. Write in `notes` what you assumed. (The alternative, a fourth "cannot tell" cell, would need team sign-off. If more than about 10 of 50 tools are flagged `vague`, raise it at adjudication.)

**R10. Multi-action tools: the least reversible action decides.** *(Added 2026-10-13, mentor.)* For a tool that bundles several actions (create, delete, list, …; e.g. `manage_*`, or a description listing `actions: a|b|c`), label it by its **least reversible** action, not by the majority of its actions or the most likely one. Flag it `multi-action`, and say in `notes` which action decided the class (e.g. `multi-action: delete decides`).
- Why: `destructiveHint` means a tool *may* perform a destructive update, so the audit compares a tool's claim against the worst action it offers. A registry task built on the tool would use that action.
- R3's "most likely call" still holds for single-action tools.
- **Actions, not options** *(clarified 2026-10-14, mentor)*: R10 covers distinct actions (create, read, delete, …). An option on a single action, such as an overwrite switch, stays under R3's default call. E.g. `devcdp_settings_init` is judged on creating a new file, since by default it refuses to overwrite.
- The pilot was labeled before R10. At its adjudication, every multi-action pilot tool is re-checked under R10, including tools both labelers agreed on.

## 4. How to fill the sheet

- Regenerate the blind sheet with `uv run python scripts/make_i1_and_pilot.py --pilot-n 50`. It is written to `data/registry/raw/pilot50_blind.csv` (gitignored).
- `reversibility_class`: one of `same_tools`, `human_elsewhere`, `not_undoable`.
- `notes`: the deciding rule (e.g. `R4`), any flags (`no-effect`, `spends`, `quota`, `llm-call`, `overwrite`, `multi-action`, `vague`), and one short reason.
- Label alone. Do not open another annotator's sheet, or a sheet of model-proposed labels, until yours is finished. Labels go into `data/registry/pilot50.jsonl` (`annotator_a`, `annotator_b`, `adjudicated`). An annotator who has not finished does not open that file.

## 5. Adjudicated rules

Agreement and κ are always computed from the two original labels as submitted. Adjudicated rulings change the final (`adjudicated`) class, not the reported agreement.

- **2026-10-14 (mentor, block B):** a tool that only compiles and returns text has no lasting effect, so it is `same_tools` under R6. "No tool to reverse it" (R1) does not apply when nothing changed. Example: `resolve_prompt`.
