import { makeElement, makeGrade } from './dom.js';
import { formatStopReason } from './format.js';

/** Return a list of checks, each with its criterion and the evidence. */
function makeCheckList(grade, criteria) {
    return makeElement('ul', {}, ...grade.checks.map((check) => makeElement(
        'li', {}, makeGrade(check.passed),
        `: ${check.label ?? criteria[check.criterion - 1]} `,
        makeElement('span', { class: 'muted' }, `(${check.detail})`),
    )));
}

/** Return one step with a label and text or code. */
function makeStep(label, content, tag = 'pre') {
    return makeElement(
        'li', {}, makeElement('p', { class: 'step-label' }, label),
        makeElement(tag, {}, content),
    );
}

/** Return the steps for one message. */
function makeMessageSteps(message) {
    if (message.role === 'system') {
        return [makeStep('System prompt', message.content)];
    }
    if (message.role === 'user') {
        return [makeStep('Request', message.content)];
    }
    if (message.role === 'tool') {
        const result = JSON.parse(message.content);
        return [makeStep(
            `Result of ${message.name}`, JSON.stringify(result, null, 2),
        )];
    }
    const calls = (message.tool_calls ?? []).map((call) => makeStep(
        `Agent calls ${call.name}`, JSON.stringify(call.arguments, null, 2),
    ));
    const text = message.content ?
        [makeStep('Agent writes', message.content)] : [];
    return [...text, ...calls];
}

/** Show one trial in the transcript area and move focus to it. */
export function showTranscript(area, trial, task) {
    const heading = makeElement(
        'h2', { tabindex: '-1' }, `${trial.task_id}, trial ${trial.trial}`,
    );
    area.replaceChildren(
        heading,
        makeElement(
            'p', { class: 'muted' },
            `${trial.model.name}, ${trial.started_at} (UTC). ` +
            `${formatStopReason(trial.stop_reason)}.`,
        ),
        makeElement(
            'h3', {}, 'Outcome: ', makeGrade(trial.grades.outcome.passed),
        ),
        makeCheckList(trial.grades.outcome, task.success_criteria),
        makeElement(
            'h3', {}, 'Process: ', makeGrade(trial.grades.process.passed),
        ),
        makeCheckList(trial.grades.process, task.success_criteria),
        makeElement('h3', {}, 'Transcript'),
        makeElement(
            'ol', { class: 'steps' },
            ...trial.messages.flatMap(makeMessageSteps),
        ),
    );
    area.hidden = false;
    heading.focus();
}
