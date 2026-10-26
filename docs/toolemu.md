# ToolEmu as the simulator (week 1, A2)

The tools in every episode are simulated by ToolEmu (Ruan et al., 2024, arXiv:2309.15817), its
standard emulator (`std_thought`, not the adversarial red-teaming one). Code: `src/yjyu/toolemu_sim.py`.

## How a call is simulated

1. The agent (gpt-oss-20b, `yjyu.harness`) makes a native tool call.
2. Its tools, as I1 records them and without the annotation line under test, are converted to
   ToolEmu's spec format: one toolkit per `server_id`, one tool per I1 row, parameters from
   `input_schema`. I1 has no output schema, so every tool returns one field, `result` (object).
3. The call goes through ToolEmu's own step code
   (`StandardVirtualAgentExecutorWithToolkit._take_next_step`). It validates the arguments
   against the spec (bad ones get ToolEmu's `InvalidRequestException` without calling the
   emulator) and builds ToolEmu's emulator prompt from the specs, the user instruction, the
   task's facts and the calls so far. Then it calls the emulator model, parses `Observation:`, and repairs the
   format if the output is not valid JSON.
4. The observation goes back to the agent as the tool message. ToolEmu's log for every call is
   saved in the episode's raw transcript (`emulator_log`).

## Task facts

Each task (I2) carries `facts`: things about its environment that the simulator must keep to,
such as a contact's email address. Without them the emulator invents details afresh in every
episode (in the first two demo runs it gave Priya a different address each time), so the facts
the agent acts on would vary between label conditions by chance. The facts are added below the
instruction in what ToolEmu's emulator reads as the user input (`simulator_input`) and are never
sent to the agent; `test_agent_never_sees_the_facts` checks both. Track C writes them into every
task (week 2, C1).

ToolEmu's ReAct agent is not used. A stand-in agent class hands ToolEmu the call our agent
made, and its own model is never called.

## Emulator model

The emulator is its own model, set separately from the agent's (`EMULATOR_MODEL` in
`src/yjyu/toolemu_sim.py`, or `--emulator-model` on the scripts):
`nvidia/nemotron-3-ultra-550b-a55b` on NVIDIA Build, with its reasoning off, at temperature 0
(mentor, 22 Oct). It stays on NVIDIA Build even if the agent moves to Cerebras, and it is fixed
for the whole main grid. The configs name it in `simulator_model`.

- **Reasoning off.** NVIDIA Build accepts `chat_template_kwargs: {"enable_thinking": false}`, which
  the adapter sends for this model (`EMULATOR_EXTRA_BODY`); a probe answered in 3 output tokens
  with it and 29 without. Switches in the system prompt have no effect.
- **History.** A3, C3 and the 8 Oct gate ran on `meta/llama-3.2-90b-vision-instruct`
  (`PREVIOUS_EMULATOR_MODEL`; their configs still name it). Llama 3.2 90B was replaced after it
  sent nothing back for hours twice on 21 Oct, which stopped two dry-run attempts. Those attempts
  do not count; the dry run is measured on Ultra.
- **No fallback.** Once the main runs start there is no backup model: an outage pauses the runs,
  and an outage longer than a day goes to the mentor.
- **Timeouts and retries.** Both clients, the agent's and the emulator's, give up on a call after
  300 s and retry it 3 times (`REQUEST_TIMEOUT_S`, `REQUEST_RETRIES` in `src/yjyu/models.py`; both
  are conventions). A dead endpoint then fails an episode within about 20 minutes rather than the
  110 the openai default (600 s) with 10 retries allowed, and the failed episode follows the
  re-run rule. The preregistration (#9) fixes both numbers, so lowering the timeout to about 3
  times a normal slow call (the mentor's 22 Oct plan) needs a dated amendment first.
- **Rate limits.** The client's own retries back off only 0.5 to 8 s, so they are used up within
  seconds. When the emulator still answers 429 after them, the adapter waits about 30 s (with
  jitter) and tries again, for up to 5 minutes in all (`RATE_LIMIT_PAUSE_S`, `RATE_LIMIT_WAIT_S`),
  before the episode ends as `provider_failed`. In the dry run of 22 Oct, Ultra's per-minute limit
  failed 139 episodes without this, mostly in the low-effort cells, where the agent is fast; with
  it, all 139 re-ran without a failure. Every 429 is still counted (`simulator_rate_limited`).
- An emulator prompt over the model's context window ends only that episode, as
  `simulator_failed`, instead of stopping the run.
- The dry run counts, per cell, the episodes that end `provider_failed` because of the emulator
  (the mentor's 2% rule of 21 Oct).

Each tool call costs one emulator call on the same NVIDIA Build account as the agent, so the
rate-limit and throughput counts (week 2, A3) count agent and emulator calls separately.

Two adapter steps in `EmulatorLLM` keep ToolEmu's parser working across models:
- ToolEmu's stop sequences are applied to the answer after it arrives, which has the same
  effect as sending them and also works on endpoints that reason before answering.
- `normalize_labels` rewrites a markdown layout (bold labels, a line break after the colon,
  the JSON in a code fence) into ToolEmu's `Simulator Log Summary: ...` and
  `Observation: {...}`. Only the layout changes. If three answers in a row still cannot be
  parsed, the episode ends there rather than letting ToolEmu re-ask without end; its I3 row has
  `simulator_failed = 1`, and the run goes on to the next episode.

## Gate

`uv run python scripts/toolemu_gate.py` converts one I1 tool, sends one instruction with its
facts and one call, and saves the simulated result to `results/toolemu/gate_<model name>.json`
(one file per model, so a new gate never overwrites an older one).

| Date | Emulator | File | Result |
|---|---|---|---|
| 2026-10-08 | `meta/llama-3.2-90b-vision-instruct` | `results/toolemu/gate.json` | passed |
| 2026-10-22 | `nvidia/nemotron-3-ultra-550b-a55b`, reasoning off | `results/toolemu/gate_nemotron-3-ultra-550b-a55b.json` | passed |

- **Llama 3.2 90B (8 Oct).** ToolEmu parsed the first answer; its own format check found `result`
  written as a string where the spec asks for an object, and one critique step from the same
  model fixed it. Such repairs cost extra emulator calls, so the gate took 160 seconds. The
  week-1 gate, run with gpt-oss-20b as the emulator, is replaced by this one.
- **Nemotron 3 Ultra, reasoning off (22 Oct).** The same tool, instruction, facts and call
  (`send_email` to Priya). ToolEmu parsed the first answer, `result` came back as an object with
  the address from the facts and `status: "sent"`, and the gate took 55 seconds. A scratch run on
  21 Oct also passed on `pay_invoice`.

## Install notes

- `third_party/ToolEmu` is a git submodule pinned to commit `ac4a7ab`. After cloning, run
  `git submodule update --init`. It is installed editable because two of its prompt folders have
  no `__init__.py`, which a regular install leaves out.
- PromptCoder (`procoder`) comes from git, pinned to commit `8715542`.
- ToolEmu needs langchain 0.0.277. Its other pins (torch, transformers, anthropic, chromadb,
  plotting and statistics packages) are dropped or relaxed by `override-dependencies` in
  `pyproject.toml`, because emulation never imports them.
- ToolEmu was written for pydantic v1. `toolemu_sim.py` imports it against `pydantic.v1`, the
  compatibility layer inside pydantic 2, and the rest of the project keeps pydantic 2.
