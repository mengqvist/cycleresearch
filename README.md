# cycleresearch

Drop a few files into an existing repo, describe your problem, and let an AI agent work through it autonomously — running experiments, reasoning about results, and keeping a diary of what it tried.

Inspired by [Karpathy's autoresearch](https://github.com/karpathy/autoresearch) and [Donald Knuth's "Claude's Cycles"](https://www-cs-faculty.stanford.edu/~knuth/papers/claude-cycles.pdf): the idea of an idealized researcher cycling through hypotheses, experiments, and conclusions.

## When this works well

Having a clear evaluation method is key for this approach to work. The agent needs a way to know whether an experiment succeeded or failed so that it can update its hypotheses accordingly. This can be as simple as checking for specific output values, optimizing a benchmark, minimizing a loss, or passing a test case. The more specific and objective the evaluation criteria, the better the agent can learn from its experiments.

This approach generally works best with a capable reasoning model and a clear, testable problem specification.

Long context windows can consume credits quickly. It is usually better to restart sessions intermittently rather than keeping one very long-running thread. The state of the investigation will be saved inside files that the agent writes.

---

## Choose how to run

### Option A — VS Code extension (easy, but interrupted)

Open the repo you want to work on in VS Code with the official Claude Code extension and log in to your Claude account. Set up the workflow files and write the question as described in [step 2](#2-choose-and-set-up-a-workflow), then start the agent in the dedicated chat UI. You don't need Docker or the launcher files for this option.

In Manual permission mode, Claude asks before edits and most shell commands. Choose the model and, when supported, its effort level in the model picker. [Claude Code in VS Code](https://code.claude.com/docs/en/vs-code)

### Option B — Claude Code in Docker (fully autonomous)

This runs Claude Code with `--dangerously-skip-permissions`, allowing it to work without interruption. **Run this mode inside a Docker container, never directly on your machine.**

When permissions are skipped, the agent can do anything available to a normal process inside its environment: delete files, overwrite code, install packages, and make network requests. A container limits the exposed filesystem to the mounted project directory and any other resources you explicitly provide.

### Option C — Codex in Docker (fully autonomous)

The Codex launchers provide the equivalent autonomous workflow using a separate Docker image and a dedicated Codex configuration volume. Launchers are provided for Linux and macOS.

Their `run` mode turns off Codex's approval prompts and its own sandbox inside the container. Docker therefore acts as the outer safety boundary. The Linux launcher also offers a `safe` mode that keeps Codex's workspace sandbox enabled while disabling approval prompts.

### Security

These container setups reduce risk, but they are not perfect security boundaries. Container escapes and configuration mistakes are possible.

All four launchers run the agent as an ordinary user without root privileges, block it from gaining them, and limit how many processes it can start. Each launcher keeps the agent’s login, settings and session history in its own Docker volume.

Use a fresh clone or clean Git worktree, remove secrets such as `.env` files, and do not mount your Docker socket, SSH agent, home directory, cloud credentials, or unrelated files. This includes your host’s `~/.claude/` and `~/.codex/` folders: tools on your machine run the hooks and settings stored there, so an agent that can write them can reach outside the container. The launchers use Docker volumes for this reason.

The agent can freely modify everything inside the mounted repository, including files that tools on your machine run automatically, such as `.git/hooks/` and the project’s `.claude/` or `.vscode/` settings. Check those before you commit from the repository or open it in an editor or agent outside the container.

Each launcher’s volume is shared by every project you run with it. Every project is mounted at `/workspace`, so Claude Code files the session history and memory of all your projects under the same project, and the agent in one project can read them. Settings or hooks that an agent writes into the volume also apply to later sessions in other projects.

---

## Install Docker

Options B and C need Docker. You only need to install it once.

### Linux (Debian or Ubuntu)

```bash
sudo apt install docker.io
sudo usermod -aG docker "$USER"
# Log out and back in
```

### macOS

```bash
# Install Docker Desktop from:
# https://www.docker.com/products/docker-desktop/

# Or install it with Homebrew:
brew install --cask docker-desktop

# Launch Docker Desktop from Applications before using Docker commands.
```

Check that Docker works:

```bash
docker run hello-world
```

---

## Set up a target repository

### 1. Copy the runner files

Start in the root of a fresh clone or worktree of the repository you want the agent to investigate. Copy three files from cycleresearch into that root. You need the Dockerfile for your agent, the Bash launcher for your agent and operating system, and `pyproject.toml`. If the target already has a `pyproject.toml`, keep it and merge the dependencies your investigation needs.

| Agent | Dockerfile | Linux launcher | macOS launcher |
|---|---|---|---|
| Claude Code | `Dockerfile.claude` | `run_claude_linux.sh` | `run_claude_mac.sh` |
| Codex | `Dockerfile.codex` | `run_codex_linux.sh` | `run_codex_mac.sh` |

In the target repository, make the launcher you copied executable. For Claude Code on Linux, use the following command.

```bash
chmod +x run_claude_linux.sh
```

The Dockerfile defines the image, the launcher builds and starts it, and `pyproject.toml` declares the Python dependencies installed by `uv sync`.

### 2. Choose and set up a workflow

Choose a version and follow **that version’s README** to set up the target repository. It explains which agent instructions and supporting files to copy, where to put them, and how to write the research question. For a new investigation, start with the current workflow. [Current setup guide](versions/current/README.md) · [All workflow versions](versions/README.md)

### 3. Launch from the target repository

With Docker running, use the script you copied in step 1. Sign in once through the launcher before the first run; the login is stored in the launcher’s Docker volume, not on your host.

- **Claude Code:** `login` opens an ordinary Claude Code session. Sign in, then leave it with `/exit`.
- **Codex:** `login` prints a link and a one-time code. Open the link in a browser on your computer and enter the code.

For example, with Claude Code on Linux:

```bash
./run_claude_linux.sh login   # Authenticate on first use
./run_claude_linux.sh run     # Start a research session
```

By default, `run` builds the image, mounts the target repository at `/workspace`, syncs its Python dependencies, and opens an interactive agent session. Give the agent the starting prompt from your chosen workflow, or ask it to begin the investigation described in your project files. Files it creates in the mounted repository remain there after the session exits.

To run two sessions side by side on the same investigation, start the launcher again from the same folder in a second terminal, after the first session has finished `uv sync`. In the current workflow, each session claims the nodes it works on, so you don't need to tell them about each other.

---

## Launcher reference

### Commands

Pass the command as the first argument, for example `./run_claude_mac.sh shell`. Without one, the launcher runs `run`.

| Command | What it does | Available in |
|---|---|---|
| `login` | Sign in and store the login in the launcher’s volume | All four |
| `run` | Start an autonomous interactive session | All four |
| `shell` | Open Bash inside the container | All four |
| `version` | Print the installed CLI version | All four |
| `status` | Show whether Codex is signed in | Both Codex launchers |
| `login-browser` | Sign in through a browser callback on `localhost:1455` instead of a code | Codex, macOS |
| `safe` | Interactive session without approval prompts, with Codex’s workspace sandbox enabled | Codex, Linux |
| `exec PROMPT` | Run one unattended task and exit | Codex, Linux |
| `exec-safe PROMPT` | Same as `exec`, with Codex’s workspace sandbox enabled | Codex, Linux |
| `doctor` | Run `codex doctor`, which prints a diagnostic report on the Codex install, sign-in, configuration and network | Codex, Linux |

For example, to run one unattended task with Codex on Linux:

```bash
./run_codex_linux.sh exec \
  'Carry out the next research task and record the result according to the project instructions.'
```

The Linux Codex launcher also reads these settings: `CODEX_SEARCH=1` enables Codex’s web search, `SKIP_UV_SYNC=1` skips `uv sync`, `NO_BUILD=1` reuses the existing image, and `PROJECT_DIR=/path` mounts a different project than the current folder. Run `./run_codex_linux.sh help` for the full list.

### Model, effort and CLI version

Each launcher sets these near the top of the script. To change a default, edit the value in that line and launch as usual. To change it for a single run, put the variable before the command, for example `CLAUDE_EFFORT=xhigh ./run_claude_linux.sh run`. The next ordinary run uses the value saved in the script.

| Setting | Claude Code launchers | Codex launchers |
|---|---|---|
| Model | `CLAUDE_MODEL`, default `opus` (the latest Opus) | `CODEX_MODEL`, default `gpt-6.3-astra` |
| Effort | `CLAUDE_EFFORT`, default `high` | `CODEX_REASONING_EFFORT`, default `high` |
| CLI version | `CLAUDE_VERSION`, default `2.1.340` | `CODEX_VERSION`, default `0.179.0` |

For Codex, an empty value leaves the choice to Codex, for example `CODEX_MODEL= ./run_codex_linux.sh run`. If your account does not offer the default model, set `CODEX_MODEL` to one it does. Codex has no name that always means the latest model, so when a newer one comes out, update `CODEX_MODEL` and `CODEX_VERSION` together: a new model usually needs a newer CLI. The current default needs Codex CLI 0.177.1 or later.

A changed CLI version takes effect on the next run, which rebuilds the Docker image with that release. If you set `NO_BUILD=1` for Codex on Linux, run `unset NO_BUILD` first so the launcher can rebuild.

### Resource limits

All four launchers accept optional resource limits for a single run: `MEMORY_LIMIT` (for example `16g`), `CPU_LIMIT` (for example `8`), and `PIDS_LIMIT`, the maximum number of processes and threads (default 4096). For example, `MEMORY_LIMIT=16g ./run_claude_linux.sh run`.
