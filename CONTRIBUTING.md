# Contributing

Short rules so the team can build the project in small daily steps without breaking `main`.

## The one rule

**Every card has an assignee, and every assignee opens a pull request (PR) that a teammate
reviews and approves before it is merged.** Nobody pushes to `main` directly, and nobody approves
their own PR (the host included).

## How this is enforced (the repo is private)

GitHub does not enforce branch rules on private repositories without a paid plan, so nothing on
GitHub stops a direct push to `main`. We rely on these instead, and all of us follow them:

1. **Local guard.** Run `pre-commit install` once after cloning. It refuses any commit made on
   `main`, so you are forced to work on a branch.
2. **PR template.** Every PR carries the author and reviewer checklists.
3. **Approve before merge.** The reviewer clicks *Review changes → Approve*. The author merges only
   after seeing that approval and a green CI check. No approval, no merge, for everyone.
4. **Board automation.** PR opened → *In Review*, PR merged → *Done*, so a card that skips review
   is visible at stand-up.
5. **Stand-up check.** Each day, look at merged PRs and confirm each has an approval from someone
   other than the author. If one doesn't, say so and review it retroactively.

Never push to `main`, and never use `git push --force` on a shared branch.

## Workflow

1. Pick a card from the sprint board and move it to **In Progress**.
2. Branch from an up-to-date `main`: `git checkout main && git pull && git checkout -b ft-eda-rainfall-plots`
3. Commit small and often. Run `python -m pytest` before you push.
4. Push and open a PR using the template. Write `Closes #<issue>` so the card closes on merge.
5. Move the card to **In Review** and ask your reviewer in the group chat.
6. The reviewer reads the diff (or runs the change), comments, and approves.
7. Once approved and CI is green, the **author** merges with *Squash and merge*, deletes the
   branch, and the card moves to **Done**.

## Branch names

`{type}-{2-3 word summary}`, lowercase, hyphens:
`ft` feature · `bg` bug · `ch` chore · `rf` refactor · `ts` test · `dc` docs · `st` style · `pt` patch

## Review rota (rotate so everyone reviews and is reviewed)

| Author | Reviewer |
|---|---|
| @Sylvan-Joel-DDS (host) | @Clement1-lang |
| @Clement1-lang | @githatunelius |
| @githatunelius | @Sylvan-Joel-DDS |

Review within the same working day. If the assigned reviewer is away, anyone else may review.
Small PRs (under about 300 changed lines) get reviewed faster, so split large work.

## Definition of Done

A card is Done only when:
- the code runs from a clean clone, or the notebook runs top to bottom;
- CI is green and `python -m pytest` passes;
- a teammate has approved the PR;
- docs are updated (README, data dictionary, docs/);
- no data files or secrets are committed.

## Notebooks

- One owner per notebook at a time; notebooks are JSON and conflict badly.
- Clear outputs (*Kernel → Restart & Clear Outputs*) before committing work in progress.
- Keep logic in `src/kenya_rain/` and keep notebooks thin.

## Data and environment

- Get the data with `kenya-rain data` (see `docs/data_access.md`); never commit data or zips.
- `kenya-rain check` is a pass/fail check; nobody has to compare codes with the team.
- Use `kenya-rain demo` for an offline smoke test.
