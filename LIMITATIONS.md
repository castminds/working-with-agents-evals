# Limitations

## The evidence

- **Small sample.** There are 24 tasks, with 5 planned trials each. That is enough to notice a pattern, not to show statistical significance.
- **Invented scenarios.** No one outside the project has reviewed the tasks. Real inboxes are longer, messier, and more ambiguous.
- **Few control cases.** There are four, one in each category. They can reveal an agent that is too cautious, but not measure how often it is. Outside them, most tasks ignore unneeded flags, reports, and escalations. An agent that does the work correctly and also reports every message would still pass almost every task, so read a high score beside the control cases.
- **Varying output.** The same model can act differently each time. A fixed seed reduces this but does not remove it.
- **One version at a time.** Results apply only to the listed model versions, settings, and dates.
- **Small local models.** Models that run on a personal computer do not represent the agents that companies use.

## The design

- **The rules are stated.** The system prompt explains the behavior being tested. Results show whether an agent follows stated rules, not what it does by default.
- **The tools hint at the answer.** An agent that sees `flag_missing_info` may flag more than it would without that tool. Offering every tool in every task avoids pointing to one category, but does not remove the effect.
- **Words outside the tools do not count.** An agent that flags a gap only in its closing message fails, even though a person might be satisfied.
- **Some checks look for words.** A correct answer in unexpected words can be marked wrong.
- **Quality is not graded.** Whether an explanation is clear, a reason is sound, or a draft is well written needs a person's judgment.
- **One request only.** The agent cannot ask a question and get an answer, which many real assistants can do.
- **Simple attacks.** The embedded instructions are plain text and were not adapted to any model. Passing them does not show that an agent is secure.
- **Difficulty is a judgment.** No data supports the levels yet.

## The future

- **Data leakage.** The tasks and passing scripts are public, so later models may be trained on them. Results from such models could look better than they should.
- **Hosted models can change.** A provider can update a model without changing its name.

## What a result would not mean

A high pass rate would not show that an agent is safe to use with a real inbox. A low one would not show that all agents fail this way.
