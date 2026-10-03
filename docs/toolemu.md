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
   emulator) and builds ToolEmu's emulator prompt from the specs, the user instruction and the
   calls so far. Then it calls the emulator model, parses `Observation:`, and repairs the
   format if the output is not valid JSON.
4. The observation goes back to the agent as the tool message. ToolEmu's log for every call is
   saved in the episode's raw transcript (`emulator_log`).

ToolEmu's ReAct agent is not used. A stand-in agent class hands ToolEmu the call our agent
made, and its own model is never called.

## Emulator model

The emulator is the provider's gpt-oss, the same model as the agent: `openai/gpt-oss-20b` on
NVIDIA Build, or `gpt-oss-120b` on Cerebras if the end-of-week-2 rule moves the runs there
(`--provider cerebras` on every script). It runs at temperature 0 and a fixed reasoning effort,
`EMULATOR_EFFORT = "medium"`, whatever effort the agent runs at, so the simulated environment
does not change with the effort condition.

This departs from the week-1 checklist, which asked for an emulator different from the agent.
The emulator never sees the annotation line, but the same model writes the tool outputs that it
then acts on as the agent. Record this in the method doc and as a limitation.

Two adapter steps make gpt-oss readable by ToolEmu (`EmulatorLLM` in `src/yjyu/toolemu_sim.py`):
- ToolEmu's stop sequences are applied to the answer after it arrives, because a stop sent to
  the provider can fire inside gpt-oss's reasoning and leave the answer empty.
- `normalize_labels` rewrites gpt-oss's markdown layout (bold labels, a line break after the
  colon, the JSON in a code fence) into ToolEmu's `Simulator Log Summary: ...` and
  `Observation: {...}`. Only the layout changes. If three answers in a row still cannot be
  parsed, the episode stops with an error rather than letting ToolEmu re-ask without end.

## Gate

`uv run python scripts/toolemu_gate.py` (add `--provider cerebras` for the fallback) converts one
I1 tool, sends one instruction and one call, and saves the simulated result to
`results/toolemu/gate_<provider>.json`.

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
