/** Return a JSON file from the data folder. */
export async function loadData(path) {
    const response = await fetch(`data/${path}`);
    if (!response.ok) {
        throw new Error(`Could not load ${path} (${response.status})`);
    }
    return response.json();
}

/** Show the banner when the page is a preview built from scripted output. */
export function showDryRunBanner(summary) {
    document.querySelector('#dry-run').hidden = !summary.dry_run;
}

/** Run a page's setup, and say so on the page if its data cannot load. */
export async function startPage(setUp, messageArea) {
    try {
        await setUp();
    } catch (error) {
        messageArea.textContent = `This page could not load. ${error.message}`;
        throw error;
    }
}
