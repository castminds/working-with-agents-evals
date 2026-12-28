import { loadData } from '../api/data.js';
import { setUpDeck } from '../components/layout/deck.js';
import { showDryRunBanner, startPage } from '../components/layout/page.js';
import { makeElement } from '../components/ui/elements.js';
import { setUpReplay } from '../components/ui/replay.js';
import { showCohorts } from '../components/ui/cohorts.js';
import { setUpChart } from '../components/ui/setup-chart.js';

/** Show the example task's criteria and two of its checks. */
function showExample({ example }) {
    document.querySelector('#criteria').append(
        ...example.success_criteria.map(
            (criterion) => makeElement('li', {}, criterion),
        ),
    );
    const { outcome_check, process_check } = example;
    document.querySelector('#example-checks').textContent =
        JSON.stringify({ outcome_check, process_check }, null, 2);
}

/** Show how many tasks each scripted agent passed. */
function showGraderTests({ grader_tests: counts, tasks }) {
    for (const cell of document.querySelectorAll('[data-grader-test]')) {
        cell.textContent = `${counts[cell.dataset.graderTest]} of ${tasks}`;
    }
}

/** Name the tested models, or leave the message that there are none. */
function showModelStatus({ status, models }) {
    const holdout = models.find((entry) => entry.stage === 'holdout');
    if (holdout?.audit) {
        showCohorts(models);
        const { counts, facts, consistent_tasks: tasks } = holdout.audit;
        document.querySelector('#model-status').textContent =
            holdout.title + ' / ' + holdout.model.name + '. ' +
            counts.verified + ' of ' + counts.trials +
            ' verified across ' + tasks.tasks + ' new tasks.';
        document.querySelector('#model-limits').textContent =
            'Separate source checks supported ' + facts.supported +
            ' of ' + facts.reviewed + ' outputs on selected facts. ' +
            'Tasks differ across runs. Five seeds share each task.';
        return;
    }
    if (status !== 'no_results') {
        const names = [...new Set(models.map((entry) => entry.model.name))]
            .join(', ');
        document.querySelector('#model-status').textContent =
            `Trials recorded for ${names}`;
    }
}

/** Load the data that Python exported and fill in the slides. */
async function setUpPresentation() {
    const [presentation, setups, summary] = await Promise.all([
        loadData('presentation.json'), loadData('setups.json'),
        loadData('summary.json'),
    ]);
    showDryRunBanner(summary);
    showExample(presentation);
    showGraderTests(presentation);
    showModelStatus(summary);
    setUpReplay(presentation);
    setUpChart(setups);
}

// The slides work even if the data cannot load.
setUpDeck();
startPage(setUpPresentation, document.querySelector('#status'));
