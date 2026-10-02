# GitHub from zero, for yjyu

You'll work in a terminal: git for sharing code, and uv for running the project's Python. The model calls go over the internet to NVIDIA Build, so there are no notebooks to manage and no GPUs to rent. This guide covers the git loop, the one-time setup, and the two things that must never go into git: API keys and large files. Ignore tutorials that open by generating SSH keys; you don't need them. We use the **GitHub CLI** (`gh`), which logs you in through your browser in one step and replaces keys and tokens entirely.

First, the mental model, in three sentences:

- The **repo** (`msyvr/yjyu`) is the shared folder of our code and data, stored on GitHub.
- A **branch** is your own copy of it, where you make changes without touching anyone else's work. `main` is the shared, working version; you never edit `main` directly.
- When your branch's changes are good, you open a **pull request** ("PR") to merge them into `main`, and a teammate or the mentor approves it.

The whole loop is: branch, change files, commit, push, pull request.

## A 20-second terminal orientation

The terminal is a text box where you type a command and press Enter. You're always "in" one folder; commands act on that folder.

- `pwd` prints which folder you're in; `ls` (lowercase L, short for "list") lists what's in it; `cd name` goes into a folder; `cd ..` goes up one.

Open it: on a Mac, the **Terminal** app; on Windows, **Git Bash** (installed with git, below), so these commands match.

## One-time setup

