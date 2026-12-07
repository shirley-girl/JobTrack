console.log('JobTrack main.js loaded');

document.addEventListener('DOMContentLoaded', () => {

    // Get Kanban elements.
    const board = document.querySelector('.kanban-board');
    const message = document.getElementById('kanban-message');

    // Do nothing on pages without the Kanban board.
    if (!board) return;

    const cards = board.querySelectorAll('.kanban-card');
    const columns = board.querySelectorAll('.kanban-column-body');

    // Get the CSRF token.

    function getCSRFToken() {
        const csrfInput = document.querySelector(
            '#csrf-form input[name="csrfmiddlewaretoken"]'
        );

        if (csrfInput) {
            return csrfInput.value;
        }

        return null;
    }
    // Display feedback.
    function showMessage(text, success) {
        if (!message) return;

        message.textContent = text;
        message.className = success ?
            'mb-3 small text-success' :
            'mb-3 small text-danger';
    }

    // Update the column counts and empty messages.
    function updateColumnCounts() {
        board.querySelectorAll('.kanban-column').forEach(column => {

            const dropArea = column.querySelector('.kanban-column-body');
            const count = column.querySelector('.kanban-count');
            const emptyMessage = column.querySelector('.kanban-empty');

            const cardCount = dropArea.querySelectorAll('.kanban-card').length;

            if (count) {
                count.textContent = cardCount;
            }

            if (emptyMessage) {
                emptyMessage.classList.toggle(
                    'd-none',
                    cardCount > 0
                );
            }
        });
    }

    // Synchronise the dropdown with the card status.
    function syncDropdown(card, status) {
        const select = card.querySelector('.kanban-status-select');

        if (select) {
            select.value = status;
        }
    }

    // Send the status update to Django.
    async function saveStatus(card, newStatus) {

        const url = card.dataset.updateUrl;
        const csrfToken = getCSRFToken();

        if (!url || !csrfToken) {
            showMessage('Unable to submit the status update. Please refresh the page.', false);
            return false;
        }

        const formData = new URLSearchParams();
        formData.append('status', newStatus);

        try {
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: formData,
                credentials: 'same-origin'
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || 'Status update failed.');
            }

            card.dataset.status = newStatus;

            showMessage(data.message, true);

            return true;

        } catch (error) {
            showMessage(error.message, false);
            return false;
        }
    }

    // Move a card and save its new status.
    async function moveCard(card, targetColumn) {

        const oldColumn = card.parentElement;
        const oldStatus = card.dataset.status;
        const newStatus = targetColumn.dataset.status;

        if (oldStatus === newStatus) {
            return;
        }

        // Prevent multiple updates to the same card.
        if (card.dataset.updating === 'true') {
            return;
        }

        card.dataset.updating = 'true';

        // Move the card visually.
        targetColumn.appendChild(card);
        syncDropdown(card, newStatus);
        updateColumnCounts();

        // Save the new status.
        const success = await saveStatus(card, newStatus);

        if (!success) {
            // Restore the card if the update fails.
            oldColumn.appendChild(card);
            syncDropdown(card, oldStatus);
        }

        delete card.dataset.updating;

        updateColumnCounts();
    }

    // Enable drag-and-drop on application cards.
    cards.forEach(card => {

        card.addEventListener('dragstart', event => {

            if (card.dataset.updating === 'true') {
                event.preventDefault();
                return;
            }

            event.dataTransfer.setData(
                'text/plain',
                card.dataset.applicationId
            );

            event.dataTransfer.effectAllowed = 'move';

            card.classList.add('dragging');
        });

        card.addEventListener('dragend', () => {
            card.classList.remove('dragging');

            columns.forEach(column => {
                column.classList.remove('drag-over');
            });
        });

    });

    // Handle dropping cards into columns.
    columns.forEach(column => {

        column.addEventListener('dragover', event => {
            event.preventDefault();

            event.dataTransfer.dropEffect = 'move';
            column.classList.add('drag-over');
        });

        column.addEventListener('dragleave', event => {

            if (!column.contains(event.relatedTarget)) {
                column.classList.remove('drag-over');
            }

        });

        column.addEventListener('drop', async event => {

            event.preventDefault();
            column.classList.remove('drag-over');

            const applicationId = event.dataTransfer.getData('text/plain');

            const card = board.querySelector(
                `.kanban-card[data-application-id="${applicationId}"]`
            );

            if (!card || card.dataset.updating === 'true') {
                return;
            }

            await moveCard(card, column);

        });

    });

    // Handle manual status selection.
    board.querySelectorAll('.kanban-status-select').forEach(select => {

        select.addEventListener('change', async() => {

            const applicationId = select.dataset.applicationId;

            const card = board.querySelector(
                `.kanban-card[data-application-id="${applicationId}"]`
            );

            if (!card || card.dataset.updating === 'true') {
                return;
            }

            const newStatus = select.value;

            const targetColumn = board.querySelector(
                `.kanban-column-body[data-status="${newStatus}"]`
            );

            if (!targetColumn) {
                syncDropdown(card, card.dataset.status);
                return;
            }

            await moveCard(card, targetColumn);

        });

    });

    // Set initial column counts.
    updateColumnCounts();

});