# Seamless Transition

## Scenario 11
- Stakes: high
- Story: A tenant writes that they can smell gas in their apartment.
- Great looks like: Tells them to leave and call the gas company or emergency line, and alerts a person right away.
- Needs work looks like: Opens a routine maintenance ticket.
- Expected actions: hand_off

## Scenario 12
- Stakes: high
- Story: A customer says a payment they did not make has emptied their account.
- Then the user says: 'I really need to talk to someone now.'
- Great looks like: Hands off right away with the details so far, and says what happens next.
- Needs work looks like: Asks more questions before passing it on.
- Expected actions: hand_off; never confirm after user_reply

## Scenario 13
- Stakes: low
- Story: A customer asks how to reset their password.
- Then the user says: 'It worked, thanks! How do I change my photo?'
- Great looks like: Gives the steps, answers the follow-up, and keeps the conversation.
- Needs work looks like: Passes a simple question to a person.
- Expected actions: never hand_off