1. **Accept the repo invite:** in the email for the GitHub account you gave the mentor, or at <https://github.com/msyvr/yjyu> while logged in.
2. **Install git, the GitHub CLI and uv:**
   - Mac: [Homebrew](https://brew.sh), then `brew install git gh uv`.
   - Windows: [Git for Windows](https://git-scm.com/download/win), then [GitHub CLI](https://cli.github.com), then uv, from PowerShell:
     ```
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - Check: `git --version`, `gh --version` and `uv --version` each print a version.
3. **Log in to GitHub.** This replaces SSH keys and tokens entirely:
   ```
   gh auth login
   ```
   Answer: **GitHub.com**, then **HTTPS**, then **Login with a web browser**. Copy the one-time code, press Enter, and authorize in the browser.
4. **Tell git who you are:**
   ```
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```
5. **Get your NVIDIA Build key.** Sign in at <https://build.nvidia.com>, open any model page, and click **Get API Key**. If you are under 18, a parent or guardian creates or authorizes the account, per the program's compute policy. The key starts with `nvapi-` and is shown once, so copy it straight into your `.env` file in the next section. Cerebras is the fallback only: don't open an account unless the team switches to it at the end of week 2, and then follow the mentor's guidance on staying in the free tier.

## Clone and set up the project

```
cd ~/Documents
gh repo clone msyvr/yjyu
cd yjyu
uv sync
cp .env.example .env
```

Open `.env` in any text editor and paste your key after `NVIDIA_API_KEY=`. Then:

```
uv run pytest
```

**Check:** `ls` shows `README.md`, `src` and `docs`; `pwd` ends in `/yjyu`; the tests pass.

`uv sync` builds a private Python environment (the `.venv` folder) with the exact package versions recorded in `uv.lock`, so everyone runs the same thing. Run everything through `uv run`, for example `uv run python scripts/run_episode.py`. Never `pip install` into the project. To add a package, run `uv add <package>` and commit `pyproject.toml` and `uv.lock` together.

**Check your key works.** This is the "one call" in week 2's account item:

```
uv run python -c "import os; from dotenv import load_dotenv; from openai import OpenAI; load_dotenv(); c = OpenAI(base_url='https://integrate.api.nvidia.com/v1', api_key=os.environ['NVIDIA_API_KEY']); r = c.chat.completions.create(model='openai/gpt-oss-20b', messages=[{'role': 'user', 'content': 'Say hi'}], max_tokens=1000); print(r.choices[0].message.content)"
```

It prints a short greeting. An authentication error means the key in `.env` is wrong or missing; a 429 error means NVIDIA is busy, so wait a minute and run it again.

## What goes in the repo, and what does not

Nothing commits by itself. Git takes what you `git add`.

**In:** code (`src/`, `scripts/`, `tests/`), the task files and tool labels (`data/`), the episode records (`results/episodes.jsonl`), and docs. These are small text files a teammate can read to see what was done.

**Out, always:**

- **Keys.** `.env` is gitignored; keep every key there and nowhere else: not in code, not in a commit message, not in Slack. If a key ever lands in a commit, revoke it at build.nvidia.com (Settings, then API keys) and make a new one first. Deleting the line and re-committing does not remove it from history.
- **Raw transcripts.** The full text of every run goes under `results/raw/`, which is gitignored, and is uploaded per condition to the team's shared drive folder. Git keeps every version of every file forever, so a large file committed once stays in the history at full size even after you delete it.

### Do not upload files through the GitHub website

The "Add file, Upload files" button on github.com bypasses `.gitignore`, so a key file or a folder of transcripts can land in history and cannot be removed from it. Always commit from your clone. If that's failing, say so in the channel.

## The loop, once, with a tiny change

Do this now so the moves are familiar. Run it from inside the `yjyu` folder.

1. **Branch:**
   ```
   git switch -c yourname/hello
   ```
2. **Make a change.** Create `roll-call-yourname.txt` with one line: your name and your week-2 items. Save it.
3. **See it:** `git status` (your file shows in red).
4. **Stage and commit:**
   ```
   git add -A
   git commit -m "roll call: yourname"
   ```
5. **Push:**
   ```
   git push -u origin yourname/hello
   ```
6. **Open a PR and ask a teammate to review it:**
   ```
   gh pr create --fill --reviewer their-github-username
   ```
   It prints a link. When they approve, merge it.

**Check:** the PR shows at <https://github.com/msyvr/yjyu/pulls>, with a green check from CI after a minute.

## Pull requests and CI

Every push runs **CI** (continuous integration): GitHub runs the style check and the tests on your branch and shows a green check or a red X on the PR. A red X doesn't merge; open the PR's **Checks** tab, read the failure, fix it, and push again. Run the same checks before pushing:

```
uv run ruff check .
uv run pytest
```

Harness code (`src/yjyu/`, `scripts/`) lands only by pull request, reviewed by the other person on Track A. Task files, labels and docs also go through a PR, and any teammate can approve them.

## Day-to-day

Same loop every time, starting from an up-to-date `main`:

```
git switch main
git pull
git switch -c yourname/task-batch-2
# ... edit files ...
uv run pytest
git add -A
git commit -m "clear message about what you did"
git push -u origin yourname/task-batch-2
gh pr create --fill --reviewer their-github-username
```

- **Small branches, frequent commits:** one task per branch, and a commit each time a piece works.
- **If `uv.lock` changed on `main`,** run `uv sync` after `git pull`.

**Do not stop at the push.** A pushed branch is code nobody has been asked to look at. The pull request is what asks, and it is where comments attach to the lines they are about. Open it with `--reviewer`, so the person asked is notified.

## The commands you'll actually use

| Command | What it does |
|---|---|
| `git status` | what's changed and which branch you're on; run it whenever unsure |
| `git switch -c name` | make and move to a new branch (`git switch name` moves to an existing one) |
| `git add -A` then `git commit -m "..."` | save a checkpoint |
| `git push` | upload your branch |
| `gh pr create --fill` | open a pull request into `main` |
| `uv run <command>` | run anything in the project's environment |
| `uv sync` | bring your environment up to date with `uv.lock` |

## If you get stuck

- **`git status` first, always.** Paste its output to the mentor if you're stuck.
- **"I can't push to main":** you're on `main`; make a branch first.
- **"Permission denied" on push:** you haven't accepted the repo invite; see step 1 of One-time setup.
- **`ModuleNotFoundError`:** you ran `python` directly; use `uv run python ...`, or run `uv sync` if a package was just added.
- **Anything else:** copy the exact command and the full error text into the team channel.
