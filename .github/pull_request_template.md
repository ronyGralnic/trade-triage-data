## What and why

Closes #

## How I checked it

- [ ] `uv run pytest` is green (coverage floor included)
- [ ] `uv run triage all --synthetic` passes every dbt test
- [ ] If numbers changed: I read the diff of `results/results.json` and ran `triage readme`

## Definition of done

- [ ] Conventional Commit messages, small commits
- [ ] Docs / ADR updated if a decision changed
- [ ] No secrets, no data files except the pinned code lists
