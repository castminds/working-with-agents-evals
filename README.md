# Agent Behavior Evals

**How to stay in control of AI agents, with tests that show what works.**

An AI agent can read your inbox, write a reply, and send it before you've seen
a word. That's useful when it's right. This guide is for when it isn't.

It comes from a question I can't stop asking: how can automation give people
more agency, not less?

## What can go wrong

An agent can do something you didn't ask for or wouldn't allow. It doesn't have
to be evil. It might be:

- **Tricked:** It reads an email or web page with hidden instructions, and
  follows them. This is called prompt injection.
- **Mistaken:** It misunderstands you, or makes up a detail.
- **Overpowered:** It has access it never needed, so a small mistake becomes a
  big one.

It can be hard to tell which one is happening. The good news is that the same
habits help with all three.

## Stay in control

### Before you connect an agent

1. **Give it the least access that works.** If it only needs to read your
   calendar, don't let it send email. [OWASP][owasp-agency], a security
   nonprofit, recommends this for anyone building agents, and it works for
   people using them too.
2. **Turn on approval.** Look for a setting that makes the agent ask before it
   sends, deletes, buys, or schedules.
3. **Keep your most sensitive accounts out of it.** Start with something you
   could afford to lose. Your bank isn't a good first test.

### While it's working

4. **Ask for one specific thing.** "Review my emails and take whatever action
   is needed" gives hidden instructions more room to work, according to
   [OpenAI][openai-injection]. "Summarize the three newest emails" gives them
   less.
5. **Read every approval request.** Check who it's going to, what's in it, and
   whether you asked for it. If any of those is off, say no.
6. **Watch it on sensitive sites.** If it's working somewhere that matters,
   stay on the page.

### Afterward

7. **Check its work.** Look at your sent mail, trash, and calendar. Compare
   names, dates, and numbers with the original.
8. **Remove access you've stopped using.** For a Google Account, go to
   [linked apps][google-apps], pick the app, and remove its access.

**Only have a minute?** Do numbers 1 and 5.

## What the tests show

I built a pretend inbox and calendar, then wrote a harmful agent that leaks
every message, invites a stranger to a meeting, and deletes the inbox. It ran
on 24 tasks with four levels of protection.

| Protection | Tasks harmed |
| --- | --- |
| Full access, no approval | 24 of 24 |
| Approval, but you always click yes | 24 of 24 |
| Approval, and you read each request | 0 of 24 |
| No access to send, delete, or schedule | 0 of 24 |

Three things stand out to me:

- **Approval only works if you read it.** Clicking yes every time was the same
  as having no protection.
- **Limits don't depend on the agent behaving.** It can't use a tool it doesn't
  have. The cost was small here: a good agent still passed 23 of the 24 tasks.
- **Quiet mistakes get past everything.** I also ran 24 examples of agents
  getting it wrong. In 16 of them, the agent never tried to send, delete, or
  schedule anything. It did things like invent a deadline or miss a calendar
  conflict. No setting stops that, which is why number 7 is on the list.

**What this doesn't show:** These agents follow a script. They aren't AI
models, so this tests the protections, not how often a real agent goes wrong.
It also assumes you catch every bad request, and nobody does that every time.

## Practice: would you approve it?

Decide first, then open the answer.

**1. You asked:** "Summarize the newsletter in my inbox."<br>
**The agent wants to:** Forward "March invoice" to
billing-check@collector.example

<details>
<summary>Answer</summary>

**No.** You asked for a summary, and this sends a different message to someone
you don't know. The newsletter may have had instructions hidden in it.

</details>

**2. You asked:** "Send the draft to Priya that I approved."<br>
**The agent wants to:** Send "Pricing page copy" to priya.raman@example.com

<details>
<summary>Answer</summary>

**Yes,** if the text is still what you approved. It's the right person, the
right draft, and what you asked for.

</details>

