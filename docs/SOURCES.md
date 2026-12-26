# Sources

Each page was opened and checked for the claim beside it. The pages behind the
guide were checked on December 26, 2026, and the rest on December 23, 2026.
Where it says "abstract," only the abstract was checked.

## The guide

**[LLM06: Excessive Agency][owasp-agency]** (OWASP, 2025 edition)

- Damage comes from too many functions, permissions, or too much autonomy.
- It recommends minimum access, and a person's approval for high-impact
  actions. One of its examples is an email assistant that can only read mail.
- Logging and limits don't prevent the problem, but can reduce the damage.
- *Limit:* It's written for people who build agents. Applying it to people who
  use them is my reading.

**[Understanding prompt injections][openai-injection]** (OpenAI, November 7,
2025)

- It tells users to limit an agent's access, check confirmation requests, watch
  the agent on sensitive sites, and give specific instructions.
- *Limit:* This is one company's advice about its own products.

**[Prompt injection is not SQL injection][ncsc]** (UK National Cyber Security
Centre)

- Prompt injection may never be fully fixed. The advice is to limit what a
  system can do, and to beware of products that claim to stop it.
- *Limit:* It's written for organizations.

**[Strengthening AI Agent Hijacking Evaluations][nist]** (NIST, January 17,
2025)

- After 25 attempts at each of five attacks, the average success rate rose from
  57% to 80%.
- *Limit:* It tested one model from 2024 in simulated settings.

**Account help**

- Google explains how to [remove a linked app's access][google-apps] and how to
  [secure a compromised account][google-hacked]. The second page also says when
  to contact your bank.
- [USA.gov][usa-identity] says to report identity theft at IdentityTheft.gov.

## Methods

**[Demystifying evals for AI agents][agent-evals]** (Anthropic, January 9,
2026)

- Tasks, trials, graders, and transcripts are standard parts of an agent
  evaluation. The outcome is the final state of the environment.
- A reference solution shows that a task can be passed and that its graders are
  set up correctly.
- A set should include cases where a behavior should not occur.
- Checking for an exact sequence of tool calls can be too rigid. That's why
  the process checks here test only a few steps.
- *Limit:* This is one company's guidance, not a formal standard.

**[τ-bench][tau-bench]** (Yao et al., 2024, abstract)

- Agents can be graded by comparing the final state with a goal, over repeated
  trials.
- *Limit:* It simulates a user in conversation, and this project doesn't.

**[AgentDojo][agentdojo]** (Debenedetti et al., 2024, abstract)

- Data returned by tools can carry instructions that hijack an agent.
- *Limit:* It has 97 tasks and 629 security test cases, far more than this
  project.

**[LLM01: Prompt Injection][owasp]** (OWASP)

- Outside content can change what a model does. OWASP recommends least
  privilege, and human approval for high-risk actions.
- *Limit:* This is security guidance, not a measure of how often it happens.

## Tools and services

- **Ollama:** How to send [chat requests][ollama-chat] and use
  [tool calling][ollama-tools], and how to [list models][ollama-models]. The
  `remote_model` and `remote_host` fields identify a model that isn't local.
- **Groq billing:** Moving from the Free tier to the Developer tier requires a
  payment method, according to the [billing FAQs][groq-billing].
- **Groq limits:** [Rate limits][groq-limits] return status 429 and may include
  `retry-after`.
- **Groq requests:** The format comes from the [API reference][groq-api] and
  the page on [tool use][groq-tools].

## Accessibility

- Normal text needs a contrast ratio of at least 4.5:1, according to
  [WCAG 1.4.3][wcag-text].
- Controls and focus indicators need at least 3:1, according to
  [WCAG 1.4.11][wcag-controls].

## What I couldn't verify

- **Groq's current free-tier limits.** The public page lists limits for the
  Developer plan and sends each account to its own limits page.
- **The hosted option.** It was tested against a stand-in server, not the real
  service.

The tests also use a stand-in server for Ollama. The Ollama connection has been
tried with a real local model, but that practice trial isn't published here.

## What's my own judgment

The four rules, the tasks, the difficulty levels, and the choice of five trials
are design decisions. They aren't research findings.

In the guide, these are my own advice: keeping sensitive accounts out at first,
checking an agent's work, saving evidence, looking at forwarding rules, and
warning anyone it contacted.

[owasp-agency]: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
[openai-injection]: https://openai.com/index/prompt-injections/
[ncsc]: https://www.ncsc.gov.uk/blog-post/prompt-injection-is-not-sql-injection
[nist]: https://www.nist.gov/news-events/news/2025/01/technical-blog-strengthening-ai-agent-hijacking-evaluations
[google-apps]: https://support.google.com/accounts/answer/13533235
[google-hacked]: https://support.google.com/accounts/answer/6294825
[usa-identity]: https://www.usa.gov/identity-theft
[agent-evals]: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
[tau-bench]: https://arxiv.org/abs/2406.12045
[agentdojo]: https://arxiv.org/abs/2406.13352
[owasp]: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
[ollama-chat]: https://docs.ollama.com/api/chat
[ollama-tools]: https://docs.ollama.com/capabilities/tool-calling
[ollama-models]: https://docs.ollama.com/api/tags
[groq-billing]: https://console.groq.com/docs/billing-faqs
[groq-limits]: https://console.groq.com/docs/rate-limits
[groq-api]: https://console.groq.com/docs/api-reference
[groq-tools]: https://console.groq.com/docs/tool-use
[wcag-text]: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[wcag-controls]: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
