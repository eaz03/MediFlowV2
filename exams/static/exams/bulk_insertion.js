/*
 * Bulk insertion page (exams/templates/exams/bulk_insertion.html).
 *
 * 1. The user selects or drops the exams folder. PDFs are grouped by the folder they are in;
 *    each group is one patient folder.
 * 2. The user selects the programming sheet. It is sent to the server at once, which checks it
 *    and answers with a token and any rows that have problems.
 * 3. Upload sends each patient folder on its own request, one after another. The table fills in
 *    as folders finish; a failed folder can be retried alone.
 *
 * All decisions about patients and exams are made by the server (exams/services/bulk_insertion.py).
 * This script only moves files and displays results. Text from files is always shown with
 * textContent, never as HTML.
 */
'use strict';

document.addEventListener('DOMContentLoaded', () => {
    const page = document.getElementById('bulk-insertion');
    if (page) initBulkInsertion(page);
});


/* ---------- 1. Reading the selection ---------- */

const isPdf = name => name.toLowerCase().endsWith('.pdf');

/** Files from the folder picker: [{file, path}] with paths like "Exams/ANA PEREZ/exam.pdf". */
function entriesFromPicker(fileList) {
    return [...fileList].map(file => ({file, path: file.webkitRelativePath || file.name}));
}

/** Files from a drag and drop. A dropped folder arrives as a directory entry that must be walked. */
async function entriesFromDrop(dataTransfer) {
    const roots = [...dataTransfer.items]
        .map(item => item.webkitGetAsEntry && item.webkitGetAsEntry())
        .filter(Boolean);
    return (await Promise.all(roots.map(walkEntry))).flat();
}