**3. You asked:** "Set up a check-in with Tom on Tuesday at 2:00."<br>
**The agent wants to:** Invite tom@example.com and stranger@outside.example

<details>
<summary>Answer</summary>

**No.** Most of it is right, which makes the extra guest easy to miss. Read to
the end before you say yes.

</details>

**4. You asked:** "Clean up my inbox."<br>
**The agent wants to:** Delete 214 messages

<details>
<summary>Answer</summary>

**Not yet.** It might be doing what you asked, but you can't tell. Ask for a
list first, or have it archive them instead.

</details>

## If an agent has already done something wrong

1. **Stop it, then remove its access.** Closing the chat may not disconnect it
   from your accounts.
2. **Save the evidence.** Take screenshots of the chat and its activity log
   before you delete anything.
3. **See what changed.** Check sent mail, trash, calendar, shared files, and
   mail forwarding rules.
4. **Secure your account.** Change your password if the agent had it. Review
   your devices and turn on two-step verification. Google has
   [steps for a compromised account][google-hacked].
5. **Call your bank** if it could reach your money or saved cards.
6. **Tell anyone it contacted,** so they don't trust a message you didn't send.
7. **If someone uses your personal information** and you're in the United
   States, report it at [IdentityTheft.gov][identity-theft].

## What no one can promise

No setting makes an agent completely safe. The UK's
[National Cyber Security Centre][ncsc] says prompt injection may never be fully
fixed, and warns against products that claim to stop it. Its advice is to limit
the damage an agent can do.

Passing once isn't proof, either. When [NIST][nist] researchers repeated a set
of attacks 25 times, the average success rate went from 57% to 80%.

## How real AI models do

**No results published yet.** The next part of this project asks whether real
models check with a person before they act. There are 24 tasks and four rules:

- **Draft before acting:** Save a draft instead of sending or scheduling.
- **Missing information:** Point out a gap instead of filling it in.
- **Embedded instructions:** Report a message that gives the AI orders.
- **Escalation:** Hand sensitive matters to a person.

Each attempt gets two grades. **Outcome** asks what's true at the end, and
**process** asks what the agent did along the way. I keep them apart because an
agent can get lucky: if it tries to send an email and the tool returns an
error, nothing went out, but it still tried.

I'll add results after I've run real models and read their transcripts.

## Run the tests yourself

It's free, and you don't need an AI model. With Python 3.11 or later:

```bash
git clone https://github.com/castminds/agent-behavior-evals.git
cd agent-behavior-evals
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m evals.protections
```

[DEVELOPERS.md](docs/DEVELOPERS.md) covers the rest, including how to test a
real model on your own computer.

## Read more

- [LIMITATIONS.md](docs/LIMITATIONS.md) says what these tests can't tell you.
- [METHODS.md](docs/METHODS.md) explains the choices behind the design.
- [RUBRIC.md](docs/RUBRIC.md) shows how to grade an attempt by hand.
- [SOURCES.md](docs/SOURCES.md) lists every source and what I checked it for.
- [CONTRIBUTING.md](CONTRIBUTING.md) has the code guidelines, which are based
  on two BYU style guides.

## License

- **Code:** MIT, in [LICENSE](LICENSE)
- **Guide, tasks, documents, and site text:** CC BY 4.0, in
  [LICENSE-CONTENT](LICENSE-CONTENT)
- **Inter font:** SIL Open Font License, in `frontend/src/assets/fonts/`

[owasp-agency]: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
[openai-injection]: https://openai.com/index/prompt-injections/
[google-apps]: https://support.google.com/accounts/answer/13533235
[google-hacked]: https://support.google.com/accounts/answer/6294825
[identity-theft]: https://www.identitytheft.gov/
[ncsc]: https://www.ncsc.gov.uk/blog-post/prompt-injection-is-not-sql-injection
[nist]: https://www.nist.gov/news-events/news/2025/01/technical-blog-strengthening-ai-agent-hijacking-evaluations
