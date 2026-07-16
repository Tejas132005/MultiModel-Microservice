document.addEventListener('DOMContentLoaded', () => {

    // Theme Toggle
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const html = document.documentElement;

    // Load saved theme
    const savedTheme = localStorage.getItem('theme') || 'light';
    html.setAttribute('data-bs-theme', savedTheme);
    updateThemeIcon(savedTheme);

    themeToggle.addEventListener('click', () => {
        const currentTheme = html.getAttribute('data-bs-theme');
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        html.setAttribute('data-bs-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        updateThemeIcon(newTheme);
    });

    function updateThemeIcon(theme) {
        if (theme === 'dark') {
            themeIcon.classList.remove('bi-moon-fill');
            themeIcon.classList.add('bi-sun-fill');
        } else {
            themeIcon.classList.remove('bi-sun-fill');
            themeIcon.classList.add('bi-moon-fill');
        }
    }

    // Backend Health Check
    async function checkBackendStatus() {
        const badge = document.getElementById('backend-status');
        try {
            const response = await fetch(`${API.DOCUMENTS}`, { method: 'GET' });
            if (response.ok) {
                badge.textContent = 'Backend Active';
                badge.classList.remove('bg-danger');
                badge.classList.add('bg-success');
            } else {
                throw new Error();
            }
        } catch (e) {
            badge.textContent = 'Backend Offline';
            badge.classList.remove('bg-success');
            badge.classList.add('bg-danger');
        }
    }

    checkBackendStatus();
    // Periodic health check every 30 seconds
    setInterval(checkBackendStatus, 30000);
});
