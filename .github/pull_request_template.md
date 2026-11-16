## What and why
<!-- One or two sentences. Link the board card: "Closes #<issue number>" -->
Closes #

## Type
<!-- ft feature · bg bug · ch chore · rf refactor · ts test · dc docs · st style · pt patch -->

## Author checklist
- [ ] Branch name follows `{type}-{2-3 word summary}` (e.g. `ft-eda-rainfall-plots`)
- [ ] `python -m pytest` passes locally and CI is green
- [ ] Notebooks: outputs cleared, and I was the only person editing this notebook
- [ ] Docs/README updated if behaviour or commands changed
- [ ] No data files, `.env`, tokens or large binaries committed
- [ ] Card moved to **In Review** on the board

## Reviewer checklist (someone other than the author)
- [ ] I read the diff (or ran the notebook / command it changes)
- [ ] The change does what the card's acceptance criteria say
- [ ] No leakage of future information into features (if features changed)
- [ ] Comments resolved; I approve this pull request

## Merge gate (author, before clicking merge)
- [ ] A teammate other than me has **approved** this PR (green "Approved" badge)
- [ ] CI is green
- [ ] I will use *Squash and merge* and delete the branch
