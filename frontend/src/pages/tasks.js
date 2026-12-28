import { loadData } from '../api/data.js';
import { showDryRunBanner, startPage } from '../components/layout/page.js';
import {
    makeElement, makeGrade, makeRow, makeRowHeader,
} from '../components/ui/elements.js';
import { showTranscript } from '../components/ui/transcript.js';
import { categoryNames, formatCount } from '../utils/format.js';

const status = document.querySelector('#status');
const filters = document.querySelector('#filters');
const tableBody = document.querySelector('#tasks tbody');
const transcriptArea = document.querySelector('#transcript');

const resultTests = {
    all: () => true,
    failed: (result) => result?.both_passes < result?.trials,
    passed: (result) => result?.both_passes === result?.trials,
};

/** Return the cell that explains a task, with its criteria folded away. */
function makeTaskCell(task) {
    const cell = makeRowHeader(task.id);
    cell.className = 'task-cell';
    if (task.control_case) {
        cell.append(' ', makeElement('span', { class: 'tag' }, 'Control'));
    }
    cell.append(
        makeElement('p', { class: 'muted' }, task.user_request),
        makeElement(
            'details', {}, makeElement('summary', {}, 'Criteria'),
            makeElement('ol', {}, ...task.success_criteria.map(
                (criterion) => makeElement('li', {}, criterion),
            )),
            makeElement('p', { class: 'muted' }, task.notes),
        ),
    );
    return cell;
}

// The button chosen last. A slower, earlier request must not replace it.
let latestButton = null;

/** Open a trial and mark its button as the current one. */
async function openTrial(button, file, task) {
    latestButton = button;
    try {
        const trial = await loadData(file);
        if (button !== latestButton) {
            return;
        }
        document.querySelector('button[aria-pressed="true"]')
            ?.setAttribute('aria-pressed', 'false');
        button.setAttribute('aria-pressed', 'true');
        showTranscript(transcriptArea, trial, task);
    } catch (error) {
        if (button === latestButton) {
            status.textContent = error.message;
        }
    }
}

/** Return a button that opens one trial. */
function makeTrialButton(entry, task) {
    const passed = entry.outcome_passed && entry.process_passed;
    const button = makeElement(
        'button', { type: 'button', 'aria-pressed': 'false' },
        `Trial ${entry.trial}: `, makeGrade(passed),
    );
    button.addEventListener(
        'click', () => openTrial(button, entry.file, task),
    );
    return button;
}

/** Return the cells for a task's results, or none before results exist. */
function makeResultCells(result, task) {
    if (!result) {
        return [];
    }
    return [
        ...['outcome', 'process'].map((grade) => makeElement(
            'td', { class: 'count' },
            formatCount(result[`${grade}_passes`], result.trials),
        )),
        makeElement('td', {}, makeElement(
            'div', { class: 'trial-buttons' },
            ...result.trial_files.map((entry) => makeTrialButton(entry, task)),
        )),
    ];
}

/** Return a table row for a task. */
function makeTaskRow(task, result) {
    return makeRow(
        makeTaskCell(task),
        makeElement('td', {}, categoryNames[task.category]),
        makeElement('td', { class: 'count' }, String(task.difficulty)),
        ...makeResultCells(result, task),
    );
}

/** Show the tasks that match the filters. */
function showTasks(tasks, models) {
    // Read the filters and find the chosen model's results.
    const { model, category, result: resultFilter } = filters.elements;
    const results = models[model.value]?.tasks ?? [];
    const findResult = (task) =>
        results.find((result) => result.task_id === task.id);

    // Keep the tasks that match. Before any results exist, keep them all.
    const isInCategory = (task) =>
        ['all', task.category].includes(category.value);
    const hasRun = (task) => !results.length || findResult(task);
    const matchesResult = (task) =>
        resultTests[resultFilter.value](findResult(task));
    const chosen = tasks.filter((task) =>
        isInCategory(task) && hasRun(task) && matchesResult(task));

    // Replace the table, and close a transcript that may no longer be listed.
    tableBody.replaceChildren(
        ...chosen.map((task) => makeTaskRow(task, findResult(task))),
    );
    latestButton = null;
    transcriptArea.hidden = true;
    status.textContent = `Showing ${chosen.length} of ${tasks.length} tasks.`;
}

/** Fill in the filter choices. Some appear only when there are results. */
function setUpFilters(models) {
    // Add a choice for each category and model.
    const { model, category } = filters.elements;
    category.append(...Object.entries(categoryNames).map(
        ([value, name]) => makeElement('option', { value }, name),
    ));
    model.append(...models.map((entry, index) => makeElement(
        'option', { value: index }, entry.title ?? entry.model.name,
    )));

    // Show the parts of the page that need results, or say there are none.
    for (const element of document.querySelectorAll('[data-needs-results]')) {
        element.hidden = !models.length;
    }
    document.querySelector('#no-results').hidden = models.length > 0;
}

/** Load the data and show the table. */
async function setUpTasks() {
    const [summary, tasks] = await Promise.all([
        loadData('summary.json'), loadData('tasks.json'),
    ]);
    showDryRunBanner(summary);
    setUpFilters(summary.models);
    const stage = new URLSearchParams(location.search).get('stage');
    const index = summary.models.findIndex((entry) => entry.stage === stage);
    if (index >= 0) {
        filters.elements.model.value = String(index);
    }
    filters.addEventListener('change', () => showTasks(tasks, summary.models));
    showTasks(tasks, summary.models);
}

startPage(setUpTasks, status);
