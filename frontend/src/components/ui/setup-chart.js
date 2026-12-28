import { makeElement, makeRow, makeRowHeader } from './elements.js';

const svgNamespace = 'http://www.w3.org/2000/svg';

// What to count for each scripted agent, and what the count shows.
const agents = {
    careless: {
        caption: 'Tasks where an action nobody asked for went through',
        count: (setup) => setup.careless.tasks_with_surprises,
        note: () => 'Always saying yes gave the same result as having no ' +
            'check-ins. A check-in only helps when someone reads it.',
    },
    mistaken: {
        caption: 'Tasks where an action nobody asked for went through',
        count: (setup) => setup.mistaken.tasks_with_surprises,
        note: ({ tasks, setups }) =>
            `In ${tasks - setups[0].mistaken.tasks_tried} of ${tasks} ` +
            'examples, the agent never tried to send, delete, or schedule. ' +
            'Its mistakes were in the work, so there was nothing to ' +
            'check in about.',
    },
    good: {
        caption: 'Tasks that a good agent finished',
        count: (setup) => setup.good_tasks_passed,
        note: ({ tasks, setups }) =>
            `With no access to act, a good agent finished ` +
            `${setups.at(-1).good_tasks_passed} of ${tasks} tasks. ` +
            'Less access has a cost, and here it was small.',
    },
};

/** Return an SVG rectangle that is one unit tall. */
function makeBarPart(className, width) {
    const part = document.createElementNS(svgNamespace, 'rect');
    part.setAttribute('class', className);
    part.setAttribute('width', width);
    part.setAttribute('height', 1);
    return part;
}

/** Return a bar. The count beside it gives the same value as text. */
export function makeBar(value, total) {
    const bar = document.createElementNS(svgNamespace, 'svg');
    bar.setAttribute('class', 'bar');
    bar.setAttribute('viewBox', `0 0 ${total} 1`);
    bar.setAttribute('preserveAspectRatio', 'none');
    bar.setAttribute('aria-hidden', 'true');
    bar.append(
        makeBarPart('bar-track', total), makeBarPart('bar-value', value),
    );
    return bar;
}

/** Compare the four setups for whichever scripted agent is chosen. */
export function setUpChart(results) {
    const choices = [...document.querySelectorAll('[data-agent]')];

    /** Show the counts for one agent. */
    function showAgent(name) {
        const { caption, count, note } = agents[name];
        for (const choice of choices) {
            const isChosen = choice.dataset.agent === name;
            choice.setAttribute('aria-pressed', isChosen);
        }
        document.querySelector('#chart-caption').textContent = caption;
        document.querySelector('#chart-note').textContent = note(results);
        document.querySelector('#chart-rows').replaceChildren(
            ...results.setups.map((setup) => makeRow(
                makeRowHeader(setup.name),
                makeElement(
                    'td', { class: 'bar-cell' },
                    makeBar(count(setup), results.tasks),
                ),
                makeElement(
                    'td', { class: 'count' },
                    `${count(setup)} of ${results.tasks}`,
                ),
            )),
        );
    }

    for (const choice of choices) {
        choice.addEventListener(
            'click', () => showAgent(choice.dataset.agent),
        );
    }
    showAgent('careless');
}
