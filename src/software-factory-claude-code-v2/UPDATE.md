# Update an installed software factory

You are a coding agent updating a factory that is already in the user's project.
A script does the safe part. You merge what it can't, check it and report.

## 1. Prepare

- Work when no `/factory run` is active. If the script warns about unfinished
  jobs, ask the user before you apply: running agents would get new scripts
  halfway through a job. Jobs that wait on a person are fine.
- If the project is in git, start from a clean `git status`.
- Clone the reference in full, not shallow, outside the project. The script reads
  the version you installed from its history:

```bash
REF=$(mktemp -d)
git clone https://github.com/yunior8908/ai-agent-factory.git "$REF"
UPDATE="$REF/src/software-factory-claude-code-v2/update.py"
```

## 2. Look, then apply

```bash
python3 "$UPDATE" <project>            # writes nothing
python3 "$UPDATE" <project> --apply
```

If `factory/source.json` doesn't exist, the script asks for `--base <commit>`:
the version the project was installed from. List the candidates with
`git -C "$REF" log --format='%h %ad %s' -- src/software-factory-claude-code-v2`
and take the last one before the install date, or the oldest one if the factory
was installed before all of them.

| Files | What happens |
| --- | --- |
| `factory/dashboard.html`, `factory/bin/serve` | Replaced. If the project changed them, tell the user before you apply. |
| `factory/bin/job`, `gate`, `route`, the skill, the agents | Merged with the project's edits. A file with conflicts is left as it is. |
| `factory/config.json` | Gets missing model prices. Nothing else changes. |
| `factory/checks.sh`, `factory/jobs/`, everything else | Never touched. |

The previous version of every changed file is in `factory/.update/<time>/before/`,
which git ignores.

## 3. Merge the conflicts

The script exits 1 and lists the files with conflicts. Each one is in
`factory/.update/<time>/conflicts/` with markers for the project's version, the
original and the new one.

Merge them into the project's file. Keep what the project changed on purpose, such
as another base branch, several repos or issues that aren't on GitHub, and bring in
what the new version adds. When the two can't both hold, ask the user. Then:

```bash
python3 "$UPDATE" <project> --resolved <path>...
```

Read the files that merged without conflicts too. A clean merge can still be wrong:
new code may compare with `origin/<base_branch>` in a factory that merges locally.

## 4. Verify

1. `factory/bin/job summary` lists the project's jobs without an error.
2. `factory/bin/serve` starts, and the board shows every job in the right column.
   If the project shares the board on the network, start it with `--lan`: without
   it, only this machine can open the board. Restart a server that already runs.
3. `python3 -m json.tool factory/config.json` succeeds.
4. If `AGENTS.md` or `CLAUDE.md` still says `python3 -m http.server` for the board,
   change it to `factory/bin/serve` and http://localhost:8010.
5. A second `python3 "$UPDATE" <project>` lists no file to change.

## 5. Hand over

Show the user the diff, what you merged by hand and how, and anything you left out.
Commit on the current branch if the project is in git. Ask before pushing: jobs
branch from `origin/<base_branch>`.
