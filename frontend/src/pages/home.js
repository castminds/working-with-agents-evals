import { loadData } from '../api/data.js';
import { startPage } from '../components/layout/page.js';
import { makeElement } from '../components/ui/elements.js';

const status = document.querySelector('#status');
const setupList = document.querySelector('#setups');

/** Return the large figure and the words for one setup. */
function makeSetupFigure(setup, taskCount) {
    const { name, careless, good_tasks_passed: finished } = setup;
    return makeElement(
        'li', {},
        makeElement(
            'span', { class: 'figure' },
            `${careless.tasks_with_surprises} of ${taskCount}`,
        ),
        makeElement('strong', {}, 'tasks with surprises'),
        makeElement('span', {}, name),
        makeElement(
            'span', { class: 'muted small' },
            `A good agent finished ${finished} of ${taskCount}`,
        ),
    );
}

/** Load the setup results and show one figure for each. */
async function setUpHome() {
    const { tasks, setups } = await loadData('setups.json');
    setupList.replaceChildren(...setups.map(
        (setup) => makeSetupFigure(setup, tasks),
    ));
}

startPage(setUpHome, status);
