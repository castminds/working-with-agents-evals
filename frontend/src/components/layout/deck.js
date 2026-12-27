import { makeElement } from '../ui/elements.js';

// presentation.css shows one slide at a time at the same sizes.
const deckSize = window.matchMedia(
    '(min-width: 900px) and (min-height: 560px)',
);

const keyMoves = {
    ArrowRight: 1, PageDown: 1, ' ': 1, ArrowLeft: -1, PageUp: -1,
};

/** Return whether a key press belongs to the control that has focus. */
function isUsedByControl(event) {
    if (event.key.startsWith('Arrow')) {
        return event.target.closest('select, pre, .table-frame');
    }
    if (event.key === ' ') {
        return event.target.closest('a, button, select');
    }
    return event.target.closest('select');
}

/** Turn full screen on or off. A browser may refuse, which is fine. */
async function toggleFullscreen() {
    try {
        if (document.fullscreenElement) {
            await document.exitFullscreen();
        } else {
            await document.documentElement.requestFullscreen();
        }
    } catch (error) {
        console.warn(`Full screen is not available. ${error.message}`);
    }
}

/** Show the full screen button only where the browser allows it. */
function setUpFullscreen(button) {
    button.hidden = !document.fullscreenEnabled;
    button.addEventListener('click', toggleFullscreen);
    document.addEventListener('fullscreenchange', () => {
        button.textContent = document.fullscreenElement
            ? 'Exit full screen' : 'Full screen';
    });
}

/** Fill the list that jumps to any slide. */
function fillSlideList(list, slides) {
    list.append(...slides.map((slide, index) => makeElement(
        'option', { value: index },
        `${index + 1}. ${slide.querySelector('h1, h2').textContent}`,
    )));
}

/** Turn the page's sections into slides with controls and key presses. */
export function setUpDeck() {
    const slides = [...document.querySelectorAll('.slide')];
    const previous = document.querySelector('#previous-slide');
    const next = document.querySelector('#next-slide');
    const list = document.querySelector('#slide-list');
    const number = document.querySelector('#slide-number');
    let current = 0;

    /** Show a slide, and keep its link in the address bar. */
    function showSlide(index) {
        current = Math.min(Math.max(index, 0), slides.length - 1);
        slides.forEach((slide, position) => {
            slide.classList.toggle('is-current', position === current);
        });
        list.value = current;
        number.textContent = `${current + 1} of ${slides.length}`;
        previous.setAttribute('aria-disabled', current === 0);
        next.setAttribute('aria-disabled', current === slides.length - 1);
        history.replaceState(null, '', `#${slides[current].id}`);
    }

    /** Show the slide named in the address, if there is one. */
    function showLinkedSlide() {
        const index = slides.findIndex(
            (slide) => `#${slide.id}` === location.hash,
        );
        if (index >= 0) {
            showSlide(index);
        }
    }

    /** Move through the slides, unless a control needs the key. */
    function handleKey(event) {
        const hasModifier = event.ctrlKey || event.metaKey || event.altKey;
        if (!deckSize.matches || hasModifier || isUsedByControl(event)) {
            return;
        }
        if (event.key in keyMoves) {
            const isBack = event.key === ' ' && event.shiftKey;
            showSlide(current + (isBack ? -1 : keyMoves[event.key]));
        } else if (event.key === 'Home') {
            showSlide(0);
        } else if (event.key === 'End') {
            showSlide(slides.length - 1);
        } else if (event.key.toLowerCase() === 'f') {
            toggleFullscreen();
        } else {
            return;
        }
        event.preventDefault();
    }

    // Connect the controls.
    fillSlideList(list, slides);
    setUpFullscreen(document.querySelector('#fullscreen'));
    previous.addEventListener('click', () => showSlide(current - 1));
    next.addEventListener('click', () => showSlide(current + 1));
    list.addEventListener('change', () => showSlide(Number(list.value)));
    document.addEventListener('keydown', handleKey);
    window.addEventListener('hashchange', showLinkedSlide);

    // Start on the linked slide. Without a link, leave the address alone.
    slides[0].classList.add('is-current');
    number.textContent = `1 of ${slides.length}`;
    previous.setAttribute('aria-disabled', true);
    showLinkedSlide();
    document.querySelector('#deck-controls').hidden = false;
    document.documentElement.classList.add('is-deck');
}
