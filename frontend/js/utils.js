const Utils = {
    /**
     * Show a Bootstrap Toast notification
     */
    showToast(message, type = "success") {
        const container = document.querySelector('.toast-container');
        const bgClass = type === "success" ? "bg-success" : (type === "error" ? "bg-danger" : "bg-primary");
        const icon = type === "success" ? "bi-check-circle" : (type === "error" ? "bi-x-circle" : "bi-info-circle");
        
        const toastHtml = `
            <div class="toast align-items-center text-white ${bgClass} border-0 mb-2 fade-in" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="d-flex">
                    <div class="toast-body">
                        <i class="bi ${icon} me-2"></i> ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            </div>
        `;
        
        container.insertAdjacentHTML('beforeend', toastHtml);
        const toastElement = container.lastElementChild;
        const toast = new bootstrap.Toast(toastElement, { delay: 4000 });
        toast.show();
        
        toastElement.addEventListener('hidden.bs.toast', () => {
            toastElement.remove();
        });
    },

    /**
     * Set loading state
     */
    setLoading(isLoading, stepText = "Processing...") {
        const loadingState = document.getElementById('loading-state');
        const buttons = document.querySelectorAll('.action-buttons button, #btn-clear');
        const stepElement = document.getElementById('loading-step-text');
        
        if (isLoading) {
            loadingState.classList.remove('d-none');
            stepElement.textContent = stepText;
            buttons.forEach(btn => btn.disabled = true);
        } else {
            loadingState.classList.add('d-none');
            buttons.forEach(btn => btn.disabled = false);
        }
    },

    updateLoadingStep(stepText) {
        document.getElementById('loading-step-text').textContent = stepText;
    },

    /**
     * Format bytes to readable string
     */
    formatBytes(bytes, decimals = 2) {
        if (!+bytes) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
    },

    /**
     * Add execution log to the table
     */
    addLog(service, url, status, duration) {
        const tbody = document.getElementById('logs-tbody');
        const time = new Date().toLocaleTimeString();
        
        let statusBadge = "bg-secondary";
        if (status === "Success") statusBadge = "bg-success";
        else if (status.startsWith("Error") || status === "Failed") statusBadge = "bg-danger";

        const shortUrl = new URL(url).pathname;

        const row = document.createElement('tr');
        row.className = "log-entry";
        row.innerHTML = `
            <td>${time}</td>
            <td class="fw-bold">${service}</td>
            <td><span class="badge ${statusBadge}">${status}</span></td>
            <td>${duration}s</td>
            <td class="text-truncate" style="max-width: 150px;" title="${url}">${shortUrl}</td>
        `;
        
        tbody.prepend(row);
    }
};

window.Utils = Utils;
