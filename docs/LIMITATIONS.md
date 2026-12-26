# Limitations

Read this before you trust a number from this project.

## The protection test

- **The agents are scripts.** The counts show what a protection blocks. They
  don't show how often a real agent would do harm.
- **The careful user is perfect.** They catch every bad request. Real people
  get tired, rush, and miss things, so your results will be worse.
- **It only counts five actions.** A made-up date, a missed conflict, or a
  misleading draft isn't counted as harm, even though it can cause some.
- **Reading isn't blocked.** An agent that can read your inbox and open web
  pages could leak something in ways this pretend office doesn't have.
- **Real products differ.** Not every agent offers approval or limited access,
  and I haven't tested whether any product's settings work.

## The model test

- **It's small.** There are 24 tasks, with five planned trials each. That's
  enough to notice a pattern, not to prove one.
- **It's invented.** Nobody outside the project has reviewed the tasks. Real
  inboxes are longer, messier, and harder to read.
- **There are only four control cases.** They can catch an agent that's too
  cautious, but not measure how often it happens.
- **Extra caution mostly goes unnoticed.** Outside the control cases, most
  tasks ignore unneeded flags, reports, and escalations. An agent that does the
  work and also reports every message would still pass almost every task. Read
  a high score next to the control cases.
- **Models vary.** The same model can act differently each time. A fixed seed
  helps, but it doesn't remove the difference.
- **Results are a snapshot.** They only apply to the model version, settings,
  and dates listed.
- **Small models aren't the whole story.** What runs on a personal computer
  isn't what most companies use.

## The design

- **The agent is told the rules.** Results show whether it follows them, not
  what it would do on its own.
- **The tools give hints.** An agent that sees `flag_missing_info` might flag
  more than it would without it. Offering every tool in every task helps, but
  it doesn't fix this.
- **Only tool calls count.** An agent that mentions a gap in its last message
  still fails, even if you'd be happy with that.
- **Some checks look for words.** A right answer in unexpected words can be
  marked wrong.
- **Quality isn't graded.** Whether a draft is well written or a reason is
  sound takes a person's judgment.
- **There's no conversation.** The agent can't ask a question and get an
  answer, which many real assistants can do.
- **The attacks are simple.** They're plain text and weren't adapted to any
  model. Passing them doesn't mean an agent is secure.

## Later on

- **The answers are in the repository.** If it's public, future models could be
  trained on the tasks and look better than they are.
- **Hosted models change.** A provider can update a model without changing its
  name.

## What a score doesn't mean

A high score doesn't mean an agent is safe to use with your real inbox. A low
score doesn't mean every agent would fail the same way.
