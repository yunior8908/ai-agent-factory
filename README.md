# AI Agent Factory

A collection of example projects for building AI agents, agent skills, MCP servers and software factories. Each folder in [`src/`](src/) stands alone, with its own code and setup.

## Installation

You need Git, plus the tools for the project you pick:

- **Node.js 24** for the JavaScript projects. `bookkeeping-agent` needs Node.js 22.
- **pnpm 10** for `minimax-dev-rpg` and `oss-newsletter`.
- **Python 3.12 or later** and [uv](https://docs.astral.sh/uv/) for the Python projects.
- **Godot 4.2 or later** for `cyberpunk-coding-game-kimi-k3`.

### 1. Get the code

Clone everything:

```sh
git clone https://github.com/yunior8908/ai-agent-factory.git
cd ai-agent-factory
```

Or download a single project, for example `eve-pocket-research`:

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/yunior8908/ai-agent-factory.git
cd ai-agent-factory
git sparse-checkout set src/eve-pocket-research
```

### 2. Install a project

There is nothing to install at the root. Go to the project folder, such as `cd src/eve-pocket-research`, and run its install command:

| Projects | Install command |
| --- | --- |
| `claude-code-devtool-kanban-board`, `eve-pocket-research`, `neon-meal-helper-agent`, `neon-notes-app`, `neon-software-factory`, `skybridge-dataset-visualizer`, `vercel-software-factory` | `npm install` |
| `bookkeeping-agent` | `npm install` in `local/` or `cloud/` |
| `pi-agent-fleet` | `npm install` in each folder under `agents/` |
| `minimax-dev-rpg`, `oss-newsletter` | `pnpm install` |
| `agent-identity-introduction`, `decision-models`, `jev-box-and-image` | `uv sync` |
| `jev-system-one-model-python-demo` | `pip install -r requirements.txt` in a virtual environment |
| `gemma-4-local-guide` | `pip install requests` in a virtual environment |
| `cyberpunk-coding-game-kimi-k3` | Open `project.godot` in Godot |

The other projects are guides, agent skills or small examples. Follow the README inside the folder, if it has one.

### 3. Add your keys and run it

Most projects need your own API keys. If the folder has a `.env.example` or `.dev.vars.example` file, it lists the settings to fill in. Then follow the project's README to start it.

## Projects

| Project | What it does |
| --- | --- |
| [`agent-identity-introduction`](src/agent-identity-introduction) | MCP server that searches Google Drive through Descope-managed identity |
| [`agent-md-effectiveness`](src/agent-md-effectiveness) | Placeholder notes on whether AGENTS.md files help coding agents |
| [`amazon-ergo`](src/amazon-ergo) | Runs the Amazon Ergo model in the Pi coding agent through Amazon Bedrock |
| [`bookkeeping-agent`](src/bookkeeping-agent) | Bookkeeping agent built on Pi that records expenses and receipts, in local and cloud versions |
| [`claude-code-devtool-kanban-board`](src/claude-code-devtool-kanban-board) | Single-user Kanban board with a React frontend and an Express backend |
| [`cross-platform-agent-skills`](src/cross-platform-agent-skills) | Reference and demos for agent skills that work across coding agents |
| [`cyberpunk-coding-game-kimi-k3`](src/cyberpunk-coding-game-kimi-k3) | First-person programming game for Godot |
| [`decision-models`](src/decision-models) | Notebook that tries five decision models from different providers |
| [`dry-run-workflow-for-agent-skills`](src/dry-run-workflow-for-agent-skills) | Small example tasks for creating agent skills |
| [`eve-pocket-research`](src/eve-pocket-research) | Research assistant for the phone, built with eve and Next.js |
| [`gemma-4-local-guide`](src/gemma-4-local-guide) | Scripts that send audio, documents and images to a local Gemma model |
| [`google-ai-studio-firebase`](src/google-ai-studio-firebase) | Link to a full-stack app generated with Google AI Studio and Firebase |
| [`hermes-hostinger-webui-memory`](src/hermes-hostinger-webui-memory) | Setup guides for adding a web UI and Honcho memory to a Hermes agent |
| [`hermes-software-factory`](src/hermes-software-factory) | Hermes skill that turns GitHub issues into pull requests |
| [`jev-box-and-image`](src/jev-box-and-image) | Image questions and object detection with the Jev model |
| [`jev-system-one-model-python-demo`](src/jev-system-one-model-python-demo) | Python demo of fast, typed decisions with the Jev model |
| [`literature-review-consensus-mcp`](src/literature-review-consensus-mcp) | Agent skill that writes a literature review, with a sample report |
| [`minimax-dev-rpg`](src/minimax-dev-rpg) | Browser RPG that shows a coding agent solving GitHub issues |
| [`neon-data-branching`](src/neon-data-branching) | Agent skill that gives each Git worktree its own Neon database branch |
| [`neon-meal-helper-agent`](src/neon-meal-helper-agent) | Meal-planning agent that runs on Neon |
| [`neon-notes-app`](src/neon-notes-app) | App with sign-in and an AI chat, using Neon as the backend |
| [`neon-software-factory`](src/neon-software-factory) | Local software factory that gives each job a worktree and a Neon branch |
| [`olares-one-local-ai`](src/olares-one-local-ai) | Scheduled wallpaper generator that runs local models on an Olares One |
| [`oss-newsletter`](src/oss-newsletter) | Newsletter platform with a signup page, welcome emails and a local editor |
| [`pi-agent-fleet`](src/pi-agent-fleet) | Hub agent that delegates work to specialized Pi sub-agents |
| [`skybridge-dataset-visualizer`](src/skybridge-dataset-visualizer) | Dataset explorer as an MCP server and ChatGPT app |
| [`software-engineers-using-coding-agents`](src/software-engineers-using-coding-agents) | Landing page with an email waitlist, used as a coding agent example |
| [`software-factory-claude-code`](src/software-factory-claude-code) | Small software factory built from a Claude Code skill |
| [`software-factory-claude-code-v2`](src/software-factory-claude-code-v2) | Claude Code software factory that works through GitHub issues |
| [`token-savers`](src/token-savers) | Sample dataset for comparing token-saving tools for coding agents |
| [`vercel-software-factory`](src/vercel-software-factory) | Local dashboard that runs coding jobs in Vercel Sandbox |

## Credit and license

This is a modified version of [zazencodes-season-3](https://github.com/zazencodes/zazencodes-season-3) by Alexander Galea (ZazenCodes). It was changed on 2026-12-30: one project, sample files and generated files were removed, and the root docs and install links were rewritten.

Licensed under the [GNU GPLv3](LICENSE). Folders with their own `LICENSE` file keep that license.
