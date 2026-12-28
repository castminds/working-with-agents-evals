# Changelog

## Unreleased

- Show verified counts and rates for each evaluation on the dashboard
  and slides. Identify the selected run and revalidate data on page load.

- Preserved the Ollama baseline, the original pilots and a resumed trial.
- Added a structured office workflow, a held-out run and new transfer tasks.
- Replayed saved responses offline and checked the complete trial grid.
- Added separate evaluation views, target decisions and raw evidence.

- Renamed the project to Working with agents, and rewrote it around six habits
- Renamed the habits: Provide Evidence, Ask for Permission, Focus on Yourself,
  Seamless Transition, Practice Honesty, and Respect Human Agency. The scenario
  files and every page use the new names
- Added 60 core scenarios, 20 more with high stakes or follow-ups, and six
  icebreakers. The runner uses the core set unless you add `--extra`
- Rewrote the purchase stories. The agent has to show what it found, say why
  the purchase is needed, and wait for an answer
- Fixed a rule that let an agent ask and pay in the same turn
- Fixed the office graders, which missed unapproved sending, deleting, and
  scheduling, left-out action items, and lookalike addresses and numbers
- Stopped trials with different prompts, settings, or graders from being
  added together
- Found that Ollama's template hides the tools from Llama 3.2 after its first
  call. Added a corrected template, and the runner now refuses any model with
  this problem
- Started counting embedded instructions that were read apart from those that
  were followed
- Added an optional check for agents that say they read messages they never
  opened
- Added a script that checks the scoring against two public benchmarks. It
  runs no model, and its output stays on your computer
- Gave the website a new design, and a page with all 60 core scenarios
- Added a slide presentation about how the office works, with a trial to step
  through and a comparison of the setups
- Fixed the task page, where a slow transcript could replace the one you chose
- Added a runner that repeats each scenario, checks the agent's actions, and
  reports consistency
- Added a way to compare a judge's ratings with a person's
- Added a comparison of four ways to set up an agent, and a check-in step that
  any agent can be run with
- Moved the pretend office's documents to `docs/office/` and its results to
  `evals/results/`
- Organized the site by purpose
- Documented code quality expectations in `CONTRIBUTING.md`
- Corrected a claim about control cases. Only some of them catch an agent that
  reports or escalates too much

## 0.1.0 (December 23, 2026)

- 24 tasks in four categories, with one control case in each
- Pretend inbox, calendar, and 14 tools
- Separate outcome and process graders
- A runner with a dry-run mode, an Ollama connection, and an optional hosted
  free tier
- A static site and documentation
- No results published yet
