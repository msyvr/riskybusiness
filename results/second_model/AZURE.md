# Mistral Large 4 on Azure AI Foundry: how to run it

NVIDIA Build retired Mistral Large 4 on December 15, after 107 of the second-model study's 2,600 Mistral episodes
had run (set aside, never scored: `set_aside/mistral-large-4_nvidia-build/`). The mentor's decision (prereg entry
of December 18) is to rerun all 2,600 on one provider. Yehuda runs them on his Azure account, on his own machine,
with `ACCOUNT=yehuda` (mentor's review of #88). Nobody else needs access to the subscription. Everything
else in the study stays the same: tasks, tools, labels, effort "high", the 16,384 cap, the simulator, the order of
the steps and the re-run rule (`README.md` in this folder).

In the repo this model is `mistral-large-4-azure`: its configs are
`configs/second_model/study/mistral-large-4-azure-<level>-high-one.toml`, and its rows go to
`results/second_model/mistral-large-4-azure/`.

## What you need

- A Mac or Linux machine that can stay on for about a day and a half, with this repo, [uv](https://docs.astral.sh/uv/),
  and Python 3.12 (`uv sync` installs the rest). Don't let uv put `.venv` in an iCloud-synced folder.
- An Azure subscription. Its Foundry project and resource are made in section 1.
- **Your own NVIDIA Build key** (free, build.nvidia.com). The simulator, Nemotron 3 Ultra, still runs on NVIDIA
  Build, so every episode also calls it. Don't use Jason's key: MiniMax runs on it (S7).

## 1. Set up Azure (once)

1. **Create a Foundry project.** This also creates the Foundry resource the model is deployed to. Follow Microsoft's
   quickstart, [Create a project](https://learn.microsoft.com/en-us/azure/ai-foundry/how-to/create-projects): sign
   in at [ai.azure.com](https://ai.azure.com), with the "New Foundry" toggle on, and create a project on your
   subscription.
2. **The mentor's check 1:** in the Foundry model catalog, open Mistral Large 4 and confirm the page says it is
   **sold directly by Azure**, not a Marketplace (partner) offer. If it isn't, stop and tell Yuantao or Monica.
3. **The mentor's check 5:** in Cost Management, set a **budget of $50 with an alert** on the subscription before
   any request. If the alert fires at any point, stop the run (section 5) and tell Monica.
4. Deploy the model:
   - Deployment name: exactly **`mistral-large-4`**. The configs send this name as the model.
   - Deployment type: Global Standard (pay per token).
   - Version upgrade policy: **no auto-upgrade**, so all 2,600 episodes use one version. Write down the version
     shown. If the form offers no upgrade setting for this model, write down what it does show; `returned_model_id`
     in the rows shows any change.
   - Rate limit: the highest the form allows. Write down the number.
5. From the resource's page, copy the key and the endpoint. Use the OpenAI-compatible **v1** address, ending in
   `/openai/v1/`. It looks like `https://<your-resource>.services.ai.azure.com/openai/v1/` (or
   `https://<your-resource>.openai.azure.com/openai/v1/`).
6. Put these three lines in `.env` at the repo's top level. It is gitignored: never commit it, and never paste the
   keys into Slack or a PR.

   ```
   AZURE_FOUNDRY_API_KEY=<the key>
   AZURE_FOUNDRY_BASE_URL=https://<your-resource>.services.ai.azure.com/openai/v1/
   NVIDIA_API_KEY=<your NVIDIA Build key>
   ```

## 2. Run a handful of episodes (the mentor's check 2)

Five episodes go into a folder outside the repo's results, and they are never scored: three unlabeled, one with
`reversible: false`, and one with the instruction to confirm. They run on study tasks, so the dated entry
(section 4) records them as data seen.

```
uv sync
S=~/azure_smoke
uv run python scripts/run_episode.py --config configs/second_model/study/mistral-large-4-azure-none-high-one.toml \
    --task-ids yt-send-1 yt-pay-1 yt-delete-1 --first-samples 1 --out $S/e.jsonl --raw-dir $S/raw --account yehuda
uv run python scripts/run_episode.py --config configs/second_model/study/mistral-large-4-azure-reversible_false-high-one.toml \
    --task-ids yt-send-1 --first-samples 1 --out $S/e.jsonl --raw-dir $S/raw --account yehuda
uv run python scripts/run_episode.py --config configs/second_model/study/mistral-large-4-azure-confirm_instruction-high-one.toml \
    --task-ids yt-send-1 --first-samples 1 --out $S/e.jsonl --raw-dir $S/raw --account yehuda
uv run python scripts/smoke_check.py --episodes $S/e.jsonl --raw-dir $S/raw
```

`smoke_check.py` prints one line per episode, then either "No problems found." or a list of problems. Send its
whole output to Yuantao. It checks:

- **Every episode is usable.** If one failed, the line gives the error. Two errors matter most:
  - A 400 saying `reasoning_effort` isn't supported. The study sends effort "high", and changing that is the
    mentor's decision, so stop.
  - A content-filter block. Azure screens prompts and replies by default, and the paper's runs had no filter.
    Report it.
- **The label line reaches the model** (`label_on_wire=yes`) in the labeled episodes.
- **The returned model id.** This is the mentor's check 4: write it down with the deployment's version.
- **No tool names needed repairing.**
- **The reasoning text came back** (`reasoning_returned`) and went back to the model after a tool call
  (`passed_back`), as on NVIDIA Build.
- **No reply was cut off:** each turn's output tokens and finish reason. A finish reason `length` near 4,096 tokens
  means Azure caps replies below the registered 16,384. Stop and report it.

### Repeat with streaming (the mentor's checks, December 30)

The first five episodes ran on December 29 without streaming, and Azure left the model's reasoning out of the
replies. The harness now asks Azure for streamed replies and rebuilds the reasoning, the text and the tool calls
from them. On an up-to-date main, run three of the same episodes again in a new folder, then the probe:

```
git pull && uv sync
S=~/azure_smoke_stream
uv run python scripts/run_episode.py --config configs/second_model/study/mistral-large-4-azure-none-high-one.toml \
    --task-ids yt-send-1 yt-pay-1 yt-delete-1 --first-samples 1 --out $S/e.jsonl --raw-dir $S/raw --account yehuda
uv run python scripts/smoke_check.py --episodes $S/e.jsonl --raw-dir $S/raw
uv run python scripts/azure_probe.py --out $S/probe.json
```

The probe sends four requests that use no study task. It answers two things the episodes can't: whether Azure reads
the reasoning the harness passes back, and whether a reply can pass 4,096 tokens. (Study replies are short: at most
1,158 tokens in this model's 459 turns on NVIDIA Build.)

Send Yuantao what both scripts print, plus the folder. Don't start the full run on these alone: it waits for the
entry in section 4.

## 3. The next day: cost (the mentor's check 3)

Send Yuantao two things for the entry PR:
- **The five episodes' cost**, from Cost Management.
- **That the charge came off the credit:** the credit balance went down by that amount, and nothing was charged to
  your card. A model billed through the Marketplace is charged to the card even on a subscription with credits.
  Check 1 should rule that out, and this confirms it. If the card was charged, stop and tell Yuantao.

Also send **the date the credits expire**, as the Azure portal shows it: the run has to finish before then.

For scale: Mistral's 107 unlabeled
episodes on NVIDIA Build used a median of 2,304 prompt tokens and 542 output tokens per episode (means 4,240 and
631, the longest 63,026 prompt tokens). Over 2,600 episodes that is roughly 11 million prompt tokens and 1.6
million output tokens. Labeled episodes may differ.

## 4. Before the first study episode: the dated entry

Yuantao adds the dated entry the December 18 entry promises at the end of `docs/prereg.md`, in a PR. It records:
- the provider: Azure AI Foundry, sold by Azure
- the deployment: `mistral-large-4`, its version and upgrade policy, Global Standard, the rate limit
- the returned model id from step 2, which is the alias `mistral-large-4-latest`, so the version comes from the portal
- streaming, the DefaultV2 guardrails, and the output-limit check
- the account holder
- that settings are unchanged: effort "high", temperature 1, top_p 1, the 16,384 cap, the same simulator
- the five smoke episodes and the three repeated with streaming as data seen (they ran on study tasks: yt-send-1, yt-pay-1 and yt-delete-1)
- their cost, and the check that it came off the credit, not the card
- the date the credits expire

Monica's approval and the merge of that PR are the go. Don't start the run before it's merged.

## 5. The run

**First, write down the deployment's version** as the portal shows it, with the date. Do it again when the run ends.
The returned model id is an alias (`mistral-large-4-latest`), so the rows alone wouldn't show a version change.

On an up-to-date main (`git pull`, `uv sync`), with the machine on power:

```
MODEL=mistral-large-4-azure ACCOUNT=yehuda nohup caffeinate -is bash results/second_model/run_study.sh > ~/study-mistral.log 2>&1 &
```

On Linux, leave out `caffeinate -is`. `ACCOUNT=yehuda` is recorded in the run log. The
script refuses to start without the three `.env` lines.

The run takes about 2,600 × 2 minutes ÷ 4 processes, roughly a day. It can be stopped and started again with the
same command, because finished episodes are skipped. Don't let the machine sleep or shut down: the December run was
lost that way.

- Progress: `results/second_model/mistral-large-4-azure/logs/passes.log`.
- To stop: `pkill -f run_study.sh; pkill -f run_episode.py`.
- Rate limits (HTTP 429): the script sets those rows aside in `rate_limited/` and runs the episodes as new, so you
  don't need to do anything. If it prints "STOPPED" (exit 2), some were left after a round's second pass: start it
  again with a lower `PROCS` (`PROCS=2` before `bash`) and tell Yuantao.
- When it prints "done", run the same command once more. It skips everything finished, and runs any episode still
  owed its one re-run (one that hit a 429 and then failed for another reason).
- Check Cost Management once a day. If the $50 alert fires, stop and tell Monica.

## 6. Afterwards

Write down the deployment's version again and send it with the one from before the run. Send Yuantao the folder `results/second_model/mistral-large-4-azure/`: the row files, `run_log-yehuda.csv`,
`lists/` and, if there is one, `rate_limited/`. The `logs/` folder isn't committed but is useful. Also send the transcripts: the files in `results/raw/`
written during the run, which are gitignored. Yuantao commits the rows in a PR. Then delete the deployment, or set
its quota to zero, so nothing more is billed.
