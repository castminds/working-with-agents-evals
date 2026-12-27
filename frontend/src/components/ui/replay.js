import { makeElement, makeGrade } from './elements.js';
import { SHARED_CRITERION } from './transcript.js';

/** Return a call's arguments and result as text. */
function describeStep({ arguments: sent, result }) {
    return `Arguments\n${JSON.stringify(sent, null, 2)}\n\n` +
        `Result\n${JSON.stringify(result, null, 2)}`;
}

/** Return a grade with the checks that failed, or how many passed. */
function makeGradeSummary(title, { passed, checks }, criteria) {
    const failed = checks.filter((check) => !check.passed);
    const reasons = failed.map((check) => makeElement(
        'li', {}, criteria[check.criterion - 1] ?? SHARED_CRITERION,
    ));
    return [
        makeElement('h3', {}, `${title}: `, makeGrade(passed)),
        passed
            ? makeElement('p', {}, `All ${checks.length} checks passed.`)
            : makeElement('ul', {}, ...reasons),
    ];
}

/** Let the reader step through two scripted trials and see their grades. */
export function setUpReplay({ replays, example }) {
    const choices = [...document.querySelectorAll('[data-replay]')];
    const stepList = document.querySelector('#replay-steps');
    const next = document.querySelector('#next-step');
    const grades = document.querySelector('#replay-grades');
    let replay;
    let current;

    /** Show one call, and the grades once the last call is reached. */
    function showStep(index) {
        current = index;
        const step = replay.steps[index];
        const isLast = index === replay.steps.length - 1;
        stepList.querySelector('[aria-current]')
            ?.removeAttribute('aria-current');
        stepList.querySelectorAll('button')[index]
            .setAttribute('aria-current', 'step');
        document.querySelector('#step-name').textContent =
            `Step ${step.step} of ${replay.steps.length}: ${step.tool}`;
        const detail = document.querySelector('#step-detail');
        detail.textContent = describeStep(step);
        detail.scrollTop = 0;
        next.textContent = isLast ? 'Start over' : 'Next step';
        grades.replaceChildren(...(isLast
            ? Object.entries(replay.grades).flatMap(([name, grade]) =>
                makeGradeSummary(
                    name === 'outcome' ? 'Outcome' : 'Process', grade,
                    example.success_criteria,
                ))
            : [makeElement(
                'p', { class: 'muted' }, 'Grades appear after the last step.',
            )]));
    }

    /** Return a list item with a button that opens one call. */
    function makeStepItem(step, index) {
        const button = makeElement(
            'button', { type: 'button' }, `${step.step} ${step.tool}`,
        );
        button.addEventListener('click', () => showStep(index));
        return makeElement('li', {}, button);
    }

    /** Switch to one of the two examples, at its first call. */
    function showReplay(name) {
        replay = replays[name];
        for (const choice of choices) {
            const isChosen = choice.dataset.replay === name;
            choice.setAttribute('aria-pressed', isChosen);
        }
        stepList.replaceChildren(...replay.steps.map(makeStepItem));
        showStep(0);
    }

    for (const choice of choices) {
        choice.addEventListener(
            'click', () => showReplay(choice.dataset.replay),
        );
    }
    next.addEventListener(
        'click', () => showStep((current + 1) % replay.steps.length),
    );
    showReplay('passing');
}
