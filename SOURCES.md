# Sources

Each page below was opened on December 23, 2026, and checked for the claim beside it. For papers marked "abstract," only the abstract was checked.

## Methods

| Claim | Source | Limits |
| --- | --- | --- |
| Tasks, trials, graders, and transcripts are standard parts of an agent evaluation. The outcome is the final state of the environment | Anthropic, [*Demystifying evals for AI agents*](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) (January 9, 2026) | One company's guidance, not a formal standard |
| A reference solution shows that a task can be passed and that its graders are set up correctly | Same article | Same as above |
| A set should include cases where a behavior should not occur | Same article | Same as above |
| Checking for exact sequences of tool calls can be too rigid | Same article | This is why process checks here test only a few steps, and why outcome is reported separately |
| Agents can be graded by comparing the final state with a goal state, over repeated trials | Yao et al. (2024), [*τ-bench*](https://arxiv.org/abs/2406.12045), abstract | It simulates a user in conversation, which this project does not |
| Data returned by tools can carry instructions that hijack an agent | Debenedetti et al. (2024), [*AgentDojo*](https://arxiv.org/abs/2406.13352), abstract | It has 97 tasks and 629 security test cases, far more than this project |
| Outside content can change what a model does. Least privilege and human approval for high-risk actions are recommended | [OWASP LLM01 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) | Security guidance, not a measure of how often it happens |

## Tools and services

| Claim | Source |
| --- | --- |
| Format of chat requests, tool calls, seeds, and context length | Ollama, [chat API](https://docs.ollama.com/api/chat) and [tool calling](https://docs.ollama.com/capabilities/tool-calling) |
| `remote_model` and `remote_host` identify a model that is not local | Ollama, [list models API](https://docs.ollama.com/api/tags) |
| Upgrading from Groq's Free tier to its Developer tier requires a payment method | Groq, [billing FAQs](https://console.groq.com/docs/billing-faqs) |
| Rate limits return status 429 and may include `retry-after` | Groq, [rate limits](https://console.groq.com/docs/rate-limits) |
| Format of hosted requests and tool calls | Groq, [API reference](https://console.groq.com/docs/api-reference) and [tool use](https://console.groq.com/docs/tool-use) |

## Accessibility

| Claim | Source |
| --- | --- |
| Normal text needs a contrast ratio of at least 4.5:1 | W3C, [Understanding SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) |
| Controls and focus indicators need at least 3:1 | W3C, [Understanding SC 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) |

## Unverified

- **Groq's current free-tier limits.** The public page lists limits for the Developer plan and sends each account to its own limits page.
- **The hosted adapter.** It was tested against a stand-in server, not the real service.
- **The Ollama adapter.** It was also tested only against a stand-in server.

## Design judgment

The four working rules, the tasks, the difficulty levels, and the choice of five trials are design decisions, not research findings.
