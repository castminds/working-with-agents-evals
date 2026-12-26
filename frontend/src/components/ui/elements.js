/**
 * Return a new element. Text is always added as text, never as HTML, because
 * transcripts hold whatever a model wrote.
 */
export function makeElement(tag, attributes = {}, ...children) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
    }
    element.append(...children);
    return element;
}

/** Return a table row from cells that are already elements. */
export function makeRow(...cells) {
    return makeElement('tr', {}, ...cells);
}

/** Return a header cell for a row. */
export function makeRowHeader(...children) {
    return makeElement('th', { scope: 'row' }, ...children);
}

/** Return the word "pass" or "fail". The word carries the meaning. */
export function makeGrade(passed) {
    const word = passed ? 'pass' : 'fail';
    return makeElement('span', { class: word }, word);
}
