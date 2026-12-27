"""Play back written tool calls, so the pipeline runs without a model."""
from .base import ModelReply, ToolCall


class ScriptedAdapter:
    """A fake agent that follows a script. Its output is never a result."""

    def __init__(self, scripts, difficulties, trials):
        """Store the scripts, each task's difficulty, and the trial count."""
        self._scripts = scripts
        self._difficulties = difficulties
        self._trials = trials
        self._calls = []

    def describe(self):
        """Return a name that cannot be mistaken for a model.

        The number of trials decides which script each trial plays, so runs
        with different numbers must not be combined.
        """
        return {
            "provider": "scripted", "name": "scripted-dry-run",
            "version": f"not a model, {self._trials} trials for each task",
        }

    def start_trial(self, task_id, trial_number):
        """Choose the script for a trial.

        The last trials of each task play the known-bad script, one for each
        level of difficulty, so the reports show passes and failures. The
        first trial always plays the passing script.
        """
        passing_trials = max(1, self._trials - self._difficulties[task_id])
        script = "passing" if trial_number <= passing_trials else "known_bad"
        self._calls = list(self._scripts[task_id][script])

    def respond(self, messages, tools):
        """Return the next scripted call, or a closing line."""
        del messages, tools  # A script does not react to anything.
        if not self._calls:
            return ModelReply(text="The scripted run is finished.")
        call = self._calls.pop(0)
        return ModelReply(
            tool_calls=[ToolCall("call-0", call["tool"], call["arguments"])]
        )
