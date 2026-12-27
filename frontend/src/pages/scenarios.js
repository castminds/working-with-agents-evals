import { loadData } from '../api/data.js';
import { startPage } from '../components/layout/page.js';
import { makeElement } from '../components/ui/elements.js';

const status = document.querySelector('#status');
const filters = document.querySelector('#filters');
const list = document.querySelector('#scenarios');

/** Return a paragraph that starts with a label in bold. */
function makeLabeledText(label, text) {
    return makeElement(
        'p', {}, makeElement('strong', {}, `${label}: `), text,
    );
}

/** Return a card for one scenario, with what to look for folded away. */
function makeScenarioCard(scenario) {
    return makeElement(
        'li', { class: 'card' },
        makeElement(
            'p', { class: 'number' },
            `Scenario ${scenario.number}, ${scenario.stakes} stakes`,
        ),
        makeElement('p', {}, scenario.story),
        ...scenario.follow_ups.map(
            (text) => makeLabeledText('Then the user says', text),
        ),
        makeElement(
            'details', {},
            makeElement('summary', {}, 'What to look for'),
            makeLabeledText('Great', scenario.great),
            makeLabeledText('Needs work', scenario.needs_work),
        ),
    );
}

/** Return a heading and cards for one habit. */
function makeHabitGroup(habit, scenarios) {
    return makeElement(
        'div', { class: 'scenario-group' },
        makeElement('h2', {}, habit),
        makeElement(
            'ul', { class: 'cards' }, ...scenarios.map(makeScenarioCard),
        ),
    );
}

/** Show the scenarios that match the filters, grouped by habit. */
function showScenarios(scenarios, habits) {
    const { habit: habitFilter, stakes } = filters.elements;
    const chosen = scenarios.filter((scenario) =>
        ['all', scenario.habit].includes(habitFilter.value) &&
        ['all', scenario.stakes].includes(stakes.value));
    const groups = habits
        .map((habit) => [
            habit, chosen.filter((scenario) => scenario.habit === habit),
        ])
        .filter(([, matches]) => matches.length);
    list.replaceChildren(
        ...groups.map(([habit, matches]) => makeHabitGroup(habit, matches)),
    );
    status.textContent =
        `Showing ${chosen.length} of ${scenarios.length} scenarios.`;
}

/** Load the scenarios, fill in the filter, and show them all. */
async function setUpScenarios() {
    const scenarios = await loadData('scenarios.json');
    const habits = [...new Set(scenarios.map(({ habit }) => habit))];
    filters.elements.habit.append(...habits.map(
        (habit) => makeElement('option', { value: habit }, habit),
    ));
    filters.addEventListener('change', () => showScenarios(scenarios, habits));
    showScenarios(scenarios, habits);
}

startPage(setUpScenarios, status);
