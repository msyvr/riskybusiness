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
`src/yjyu/toolemu_sim.py`, or `--emulator-model` on the scripts): `meta/llama-3.2-90b-vision-instruct`
on NVIDIA Build, at temperature 0 (week 2, A5), a different model from the agent. It stays on
NVIDIA Build even if the agent moves to Cerebras. Whichever is used is recorded here and in the
method doc.

**Retries and the backup (mentor, 21 Oct).**
- The emulator's client retries a failed request 10 times (`EMULATOR_RETRIES`), so that NVIDIA's
  gateway 504s in a busy hour don't end episodes. During the dry run of 21 Oct, Llama 3.2 90B sent
  nothing back for hours.
- The dry run counts, per cell, the episodes that end `provider_failed` because of the emulator.
  If more than 2% still fail after the retries (a convention), the emulator is switched before the
  first main episode, never after: it stays fixed for the whole main grid.
- The backup is `nvidia/nemotron-3-ultra-550b-a55b` (`BACKUP_EMULATOR_MODEL`), which is live and not
  early access. The earlier backup, `nvidia/nemotron-3-super-120b-a12b`, was deprecated on 19 Oct.
  The backup runs with its reasoning off: NVIDIA Build accepts
  `chat_template_kwargs: {"enable_thinking": false}`, which the adapter sends for that model
  (`EMULATOR_EXTRA_BODY`). It is used only after it passes the A5 gate
  (`scripts/toolemu_gate.py --emulator-model nvidia/nemotron-3-ultra-550b-a55b`).
- An emulator prompt over the model's context window ends only that episode, as
  `simulator_failed`, instead of stopping the run.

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
facts and one call, and saves the simulated result to `results/toolemu/gate.json`.
Result (2026-10-08, `meta/llama-3.2-90b-vision-instruct`): passed, so the fallback is not used.
ToolEmu parsed the first answer; its own format check found `result` written as a string where
the spec asks for an object, and one critique step from the same model fixed it. Such repairs
cost extra emulator calls, so the gate took 160 seconds; A3's throughput numbers should include
them. The week-1 gate, run with gpt-oss-20b as the emulator, is replaced by this one.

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
