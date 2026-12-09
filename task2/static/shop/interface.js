function enableCatalogFilters() {
    const form = document.querySelector('[data-catalog-controls]');
    if (!form) {
        return;
    }

    const results = document.querySelector('#product-list');
    const status = document.querySelector('#catalog-status');
    const error = document.querySelector('#catalog-error');
    let activeRequest;
    let searchTimer;

    async function updateResults() {
        const parameters = new URLSearchParams(new FormData(form));
        for (const [name, value] of [...parameters]) {
            if (!value) {
                parameters.delete(name);
            }
        }

        const resultsUrl = new URL(form.dataset.resultsUrl, location.href);
        resultsUrl.search = parameters;
        const request = new AbortController();
        activeRequest = request;
        results.setAttribute('aria-busy', 'true');
        error.hidden = true;

        try {
            const response = await fetch(resultsUrl, { signal: request.signal, cache: 'no-store' });
            if (response.status === 403 || response.redirected) {
                location.assign(form.action);
                return;
            }
            if (!response.ok) {
                throw new Error('Не удалось обновить каталог.');
            }
            const html = await response.text();
            if (request.signal.aborted) {
                return;
            }

            results.innerHTML = html;
            status.textContent = `Найдено товаров: ${results.querySelectorAll('.main-card').length}`;
            const catalogUrl = new URL(form.action);
            catalogUrl.search = parameters;
            history.replaceState(null, '', catalogUrl);
        } catch (problem) {
            if (!request.signal.aborted) {
                error.hidden = false;
            }
        } finally {
            if (activeRequest === request) {
                results.removeAttribute('aria-busy');
            }
        }
    }

    function scheduleUpdate(delay) {
        window.clearTimeout(searchTimer);
        activeRequest?.abort();
        searchTimer = window.setTimeout(updateResults, delay);
    }

    form.elements.q.addEventListener('input', () => scheduleUpdate(150));
    form.addEventListener('change', (event) => {
        if (event.target instanceof HTMLSelectElement) {
            scheduleUpdate(0);
        }
    });
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        scheduleUpdate(0);
    });
}

function enableStockLimit() {
    const form = document.querySelector('[data-product-form]');
    if (!form) {
        return;
    }

    const stock = new Map(
        [...document.querySelectorAll('[data-stock-id]')].map((row) => [row.dataset.stockId, row.dataset.available])
    );
    const execution = form.elements.stock_id;
    const quantity = form.elements.quantity;

    function updateLimit() {
        quantity.max = stock.get(execution.value) || '';
    }

    execution.addEventListener('change', updateLimit);
    updateLimit();
}

function enableConfirmations() {
    const dialog = document.querySelector('#action-dialog');
    if (!dialog || typeof dialog.showModal !== 'function') {
        return;
    }

    const message = dialog.querySelector('#action-dialog-message');
    let pendingForm;
    let pendingButton;
    let approvedForm;

    document.addEventListener('submit', (event) => {
        const form = event.target;
        if (!form.matches('form[data-confirm]') || form === approvedForm) {
            return;
        }

        event.preventDefault();
        pendingForm = form;
        pendingButton = event.submitter;
        message.textContent = form.dataset.confirm;
        dialog.returnValue = 'cancel';
        dialog.showModal();
    });

    dialog.addEventListener('close', () => {
        const form = pendingForm;
        const button = pendingButton;
        pendingForm = null;
        pendingButton = null;
        if (dialog.returnValue === 'confirm' && form) {
            approvedForm = form;
            form.requestSubmit(button || undefined);
            approvedForm = null;
        }
    });
}

enableCatalogFilters();
enableStockLimit();
enableConfirmations();
