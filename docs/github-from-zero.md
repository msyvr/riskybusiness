# GitHub from zero — the terminal

You'll be in a terminal for everything else in this project (running Python, `pip install`,
Kaggle), so we do git there too — one place, not two. Ignore tutorials that open by generating SSH
keys — you don't need them. We use the **GitHub CLI** (`gh`), which logs you in through your
browser in one step and replaces keys and tokens entirely.

First, the mental model — three sentences:

- The **repo** (`msyvr/ahgv`) is the shared folder of our code, stored on GitHub.
- A **branch** is your own copy of it where you make changes without touching everyone else's
  work. `main` is the shared, working version; you never edit `main` directly.
- When your branch's changes are good, you open a **pull request** ("PR") to merge them into
  `main`; a teammate approves it, it merges, and the branch is deleted. `main` is then the one
  version everyone uses.

The whole loop is: branch → change files → commit → push → pull request. You'll do it once now
with a tiny change, so the moves are familiar before real work rides on them.

## How code moves between teammates

GitHub never shows anyone your work as you type. Each of you has a full copy of the repo on your
own computer, and a change reaches a teammate in three steps:

1. **You commit.** The change is saved in your local copy. Nobody else can see it.
2. **You push.** The commit uploads to your branch on GitHub and shows on github.com. It is on
   nobody else's computer yet.
3. **Your teammate pulls.** The commit downloads into their local copy. Only now can they run it.

Working on code together means each person works locally, pushes small commits often, and tells
the other person when something is ready. A push can be a single small commit.

**Review through a pull request.** Use this when one person writes the code and the other checks
it.

```
git push
gh pr create --fill --reviewer their-github-username
```

Your teammate reads and comments on the PR page on GitHub, and runs your code with
`gh pr checkout <PR number>`. Each fix you push to the same branch shows up in the PR on its own.
When they approve, merge it.

**Take turns on one branch.** Use this when you both write code for the same task. One person edits
at a time.

When you finish your turn:

```
git add -A
git commit -m "what you changed"
git push
```

Then message your teammate with the branch name, what you changed, and that it's their turn.

When you start your turn:

```
git fetch
git switch the-branch-name
git pull
```

If you both edited since the last turn, `git pull` may report a conflict. Stop and paste the
message in the team channel; do not delete either person's changes.

## A 20-second terminal orientation

The terminal is a text box where you type a command and press Enter. You're always "in" one
folder; commands act on that folder.

- `pwd` — print which folder you're in.
- `ls` — list what's in it.
- `cd foldername` — go into a folder; `cd ..` — go up one.

That's all the navigation you need. Open the terminal: on Mac, the **Terminal** app (Cmd-Space,
type "Terminal"); on Windows, use **Git Bash** (installed with git, below) so the commands here
match.

## One-time setup

1. **Accept the repo invite:** check the email for the GitHub account you gave the mentor, or
   go to <https://github.com/msyvr/ahgv> while logged in and accept. You should see the files.
2. **Install git and the GitHub CLI:**
   - Mac: install [Homebrew](https://brew.sh) if you don't have it, then
     `brew install git gh`.
   - Windows: install [Git for Windows](https://git-scm.com/download/win) (this gives you Git
     Bash), then [GitHub CLI](https://cli.github.com).
   - Check both: `git --version` and `gh --version` each print a version number.
3. **Log in — this replaces SSH keys and tokens entirely:**
   ```
   gh auth login
   ```
   Answer the prompts: **GitHub.com** → **HTTPS** → **Login with a web browser**. It shows a
   one-time code; copy it, press Enter, and your browser opens — paste the code, click
   authorize. Done. You never deal with a key or a password again.
4. **Tell git who you are** (goes on your commits):
   ```
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

## Clone the repo (get it onto your computer)

Pick where it should live, then clone:

```
cd ~/Documents
gh repo clone msyvr/ahgv
cd ahgv
```

**Check:** `ls` shows the project's files (you'll see `docs`, and `README.md`). `pwd` ends in
`/ahgv`. You're now "inside" the repo — the commands below all run from here.

## The loop, once, with a tiny change

Do this now so you've done it before it matters. Run these from inside the `ahgv` folder.

1. **Make a branch** (your own copy to work in):
   ```
   git switch -c yourname/hello
   ```
   (e.g. `alisa/hello`). You're now on your branch, not `main`.
2. **Make a change.** In your editor (VS Code: `code .` opens the folder), create a file
   `docs/getting-started/roll-call-yourname.txt` with one line: your name and which stream
   you're taking (Data / Runner / Scoring / Internals). Save it.
3. **See what changed:**
   ```
   git status
   ```
   Your new file shows in red (not yet staged).
4. **Stage and commit** (a commit is a saved checkpoint with a message):
   ```
   git add -A
   git commit -m "roll call: yourname"
   ```
5. **Push** your branch to GitHub:
   ```
   git push -u origin yourname/hello
   ```
6. **Open a pull request:**
   ```
   gh pr create --fill
   ```
   It prints a link. Done — anyone on the team can approve a PR and merge it; for this first one
   the mentor will.

**Check:** the `gh pr create` link works, or your PR shows at
<https://github.com/msyvr/ahgv/pulls>.

**After the merge, close the loop:**

```
git switch main
git pull                 # your merged work comes back to you via main
git branch -d yourname/hello           # delete the merged branch
```

Merging says "this belongs to the project now" — from then on, everyone uses the `main` version,
not a copy from someone's branch. That only works if everyone also **pulls `main` regularly**
(start of each work session), so you're all building against the same code. If you find yourself
copying a file from a teammate's branch, stop — that's the signal it should be merged instead.

## Day-to-day, once you're doing real work

Same loop every time. Start each new task from an up-to-date `main`:

```
git switch main          # go back to main
git pull                 # get everyone's latest
git switch -c yourname/render-images   # new branch for the new task
# ... edit files ...
git add -A
git commit -m "clear message about what you did"
git push -u origin yourname/render-images
gh pr create --fill
```

Two habits that save pain:

- **Never commit secrets.** Make a file named `.gitignore` in the repo root (if it isn't there)
  containing these lines, so a keys file and junk never get uploaded:
  ```
  .env
  secrets.*
  __pycache__/
  *.ipynb_checkpoints
  ```
  Keep your API keys in a file called `.env` (which the above ignores), never in code.
- **Small branches, frequent commits.** One task per branch; commit each time a piece works,
  with a message that says what changed. A focused branch is easy to review; a week of
  everything in one branch is not.

## The six commands you'll actually use

| Command | What it does |
|---|---|
| `git status` | what's changed / what branch you're on — run it whenever you're unsure |
| `git switch -c name` | make and move to a new branch (`git switch name` to move to an existing one) |
| `git add -A` then `git commit -m "..."` | save a checkpoint of your changes |
| `git push` | upload your branch to GitHub |
| `git pull` | download the latest commits on the branch you're on; run it before you start working |
| `gh pr create --fill` | open a pull request to merge your branch into `main` |

## If you get stuck

- **`git status` first, always.** It tells you what branch you're on and what's changed; most
  confusion clears the moment you read it. Paste its output to the mentor if you're stuck.
- **"I can't push to main"** — you're on `main`; make a branch (`git switch -c yourname/thing`).
  You can't push straight to `main`, by design.
- **"I committed on main by accident"** — it's fine, tell the mentor; nothing is lost.
- Anything else: copy the exact command you ran and the full error text into the team channel.
  Getting unstuck on git in week 1 is expected, not a setback.
