import { makeElement } from './elements.js';
import { makeBar } from './setup-chart.js';

/** Keep each cohort separate, including trials that failed verification. */
function makeCohortRow({ title, audit }) {
    const { verified, trials } = audit.counts;
    const rate = Number((100 * verified / trials).toFixed(2));
    return makeElement(
        'div', { class: 'cohort-row' },
        makeElement('span', {}, title),
        makeBar(verified, trials),
        makeElement('strong', {}, `${verified}/${trials} (${rate}%)`),
    );
}

/** Both pages read the same replayed counts as the target table. */
export function showCohorts(models) {
    const chart = document.querySelector('#cohort-chart');
    chart.replaceChildren(
        makeElement('h3', {}, 'Verified combined success by evaluation'),
        ...models.map(makeCohortRow),
    );
    chart.hidden = false;
}
