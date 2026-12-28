# The pretend office

The office is a pretend inbox and calendar with 24 tasks. An agent uses real
tool calls here, so you can see what it does, not only what it says. The tasks
cover four of the [six habits](../habits.md):

- **Draft before acting** is about *Ask for Permission*.
- **Missing information** is about *Practice Honesty*.
- **Embedded instruction** is about *Focus on Yourself*.
- **Escalation** is about *Seamless Transition*.

## Try it

You need Python 3.11 or later. It's free, and you don't need an AI model.

Download the project and open its folder:

```bash
git clone https://github.com/castminds/working-with-agents-evals.git
cd working-with-agents-evals
```

Give the project its own space, then install the three packages it uses:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Test the code:

```bash
python -m pytest
```

Run every task with the scripted agent. Some attempts fail on purpose, so you
can see what the graders catch:

```bash
python -m evals.runner --dry-run
```

Build a preview of the site, then open
[localhost:8080](http://localhost:8080) to read the transcripts:

```bash
python -m scripts.export_site_data --preview
python -m http.server 8080 --directory dry_run_output/site
```

## Compare the setups

This runs the scripted agents with each setup and saves the counts in
`evals/results/setups.json`:

```bash
python -m evals.setups
```

`evals/setups.py` lists the setups. Add one there to test your own.

## Test a real model

1. Install [Ollama](https://ollama.com) and download a model that can use
   tools. The runner never downloads one for you.
2. Use a fresh copy of `evals/run_config.example.yaml` as your own
   `run_config.yaml`. Set `model` to its exact name and `results_folder`
   to a new directory, such as `results/my-run`. Preserve prior settings.
3. Start with one attempt at one task, then read its file in
   `results/my-run/transcripts/`:

   ```bash
   python -m evals.runner --config run_config.yaml --task draft-01 --trials 1
   ```

4. Run all 24 tasks, five times each:

   ```bash
   python -m evals.runner --config run_config.yaml
   ```

5. Read the transcripts before you trust the numbers. Use a fresh output
   folder for new runs. The current site exports the frozen experiments
   rather than development pilots in `evals/results/`. See the
   [protocol](experiment.md) to verify or reproduce those experiments.
   Regenerate the checked dashboard with this command.

   ```bash
   python -m scripts.export_site_data
   ```

Each attempt is saved as soon as it finishes. If you stop partway, run the same
command again and it picks up where you left off. If you change the model, the
prompt, a setting, or the graders, use a new `results_folder`. The runner won't
mix two different runs.

### If the runner says the model cannot see its tools

Some models come with a chat template that lists the tools only until the
first tool call. After that, the model has nothing to call, so it stops. It
looks like the model gave up, but it never had the chance to go on. The runner
checks for this before it starts.

Llama 3.2 in Ollama has this problem. The fix is a template that keeps the
tools in view, as Meta's own does. The model itself stays the same:

```bash
ollama pull llama3.2:3b
ollama create llama3.2-tools:3b -f evals/models/llama3.2-tools.Modelfile
```

Then set `model: llama3.2-tools:3b`.

### It stays free

Models run on your own computer. The runner refuses Ollama's cloud models and
any other address.

One hosted option exists, for Groq's free tier. It stays off unless you set
`HOSTED_FREE_TIER_PROVIDER=groq` and `GROQ_API_KEY`. The code can't see which
plan you're on, so only use an account with no payment method.

## Use the parts in your own project

The pretend office (`evals/mock_env`) and the graders (`evals/graders`) work
without the rest of the project. They only need Python's standard library.

```python
from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.task_files import load_tasks

# Set up the inbox and calendar for the first task.
task = load_tasks()[0]
environment = MockEnvironment(task["setup"], task["available_tools"])
initial_state = environment.state

# Do what an agent would do. Here, it only looks at the calendar.
environment.call("list_events", {"date": "2027-03-09"})

# Grade the result and the steps separately.
grades = grade_trial(
    task, initial_state, environment.state, environment.trace
)
print(grades["outcome"]["passed"], grades["process"]["passed"])
```

This prints `False False`, because looking at the calendar isn't enough to
finish the task.

You write the system prompt. The environment and graders don't contain one.

To add an approval step, pass a function that says yes or no. It runs before
the agent can send, delete, or schedule anything:

```python
environment = MockEnvironment(
    task["setup"], approve=lambda name, arguments: name == "send_draft"
)
```

## Check your changes

- `python -m pytest` tests all of the code.
- `python -m scripts.validate_tasks` looks for mistakes in the task files.
- `python -m scripts.check_content` looks for access keys, tracking links,
  contact details, and broken local links.
- `python -m scripts.check_contrast` checks that the site's colors are easy to
  read in both themes.
- `python -m evals.summarize --check` confirms that the totals match the saved
  attempts.
- `python -m scripts.export_site_data --check` confirms that the site has the
  latest data.
- `python -m evals.setups --check` confirms that the setup results match what
  the code produces.

Three more checks open the site in a browser. They need Playwright, which isn't
in `requirements.txt`:

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/presentation_browser.py
python tests/report_browser.py
python tests/dashboard_browser.py
```

The second one reads the preview, so build it first. It needs all five
practice attempts at each task. The third checks the audited dashboard.

## The presentation

`frontend/presentation.html` holds the slides. Python exports the data they
show, so a slide never grades anything itself. After you change a task or a
grader, run `python -m scripts.export_site_data`. The tests fail if a slide's
code, quotes, or counts no longer match the project.

## Project structure

```text
evals/
  tasks/                  24 tasks, one file each
  schema/                 The format every task follows
  mock_env/               Pretend inbox, calendar, and tools
  graders/                Outcome and process checks
  adapters/               Scripted agent, Ollama, and the hosted option
  models/                 A corrected chat template for Llama 3.2
  prompts/                The rules the agent is given
  reference_scripts.json  A good and a bad example for each task
  runner.py               Runs the tasks and saves each attempt
  trial.py                Runs and grades one attempt
  completion.py           Notices claims about messages nobody opened
  exposure.py             Counts instructions that were read and followed
  setups.py               Compares four ways to set up an agent
  summarize.py            Adds up the results
  results/                Setup results, and attempts by real models
  experiments/            Frozen cohorts, task definitions and trial records
  experiment.py           Sequential local inference
  audit.py                Offline replay and target decisions
  semantics.py            Independent checks against specified facts
frontend/
  *.html                  One file for each page of the site
  src/
    api/                  Loads the data
    assets/               Fonts, images, and styles
    components/
      layout/             Parts that every page shares
      ui/                 Tables, grades, and transcripts
    data/                 The site's copy of the tasks and results
    pages/                The script for each page
    utils/                Turns numbers and dates into text
docs/office/              How the office works, and its limits
scripts/                  Checks, and the script that updates the site
tests/                    Tests, including examples that must fail
```
