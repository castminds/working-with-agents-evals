const dataFolder = new URL('../data/', import.meta.url);

/** Return a JSON file from the data folder. */
export async function loadData(path) {
    const response = await fetch(new URL(path, dataFolder), {
        cache: 'no-cache',
    });
    if (!response.ok) {
        throw new Error(`Could not load ${path} (${response.status})`);
    }
    return response.json();
}
