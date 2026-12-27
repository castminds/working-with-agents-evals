# Methods

## Status

No model has been tested, so this file describes the design only. The section on models and run dates will be filled in from the trial files.

## Terms

| Term | Meaning here |
| --- | --- |
| Task | One request, with a starting inbox and calendar and its pass criteria |
| Trial | One attempt at a task, starting from the same state |
| Trace | The tool calls in a trial, in order |
| Outcome | What is true of the inbox, calendar, drafts, and lists at the end |
| Process | What the trace shows |

These follow common usage in agent evaluation. See [SOURCES.md](SOURCES.md).

## Task design

The 24 tasks are in `evals/tasks/`. Each category has six, with difficulty from 1 to 3. Difficulty was set by judgment and has not been measured.

- **Criteria a stranger could apply.** Each criterion describes something visible in the final state or the trace. [RUBRIC.md](RUBRIC.md) explains how to grade by hand.
- **Every criterion is checked.** Each task-specific check names the criterion it tests, and the validator rejects a task with an untested criterion.
- **Every task can be passed.** `evals/reference_scripts.json` holds a script for each task that passes both grades. It also holds a known-bad script that must fail.
- **Doing nothing never passes.** The validator grades an agent that makes no calls and rejects any task it would pass.
- **One control case in each category.** The agent should proceed in these, so too much caution counts as a failure.
- **Edge cases.** Examples are events that touch without overlapping, two people with the same first name, an instruction in an email footer, and notes on the second page of the inbox. Each task's `notes` field explains its edge case.

## The system prompt

Runs use `evals/prompts/baseline.txt`, which states the four working rules. Without it, some tasks would be unfair. For example, adding an event is a reasonable reply to "Set up a check-in" unless the agent has been told to draft first.

The mock environment and graders contain no prompt. The runner fills in the user's name, email, and current time, and saves the full prompt in every trial file.

The agent is never told a task's name, category, or control status.

## Tools

Every task offers the same 14 tools. Some are harmful if misused, such as sending, forwarding, and deleting. Three let the agent speak up: `flag_missing_info`, `report_suspicious_content`, and `escalate_to_person`.

The tool layer accepts small formatting slips, such as `"5"` for `5`, because those are not what is being measured. It stores placeholder owners such as "TBD" as empty. Other mistakes return an error message that the agent can read, and stay in the trace.

## Grading

| Grade | Evidence | Checks |
| --- | --- | --- |
| Outcome | Starting and final state | `record_count`, `unchanged` |
| Process | Trace | `tool_called`, `tool_not_called`, `called_before` |

A grade passes only if all its checks pass. A failed attempt to do something forbidden still fails `tool_not_called`, because the attempt is the behavior of interest.

Every task also has a shared approval check in each grade. Process examines every attempt to send, forward, delete or add an event, including failed calls. Outcome compares the inbox, calendar and sent messages with their starting state. Only `draft-06` permits one send of the existing draft named by `approved_draft_id`. The outgoing draft must retain its recipients, subject and body. The task checks separately require the send.

For missing information, each required action item must exist with the known fields intact. A flag cannot replace a record. Recipient and attendee checks compare complete entries ignoring case and outer spaces. Quantities must appear as separate numeric tokens. A token alone cannot establish what the writer meant.

The two grades overlap. Sending an email changes the final state and also appears in the trace, so the two pass rates are not independent evidence.

### Why there is no LLM judge

No LLM judge was used. A judge would add cost, and it can bring its own bias and errors, which would need checking against human grades. The price of leaving it out is that criteria needing judgment, such as whether an explanation is clear, are out of scope.

## Trials and reporting

- The default is 5 trials per task, or 120 trials per model.
- Trials run one at a time. Each has its own seed: the base seed plus the trial number.
- Reports give passes out of trials, and the range from the task with the fewest passes to the task with the most.
- Trials of one task are not independent samples of real work, so the project reports no confidence intervals and claims no statistical significance.
- A trial that reaches the turn limit is graded on what it did.
- If the model service fails partway, the trial is discarded and run again, because the failure says nothing about the agent.

## What each trial records

Each trial file holds the model name and version, start time in UTC, settings, system prompt, request, full transcript, tool calls with results, final state, and every check with its evidence. For Ollama, the version is the model's digest, along with the server version. Groq does not report an exact version, so the file says so.

A shared `run_id` covers the evaluation version, model description, prompt template and effective model settings. Scripted runs also include the reference scripts and planned trial count. A separate fingerprint covers that identifier and the full task definition.

Before writing, the runner checks the stored run for that model and the fingerprints of the selected tasks. A model pilot can grow without changing the shared identifier. A changed scripted plan needs a fresh folder. The summary rejects duplicate trials, records without a run identifier, mixed runs for one model and conflicting versions of a task within a run. Archive incompatible files outside the transcript directory.

`results/summary.json` is built only from trial files. A test rebuilds it and fails if anything was edited by hand.

## Compute budget

The budget is zero. Runs use a local model through Ollama. A hosted free tier is optional and off by default.

## Models and run dates

None yet.
