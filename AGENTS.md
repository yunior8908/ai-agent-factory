# AGENTS.md

- This repo is the reference that projects install the software factory from. Don't run `/factory` here.
- `INSTALL.md` lists the files a project gets. `update.py` lists the same files, except `factory/checks.sh`, which belongs to the project. Keep both lists in step.
- `update.py` reads older versions from git history by commit. Never rewrite history on `main`: projects installed from a removed commit can't be updated.
- Keep the credit and license section in `README.md`, and keep `LICENSE`.
- Do not commit API keys, generated output or unused sample files.
- Tests: `python3 -m unittest discover tests`.
