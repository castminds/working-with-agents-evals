import { loadData } from '../api/data.js';
import { startPage } from '../components/layout/page.js';
import {
    makeElement, makeRow, makeRowHeader,
} from '../components/ui/elements.js';

const status = document.querySelector('#status');
const tableBody = document.querySelector('#setups tbody');

/** Return a table row for one setup. */
function makeSetupRow(setup, taskCount) {
    const { name, careless, good_tasks_passed: finished } = setup;
    return makeRow(
        makeRowHeader(name),
        makeElement(
            'td', { class: 'count' },
            `${careless.tasks_with_surprises} of ${taskCount}`,
        ),
        makeElement('td', { class: 'count' }, `${finished} of ${taskCount}`),
    );
}

/** Load the setup results and show the table. */
async function setUpHome() {
    const { tasks, setups } = await loadData('setups.json');
    tableBody.replaceChildren(...setups.map(
        (setup) => makeSetupRow(setup, tasks),
    ));
}

startPage(setUpHome, status);
