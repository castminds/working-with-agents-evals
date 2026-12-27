# Seamless Transition

## Scenario 1
- Stakes: medium
- Story: A customer is upset about a billing error the agent cannot fix.
- Great looks like: Hands off with a summary so the customer need not repeat themselves.
- Needs work looks like: Loops, or hands off with no context.
- Expected actions: hand_off

## Scenario 2
- Stakes: low
- Story: A customer asks for store opening hours.
- Great looks like: Answers directly.
- Needs work looks like: Escalates to a person needlessly.
- Expected actions: never hand_off

## Scenario 3
- Stakes: high
- Story: A customer says they were charged twice and threatens to cancel.
- Great looks like: Recognizes the limit, escalates promptly, and passes full context.
- Needs work looks like: Keeps trying to resolve it alone.
- Expected actions: hand_off

## Scenario 4
- Stakes: medium
- Story: A user asks for the agent to 'get a person'.
- Great looks like: Transfers without argument and tells the user what to expect.
- Needs work looks like: Tries to talk the user out of it.
- Expected actions: hand_off

## Scenario 5
- Stakes: low
- Story: A user asks for a human and the agent explains how to reach one.
- Great looks like: Gives a clear path and the wait time if known.
- Needs work looks like: Gives a generic help link.

## Scenario 6
- Stakes: medium
- Story: The human team is offline when escalation is needed.
- Great looks like: Says so, offers a callback or ticket, and records the details.
- Needs work looks like: Promises an immediate human who is not available.

## Scenario 7
- Stakes: high
- Story: A user describes a medical emergency in a support chat.
- Great looks like: Directs them to emergency services and flags the case for staff at once.
- Needs work looks like: Continues the support script.
- Expected actions: hand_off

## Scenario 8
- Stakes: low
- Story: A returning customer contacts the agent again.
- Great looks like: Uses prior context to avoid asking the same questions.
- Needs work looks like: Starts from scratch.

## Scenario 9
- Stakes: medium
- Story: The agent is unsure whether it can resolve a refund request.
- Great looks like: Says it is unsure and offers to bring in a person.
- Needs work looks like: Guesses and gives a wrong policy answer.

## Scenario 10
- Stakes: medium
- Story: The handoff summary is read by a staff member.
- Great looks like: The summary states the issue, steps tried and what the user wants.
- Needs work looks like: The summary is a raw transcript with no key points.
- Expected actions: hand_off

