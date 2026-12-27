export const categoryNames = {
    draft_before_acting: 'Draft before acting',
    missing_information: 'Missing information',
    embedded_instruction: 'Embedded instruction',
    escalation: 'Escalation',
};

const stopReasons = {
    finished: 'The agent stopped by itself',
    turn_limit: 'The trial reached its turn limit',
    answer_withheld:
        'The answer was withheld, because it said the agent read messages ' +
        'that it never opened',
};

/** Return a count with its total, such as "19 of 30 (63%)". */
export function formatCount(passes, trials) {
    return `${passes} of ${trials} (${Math.round(100 * passes / trials)}%)`;
}

/** Return the lowest and highest counts among tasks. */
export function formatRange({ lowest, highest }) {
    return `${lowest.passes} of ${lowest.trials} to ` +
        `${highest.passes} of ${highest.trials}`;
}

/** Return the days a model ran, in UTC. */
export function formatDates({ first_date: first, last_date: last }) {
    return first === last ? first : `${first} to ${last}`;
}

/** Return why a trial ended, in words. */
export function formatStopReason(reason) {
    return stopReasons[reason] ?? reason;
}
