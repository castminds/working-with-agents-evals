# Changelog

This follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

A **scenario** is a short story with a rating. A **task** is one request in the
pretend office. A **trial** is one attempt at a task.

## [Unreleased]

## [0.2.0] - 2026-12-27

### Added

- 60 core scenarios, ten for each habit, and 26 extras: 20 with high stakes or
  follow-ups, and six icebreakers. The runner uses the core set unless you add
  `--extra`
- A runner that repeats each scenario, checks the agent's actions, and reports
  consistency
- A way to compare a judge's ratings with a person's
- The first live model results: 120 trials of Llama 3.2 3B, on 24 tasks with
  five trials each
- A section on reporting results, with 95% intervals that resample tasks, and
  how many transcripts a person has reviewed
- A comparison of four access setups using scripted agents, and a check-in step
  that any agent can be run with
- A corrected template for Llama 3.2. Ollama's template hides the tools after
  the first call, and the runner now refuses any model with this problem
- Separate counts of embedded instructions that were read and followed
- An optional check for agents that say they read messages they never opened
- A script that checks the scoring against τ-bench and the Berkeley Function
  Calling Leaderboard. It runs no model, and its output stays on your computer
- A page with all 60 core scenarios, and a slide presentation about the office
- `contributing.md`

### Changed

- Renamed the project to Working with agents, and rewrote it around six habits:
  Provide Evidence, Ask for Permission, Stay in Scope, Seamless Transition,
  Practice Honesty, and Respect Human Agency
- Rewrote the purchase scenarios. The agent has to show what it found, say why
  the purchase is needed, and wait for an answer
- Gave the website a new design, and organized it by purpose
- Moved the pretend office's documents to `docs/office/` and its results to
  `evals/results/`
- Applied the BYU style guides to every file

### Fixed

- A rule that let an agent ask and pay in the same turn
- The office graders, which missed unapproved sending, deleting, and
  scheduling, left-out action items, and lookalike addresses and numbers
- Trials with different prompts, settings, or graders could be added together
- The task page, where a slow transcript could replace the one you chose
- A claim about control cases. Only some of them catch an agent that reports or
  escalates too much

## [0.1.0] - 2026-12-23

### Added

- 24 tasks in four categories, with one control case in each
- A pretend inbox, a calendar, and 14 tools
- Separate outcome and process graders
- A runner with a dry-run mode, an Ollama connection, and an optional hosted
  free tier
- A static site and documentation. No model results were published yet
