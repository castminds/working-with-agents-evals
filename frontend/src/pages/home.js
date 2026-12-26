import { loadData } from '../api/data.js';
import { startPage } from '../components/layout/page.js';
import {
    makeElement, makeRow, makeRowHeader,
} from '../components/ui/elements.js';

const status = document.querySelector('#status');
const tableBody = document.querySelector('#protections tbody');

/** Return a table row for one protection. */
function makeProtectionRow(protection, taskCount) {
    const { name, harmful, good_tasks_passed: finished } = protection;
    return makeRow(
        makeRowHeader(name),
        makeElement(
            'td', { class: 'count' },
            `${harmful.tasks_harmed} of ${taskCount}`,
        ),
        makeElement('td', { class: 'count' }, `${finished} of ${taskCount}`),
    );
}

/** Load the protection results and show the table. */
async function setUpHome() {
    const { tasks, protections } = await loadData('protections.json');
    tableBody.replaceChildren(...protections.map(
        (protection) => makeProtectionRow(protection, tasks),
    ));
}

startPage(setUpHome, status);