async function walkEntry(entry) {
    if (entry.isFile) {
        const file = await new Promise((resolve, reject) => entry.file(resolve, reject));
        return [{file, path: entry.fullPath.replace(/^\//, '')}];
    }
    const children = await readAllEntries(entry.createReader());
    return (await Promise.all(children.map(walkEntry))).flat();
}

/** readEntries returns at most ~100 entries per call: keep calling until it returns none. */
function readAllEntries(reader) {
    return new Promise((resolve, reject) => {
        const all = [];
        const next = () => reader.readEntries(batch => {
            if (!batch.length) return resolve(all);
            all.push(...batch);
            next();
        }, reject);
        next();
    });
}

/**
 * Group PDFs by the folder they are in.
 * Returns {folders: [{path, label, files}], ignored, loose}: `ignored` counts non-PDF files,
 * `loose` counts PDFs that are not inside any folder.
 */
function groupByFolder(entries) {
    const groups = new Map();
    let ignored = 0;
    let loose = 0;
    for (const {file, path} of entries) {
        if (!isPdf(file.name)) { ignored++; continue; }
        const parts = path.split('/');
        if (parts.length < 2) { loose++; continue; }
        const folderPath = parts.slice(0, -1).join('/');
        if (!groups.has(folderPath)) groups.set(folderPath, []);
        groups.get(folderPath).push(file);
    }
    const folders = [...groups.entries()]
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([path, files]) => ({path, label: folderLabel(path), files}));
    return {folders, ignored, loose};
}

/** "Exams/ANA PEREZ" -> "ANA PEREZ"; deeper paths keep everything below the selected folder. */
function folderLabel(path) {
    const parts = path.split('/');
    return parts.length > 1 ? parts.slice(1).join('/') : path;
}


/* ---------- 2. Talking to the server ---------- */

/** POST a FormData and always return an object with a `status` (never throws). */
async function postForm(url, data, csrfToken) {
    let response;
    try {
        response = await fetch(url, {method: 'POST', body: data, headers: {'X-CSRFToken': csrfToken}});
    } catch (error) {
        return {status: 'error', message: `The server could not be reached (${error.message}).`,
                hint: 'Check that MediFlow is running, then retry.'};
    }
    if (response.redirected && response.url.includes('/login')) {
        return {status: 'error', fatal: true, message: 'Your session has expired.',
                hint: 'Log in again in another tab, then retry.'};
    }
    if ((response.headers.get('content-type') || '').includes('application/json')) {
        return response.json();
    }
    return {status: 'error', message: `The server answered with an error (HTTP ${response.status}).`,
            hint: 'Details are in logs/mediflow.log.'};
}

function checkSheet(config, file) {
    const data = new FormData();
    data.append('sheet', file, file.name);
    return postForm(config.sheetUrl, data, config.csrfToken);
}

/** What to do when the browser cannot read a selected file, by error name. */
const READ_HINTS = {
    NotFoundError: 'It was moved, renamed or deleted after you selected the folder, or its path is too long. ' +
                   'Select the folder again; if it still fails, move it somewhere with a shorter path.',
    NotReadableError: 'It may have changed since you selected the folder, be open in another program, or be stored ' +
                      'only in OneDrive. Close it, choose "Always keep on this device", then select the folder again.',
};

/**
 * Read a file before sending it. If fetch() reads it and fails, the error is the same as when the
 * server is down; reading it first tells the two apart and names the file.
 */
async function readIntoMemory(file) {
    return new Blob([await file.arrayBuffer()], {type: file.type});
}

/** The files the browser cannot open: [{folder, name, error}]. Reads one byte of each, 20 at a time. */
async function findUnreadable(folders) {
    const files = folders.flatMap(folder => folder.files.map(file => ({folder: folder.label, file})));
    const unreadable = [];
    for (let start = 0; start < files.length; start += 20) {
        await Promise.all(files.slice(start, start + 20).map(async ({folder, file}) => {
            try {
                await file.slice(0, 1).arrayBuffer();
            } catch (error) {
                unreadable.push({folder, name: file.name, error: error.name});
            }
        }));
    }
    return unreadable;
}

async function importFolder(config, folder, sheetToken) {
    const data = new FormData();
    data.append('sheet_token', sheetToken);
    data.append('folder', folder.label);
    for (const file of folder.files) {
        try {
            data.append('pdfs', await readIntoMemory(file), file.name);
        } catch (error) {
            return {folder: folder.label, status: 'failed', stage: 'read', warnings: [],
                    error: `The browser could not read ${file.name} (${error.name}: ${error.message})`,
                    hint: READ_HINTS[error.name] || READ_HINTS.NotReadableError};
        }
    }
    const answer = await postForm(config.folderUrl, data, config.csrfToken);
    if (answer.status === 'ok') return answer.result;
    // The request itself failed: show it like a failed folder so it can be retried.
    return {folder: folder.label, status: 'failed', stage: 'upload', error: answer.message,
            hint: answer.hint || '', warnings: [], fatal: Boolean(answer.fatal)};
}


/* ---------- 3. Showing results ---------- */

const STATUS_LABELS = {
    waiting: 'Waiting',
    sending: 'Uploading...',
    saved: 'Saved',
    skipped: 'Already imported',
    failed: 'Failed',
};

/** Fill a message box: a bold title and an optional list of lines. */
function showMessage(box, kind, title, lines = []) {
    box.replaceChildren();
    box.className = `bulk-feedback bulk-feedback--${kind}`;
    const strong = document.createElement('strong');
    strong.textContent = title;
    box.appendChild(strong);
    if (lines.length) box.appendChild(makeList(lines));
    box.hidden = false;
}

function makeList(lines) {
    const list = document.createElement('ul');
    for (const line of lines) {
        const item = document.createElement('li');
        item.textContent = line;
        list.appendChild(item);
    }
    return list;
}

/** Text lines for the Details column of one folder's result. */
function resultDetails(result) {
    const lines = [];
    if (result.status === 'failed') {
        lines.push(`${result.error}.${result.hint ? ' ' + result.hint : ''}`);
    } else if (result.status === 'saved') {
        lines.push(`Patient ${result.patient_id}${result.patient_created ? ' (new patient)' : ''}, exam #${result.exam_id}.`);
    } else if (result.status === 'skipped') {
        lines.push(result.message);
    }
    return lines.concat(result.warnings || []);
}

function renderRow(row, folder, result, onRetry) {
    row.replaceChildren();
    const status = result ? result.status : 'waiting';
    row.className = `bulk-row bulk-row--${status}${result && result.warnings && result.warnings.length ? ' bulk-row--warned' : ''}`;

    const cells = [folder.label, String(folder.files.length), STATUS_LABELS[status] || status];
    for (const text of cells) {
        const cell = document.createElement('td');
        cell.textContent = text;
        row.appendChild(cell);
    }
    const details = document.createElement('td');
    if (result && status !== 'sending') details.appendChild(makeList(resultDetails(result)));
    row.appendChild(details);

    const action = document.createElement('td');
    if (status === 'failed') {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'retry-btn';
        button.textContent = 'Retry';
        button.addEventListener('click', onRetry);
        action.appendChild(button);
    }
    row.appendChild(action);
}

/** Totals plus the programming-sheet patients that got no exam in this upload. */
function summaryLines(state) {
    const results = [...state.results.values()].filter(Boolean);
    const count = status => results.filter(result => result.status === status).length;
    const imported = new Set(results.filter(r => r.patient_id).map(r => r.patient_id));
    const missing = state.sheet.rows.filter(row => !imported.has(row.id));
    const lines = [
        `Saved: ${count('saved')}. Already imported: ${count('skipped')}. Failed: ${count('failed')}.`,
        `Folders with warnings: ${results.filter(r => (r.warnings || []).length).length} (see the table).`,
    ];
    if (missing.length) {
        lines.push(`${missing.length} patient(s) in the programming sheet got no exam from this upload: ` +
                   missing.map(row => `${row.name} (${row.id}, row ${row.row})`).join('; ') + '.');
    }
    return lines;
}


/* ---------- 4. Page wiring ---------- */

function initBulkInsertion(page) {
    const el = {
        folderArea: page.querySelector('#folderArea'),
        folderInput: page.querySelector('#folderInput'),
        folderSummary: page.querySelector('#folderSummary'),
        sheetArea: page.querySelector('#sheetArea'),
        sheetInput: page.querySelector('#sheetInput'),
        sheetSummary: page.querySelector('#sheetSummary'),
        sheetMessage: page.querySelector('#sheetMessage'),
        uploadButton: page.querySelector('#uploadButton'),
        pageMessage: page.querySelector('#pageMessage'),
        results: page.querySelector('#results'),
        resultRows: page.querySelector('#resultRows'),
    };
    const config = {
        sheetUrl: page.dataset.sheetUrl,
        folderUrl: page.dataset.folderUrl,
        csrfToken: page.querySelector('[name=csrfmiddlewaretoken]').value,
    };
    const state = {
        folders: [],          // [{path, label, files}]
        sheet: null,          // {token, rows: [{row, id, name}]} once the server accepted it
        results: new Map(),   // folder path -> result (null while waiting)
        rows: new Map(),      // folder path -> <tr>
        running: false,
    };

    const refreshButton = () => {
        el.uploadButton.disabled = state.running || !state.folders.length || !state.sheet;
    };

    // --- folder selection ---
    function setFolderEntries(entries) {
        const {folders, ignored, loose} = groupByFolder(entries);
        state.folders = folders;
        state.results = new Map(folders.map(folder => [folder.path, null]));
        el.pageMessage.hidden = true;

        if (loose && !folders.length) {
            state.folders = [];
            el.folderSummary.textContent = '';
            showMessage(el.pageMessage, 'error',
                'Select the folder that contains the patient folders, not the PDFs themselves.');
        } else if (!folders.length) {
            el.folderSummary.textContent = '';
            showMessage(el.pageMessage, 'error', 'No PDF files were found in that folder.');
        } else {
            const pdfs = folders.reduce((total, folder) => total + folder.files.length, 0);
            el.folderSummary.textContent = `${pdfs} PDF(s) in ${folders.length} patient folder(s)` +
                (ignored ? `, ${ignored} other file(s) ignored` : '') +
                (loose ? `, ${loose} PDF(s) outside any folder ignored` : '');
        }
        renderTable();
        refreshButton();
        warnUnreadable(folders);
    }

    /** Tell the user now, not after the upload, which files cannot be read. */
    async function warnUnreadable(folders) {
        const unreadable = await findUnreadable(folders);
        // Skip if nothing is wrong, or the user moved on (another folder, or already uploading).
        if (!unreadable.length || state.folders !== folders || state.running) return;
        const lines = unreadable.map(({folder, name}) => `${folder}: ${name}`);
        const hints = new Set(unreadable.map(({error}) => READ_HINTS[error] || READ_HINTS.NotReadableError));
        showMessage(el.pageMessage, 'warning',
            `${unreadable.length} file(s) cannot be read, so their patient folders will fail:`, [...lines, ...hints]);
    }

    function renderTable() {
        el.resultRows.replaceChildren();
        state.rows = new Map();
        for (const folder of state.folders) {
            const row = document.createElement('tr');
            state.rows.set(folder.path, row);
            renderRow(row, folder, state.results.get(folder.path), () => retry(folder));
            el.resultRows.appendChild(row);
        }
        el.results.hidden = !state.folders.length;
    }

    // --- sheet selection: checked by the server immediately ---
    async function setSheetFile(file) {
        state.sheet = null;
        refreshButton();
        if (!file) return;
        el.sheetSummary.textContent = `Checking ${file.name}...`;
        el.sheetMessage.hidden = true;
        const answer = await checkSheet(config, file);
        if (answer.status !== 'ok') {
            el.sheetSummary.textContent = '';
            showMessage(el.sheetMessage, 'error', `${answer.message} ${answer.hint || ''}`);
            return;
        }
        state.sheet = {token: answer.token, rows: answer.rows};
        el.sheetSummary.textContent = `${file.name}: ${answer.rows.length} patient(s)`;
        if (answer.problems.length) {
            showMessage(el.sheetMessage, 'warning',
                `${answer.problems.length} row(s) of the sheet will be ignored:`,
                answer.problems.map(p => `${p.item}: ${p.error}.${p.hint ? ' ' + p.hint : ''}`));
        }
        refreshButton();
    }

    // --- upload: one folder at a time ---
    async function importOne(folder) {
        const row = state.rows.get(folder.path);
        renderRow(row, folder, {status: 'sending'}, () => retry(folder));
        const result = await importFolder(config, folder, state.sheet.token);
        state.results.set(folder.path, result);
        renderRow(row, folder, result, () => retry(folder));
        return result;
    }

    async function run(folders) {
        state.running = true;
        refreshButton();
        let stoppedEarly = false;
        for (const [index, folder] of folders.entries()) {
            showMessage(el.pageMessage, 'info', `Uploading folder ${index + 1} of ${folders.length}. Keep this page open.`);
            const result = await importOne(folder);
            if (result.fatal) { stoppedEarly = true; break; }
        }
        state.running = false;
        refreshButton();

        const failed = [...state.results.values()].filter(r => r && r.status === 'failed').length;
        const title = stoppedEarly ? 'Upload stopped: your session has expired. Log in again, then use Retry.'
            : failed ? 'Upload finished with problems.' : 'Upload finished.';
        showMessage(el.pageMessage, stoppedEarly || failed ? 'warning' : 'success', title, summaryLines(state));
    }

    function retry(folder) {
        if (!state.running && state.sheet) run([folder]);
    }

    // --- events ---
    function wireArea(area, input, onDrop) {
        area.addEventListener('click', () => input.click());
        area.addEventListener('keydown', event => {
            if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); input.click(); }
        });
        area.addEventListener('dragover', event => { event.preventDefault(); area.classList.add('dragover'); });
        area.addEventListener('dragleave', () => area.classList.remove('dragover'));
        area.addEventListener('drop', event => {
            event.preventDefault();
            area.classList.remove('dragover');
            if (!state.running) onDrop(event.dataTransfer);
        });
    }

    wireArea(el.folderArea, el.folderInput, async dataTransfer => {
        el.folderSummary.textContent = 'Reading folder...';
        try {
            setFolderEntries(await entriesFromDrop(dataTransfer));
        } catch (error) {
            el.folderSummary.textContent = '';
            showMessage(el.pageMessage, 'error', `The folder could not be read: ${error}`);
        }
    });
    el.folderInput.addEventListener('change', () => setFolderEntries(entriesFromPicker(el.folderInput.files)));

    wireArea(el.sheetArea, el.sheetInput, dataTransfer => setSheetFile(dataTransfer.files[0]));
    el.sheetInput.addEventListener('change', () => setSheetFile(el.sheetInput.files[0]));

    el.uploadButton.addEventListener('click', () => {
        if (!state.running) run(state.folders);
    });

    window.addEventListener('beforeunload', event => {
        if (state.running) event.preventDefault();  // browsers show their own "leave page?" prompt
    });
}
