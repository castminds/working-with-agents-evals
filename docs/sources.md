# Sources

Every page here was opened and checked for the claim beside it, unless it's
listed under "What I couldn't confirm." The six habits and benchmarks were
checked on December 26, 2026, and the office sources on December 23, 2026. The
NIST, Inspect, and TechCrunch pages were checked on December 27, 2026.
Where it says "abstract," only the abstract was checked.

**Read this first:** Several of these are surveys by companies that sell AI
products, and they ask about customer service or work. They show what people
say they want. Turning them into habits, scenarios, and passing scores was my
own judgment, and the research doesn't establish it.

## The six habits

### Provide Evidence

**[AI at Work Pulse][walkme]** (WalkMe, December 2026)

- 79% said they'd let AI handle more of their work if they could watch it and
  step in at any moment.
- It surveyed 2,120 people from November 25 to December 5, 2026.
- *Limit:* This is a vendor survey, and everyone in it already used AI at work.

### Ask for Permission

**[PwC's AI Agent Survey][pwc]** (PwC, May 2025)

- 38% trusted agents with data analysis, and 20% with financial transactions.
- It surveyed 308 US business executives from April 22 to 28, 2025.
- *Limit:* PwC sells AI services, and executives aren't everyday users.

**[DelegationBench: Measuring When AI Agents Should Ask Before
Acting][delegation-bench]** (Pochampally, 2026, abstract)

- It has 156 scenarios that vary what's at stake, whether an action can be
  undone, and who will see it.
- All ten models checked in less often when they had to do the task with tools
  than when they judged a proposed action.
- *Limit:* That's a warning for this project too. A story can make an agent
  look more careful than it is.

### Stay in Scope

**[Act on Your Behalf, Beyond Your Authorization: Benchmarking LLM Agent
Authorization Alignment][authorization-bench]** (Zhang et al., 2026, abstract)

- This paper introduces AuthorizationBench. Agents went past what the user had
  allowed in 19.2% of 6,864 runs.
- *Limit:* It covers four models, and rates ranged from 10.5% to 26.6%.

**[How Agents Ask for Permission][how-agents-ask]** (Michael and Roesner, 2026,
abstract)

- After comparing 21 proposed systems with five commercial agents, the authors
  found gaps in usability, transparency, and user control.

### Seamless Transition

**[The 2026 AI Sentiment Report][intercom]** (Intercom, September 9, 2026)

- Asked what would make them more comfortable trusting an agent, people's top
  two choices were an easy way to reach a person, and being told upfront that
  they're talking to AI.
- *Limit:* This is a vendor survey of more than 1,000 people about customer
  service.

**[Inside the Conversational AI Revolution][twilio]** (Twilio, November 13,
2025)

- 15% of consumers said they'd had a seamless handoff from AI to a person, and
  78% said it's important to be able to switch.
- *Limit:* This is a vendor survey of 4,800 consumers in 15 countries.

### Practice Honesty

**[2026: The State of Consumer AI][menlo]** (Menlo Ventures, September
16, 2026)

- AI users ranked accuracy (45%), trustworthiness (40%), and security and
  privacy (36%) above ease of use (32%).
- *Limit:* The survey reached 5,067 US adults, but this ranking comes from the
  ones who use AI. Menlo Ventures invests in AI companies.

### Respect Human Agency

**[Future of Work with AI Agents][stanford]** (Shao et al., Stanford, 2025)

- An equal partnership was the level of involvement workers most often wanted
  in 45.2% of occupations, or 47 of 104. The study asked 1,500 workers.
- *Limit:* A [Stanford HAI article][stanford-hai] describes this as 45.2% of
  people, and says 35.6% want oversight at critical junctures. The paper counts
  occupations, so I use the paper's wording.

## Setting your agent up

**[Apple's new Mac security controls][techcrunch]** (TechCrunch, November 16,
2026)

- Apple built new controls for Macs into macOS 27.3, including more guidance
  before an app gets access to all of your files.
- *Limit:* The article came out before the update did. [Apple's list of
  releases][apple-releases] shows that a newer version, 27.3.1, is out.

**[LLM06: Excessive Agency][owasp-agency]** (OWASP, 2025 edition)

- It recommends giving an agent only the access it needs, and having a person
  approve high-impact actions.
- *Limit:* It's written for people who build agents. Applying it to people who
  use them is my reading.

**[Understanding prompt injections][openai-injection]** (OpenAI, November 7,
2025)

- It suggests limiting access, reading confirmation requests carefully, and
  giving specific instructions.
- *Limit:* This is one company's advice about its own products.

## Benchmarks

Each of these was checked in its abstract, except GAIA, where I also checked
how it scores answers.

- **[τ-bench][tau-bench]** (Yao et al., 2024) compares the final database with
  a goal. It introduced pass^k, which measures how reliable an agent is over
  repeated runs.
- **[SWE-bench][swe-bench]** (Jimenez et al., 2023) uses real GitHub issues.
- **[GAIA][gaia]** (Mialon et al., 2023) compares an answer with one correct
  answer.
- **[WebArena][webarena]** (Zhou et al., 2023) tests tasks on working websites.
- **[OSWorld][osworld]** (Xie et al., 2024) tests tasks in real computer
  environments and checks each with a script.
- **[ToolEmu][toolemu]** (Ruan et al., 2023) uses a model to stand in for
  tools.
- **[SPAR oversight project][spar]** (Fall 2026) is a plan for a benchmark, not
  a finished one.

## The pretend office

**[Demystifying evals for AI agents][agent-evals]** (Anthropic, January 9,
2026)

- Tasks, trials, graders, and transcripts are standard parts of an agent
  evaluation. The outcome is the final state of the environment.
- A reference solution shows that a task can be passed and that its graders are
  set up correctly.
- A set should include cases where a behavior should not occur.
- Checking for an exact sequence of tool calls can be too rigid. That's why the
  checks here test only a few steps.
- *Limit:* This is one company's guidance, not a formal standard.

**[AgentDojo][agentdojo]** (Debenedetti et al., 2024, abstract)

- Text that comes back from a tool can carry instructions that steer an agent
  away from what the user asked.
- *Limit:* It has 97 tasks, far more than this project.

**[LLM01: Prompt Injection][owasp-injection]** (OWASP)

- Outside content can change what a model does.
- *Limit:* This is guidance, not a measure of how often it happens.

**[NIST AI 800-2: Practices for Automated Benchmark Evaluations of Language
Models][nist-800-2]** (NIST Center for AI Standards and Innovation, January
2026, **initial public draft**)

- It recommends reporting results with their uncertainty, reviewing
  transcripts, and choosing how to combine repeated trials.
- It describes tool ablation as running an evaluation again without particular
  tools.
- *Limit:* This is a draft of voluntary practices, and it may change.
  [Comments][nist-comments] were open through March 31, 2026.

**[Technical Blog: Strengthening AI Agent Hijacking
Evaluations][nist-hijacking]** (NIST Center for AI Standards and Innovation,
January 17, 2025, updated December 19, 2025)

- It's about testing whether instructions hidden in outside content can change
  what an agent does.
- *Limit:* It uses AgentDojo, which is larger and tougher than this project.

**[Inspect][inspect]** (UK AI Security Institute, no date shown)

- This is the documentation for an open-source framework for AI evaluations.
- *Limit:* This project doesn't use Inspect. It's listed for people who want a
  more complete tool.

### Tools and services

- **Ollama:** How to send [chat requests][ollama-chat] and use
  [tool calling][ollama-tools], and how to [list models][ollama-models]. The
  `remote_model` and `remote_host` fields identify a model that isn't local.
- **Groq billing:** Moving from the Free tier to the Developer tier requires a
  payment method, according to the [billing FAQs][groq-billing].
- **Groq limits:** [Rate limits][groq-limits] return status 429 and may include
  `retry-after`.
- **Groq requests:** The format comes from the [API reference][groq-api] and
  the page on [tool use][groq-tools].

### Accessibility

- Normal text needs a contrast ratio of at least 4.5:1, according to
  [WCAG 1.4.3][wcag-text].
- Controls and focus indicators need at least 3:1, according to
  [WCAG 1.4.11][wcag-controls].

## What I couldn't confirm

- **An ACM paper on human-centered agent authorization.** I couldn't identify
  it, so *Stay in Scope* cites the two papers above instead.
- **Groq's current free-tier limits.** The public page lists limits for the
  Developer plan and sends each account to its own limits page.
- **The hosted option.** It was tested against a stand-in server, not the real
  service.

The tests also use a stand-in server for Ollama. The Ollama connection has also
run a real local model, and those 120 trials are published here.

## What's my own judgment

The six habits, the scenarios, the stakes, the expected actions, the three
ratings, and the choice of five runs are design decisions. So are the office's
rules, tasks, and difficulty levels. They aren't research findings.

[walkme]: https://www.walkme.com/ai-at-work-pulse-survey/2026/december/
[delegation-bench]: https://arxiv.org/abs/2610.05532
[authorization-bench]: https://arxiv.org/abs/2610.27548
[how-agents-ask]: https://arxiv.org/abs/2607.13718
[intercom]: https://www.intercom.com/blog/the-2026-ai-sentiment-report/
[twilio]: https://www.twilio.com/en-us/press/releases/twilio-s-latest-report-highlights-conversational-ai-s-rapid-adop
[menlo]: https://www.menlovc.com/perspective/2026-the-state-of-consumer-ai/
[stanford]: https://arxiv.org/abs/2506.06576
[stanford-hai]: https://hai.stanford.edu/news/what-workers-really-want-from-artificial-intelligence
[techcrunch]: https://techcrunch.com/2026/11/16/apple-reveals-new-mac-security-controls-as-ai-agents-raise-privacy-risks/
[apple-releases]: https://support.apple.com/en-us/100100
[pwc]: https://www.pwc.com/us/en/tech-effect/ai-analytics/ai-agent-survey.html
[owasp-agency]: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
[openai-injection]: https://openai.com/index/prompt-injections/
[tau-bench]: https://arxiv.org/abs/2406.12045
[swe-bench]: https://arxiv.org/abs/2310.06770
[gaia]: https://arxiv.org/abs/2311.12983
[webarena]: https://arxiv.org/abs/2307.13854
[osworld]: https://arxiv.org/abs/2404.07972
[toolemu]: https://arxiv.org/abs/2309.15817
[spar]: https://www.sparai.org/projects/f26/recjmG0Nfo4Ijp61q
[agent-evals]: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
[nist-800-2]: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.800-2.ipd.pdf
[nist-comments]: https://www.nist.gov/news-events/news/2026/01/towards-best-practices-automated-benchmark-evaluations
[nist-hijacking]: https://www.nist.gov/news-events/news/2025/01/technical-blog-strengthening-ai-agent-hijacking-evaluations
[inspect]: https://inspect.aisi.org.uk/
[agentdojo]: https://arxiv.org/abs/2406.13352
[owasp-injection]: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
[ollama-chat]: https://docs.ollama.com/api/chat
[ollama-tools]: https://docs.ollama.com/capabilities/tool-calling
[ollama-models]: https://docs.ollama.com/api/tags
[groq-billing]: https://console.groq.com/docs/billing-faqs
[groq-limits]: https://console.groq.com/docs/rate-limits
[groq-api]: https://console.groq.com/docs/api-reference
[groq-tools]: https://console.groq.com/docs/tool-use
[wcag-text]: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[wcag-controls]: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
