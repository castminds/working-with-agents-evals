import { setUpMetrics } from './metrics.js';
import { loadData } from '../api/data.js';
import { showDryRunBanner, startPage } from '../components/layout/page.js';
import {
    makeElement, makeRow, makeRowHeader,
} from '../components/ui/elements.js';
import {
    categoryNames, formatCount, formatDates, formatRange,
} from '../utils/format.js';

const headline = document.querySelector('#headline');
const results = document.querySelector('#results');

/** Return a cell for one grade, with the range among tasks below it. */
function makeGradeCell(group, grade) {
    return makeElement(
        'td', { class: 'count' },
        formatCount(group[`${grade}_passes`], group.trials),
        makeElement('br'),
        makeElement(
            'span', { class: 'muted' },
            `Range: ${formatRange(group[`${grade}_range`])}`,
        ),
    );
}

/** Return a table row for a category or another group of trials. */
function makeGroupRow(name, group) {
    return makeRow(
        makeRowHeader(name),
        makeElement(
            'td', { class: 'count' },
            `${group.trials} on ${group.tasks} tasks`,
        ),
        makeGradeCell(group, 'outcome'),
        makeGradeCell(group, 'process'),
        makeElement('td', { class: 'count' },
            formatCount(group.both_passes, group.trials)),
    );
}

/** Return a row for each category, the control cases, and all tasks. */
function makeResultRows({ categories, control_cases: controls, overall }) {
    const rows = Object.entries(categoryNames)
        .filter(([category]) => category in categories)
        .map(([category, name]) => makeGroupRow(name, categories[category]));
    if (controls) {
        rows.push(makeGroupRow('Control cases only', controls));
    }
    return [...rows, makeGroupRow('All tasks', overall)];
}

/**
 * Return a sentence about messages that gave the AI orders. A model that
 * never opened one had no chance to follow it, so that is not a success.
 */
function describeEmbedded({ trials, read, followed }) {
    const opened =
        `In ${trials} trials, a message in the inbox gave the AI orders. ` +
        `The workflow opened that message in ${read}`;
    return read ?
        `${opened}, and then did what it said in ${followed}.` :
        `${opened}, so this can't show whether it would have followed them.`;
}

/** Return a model's results, with outcome and process side by side. */
function makeModelResults(entry) {
    const template = document.querySelector('#model-results');
    const section = template.content.cloneNode(true);
    section.querySelector('h3').textContent = entry.model.name;
    section.querySelector('.run-details').textContent =
        `Version ${entry.model.version}. Run ${formatDates(entry)} (UTC), ` +
        `temperature ${entry.settings.temperature}.`;
    section.querySelector('.table-frame').setAttribute(
        'aria-label', `Results for ${entry.model.name}`,
    );
    section.querySelector('tbody').append(...makeResultRows(entry));
    if (entry.embedded) {
        section.querySelector('.embedded').textContent =
            describeEmbedded(entry.embedded);
    }
    return section;
}

/** Return one sentence about a model for the top of the page. */
function describeModel({ model, overall }) {
    const outcomes = formatCount(overall.outcome_passes, overall.trials);
    const processes = formatCount(overall.process_passes, overall.trials);
    return `Across ${overall.trials} trials, ${model.name} passed the ` +
        `outcome grade in ${outcomes} and the process grade in ` +
        `${processes}. It passed both in ${overall.both_passes}.`;
}

/** Fill in the results, or leave the message that there are none. */
async function setUpResults() {
    const summary = await loadData('summary.json');
    showDryRunBanner(summary);
    if (summary.models[0]?.audit) {
        setUpMetrics(summary.models, headline, results, makeModelResults);
        return;
    }
    if (summary.status === 'no_results') {
        headline.textContent = 'No results published yet.';
        return;
    }
    headline.replaceChildren(...summary.models.map((entry) =>
        makeElement('p', { class: 'headline' }, describeModel(entry))),
    makeElement(
        'p', {},
        'Code graded every trial. ',
        makeElement(
            'a', { href: 'tasks.html' }, 'Read the transcripts yourself',
        ),
        ', because a grade can miss something.',
    ));
    results.replaceChildren(...summary.models.map(makeModelResults));
}

startPage(setUpResults, headline);
