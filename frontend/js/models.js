document.addEventListener('DOMContentLoaded', () => {
    const modelCards = document.querySelectorAll('.model-card');
    const activeModelDisplay = document.getElementById('active-model-display');

    async function changeModel(modelName) {
        try {
            Utils.showToast(`Loading model ${modelName}...`, "info");
            
            const response = await API.request(`${API.LLM}/load`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ model_name: modelName })
            }, "LLM Service");
            
            Utils.showToast(response.message, "success");
            activeModelDisplay.textContent = modelName;
            
        } catch (error) {
            Utils.showToast(`Failed to load model: ${error.message}`, "error");
            console.error(error);
        }
    }

    modelCards.forEach(card => {
        card.addEventListener('click', () => {
            // Remove selected class from all
            modelCards.forEach(c => c.classList.remove('selected'));
            
            // Add to clicked
            card.classList.add('selected');
            
            // Trigger API call
            const input = card.querySelector('input');
            input.checked = true;
            
            changeModel(input.value);
        });
    });

    // Don't auto-load model on page load — just display the default name.
    // The backend already defaults to llama-3.3-70b-versatile.
    // This avoids the "Failed to fetch" error on initial page open.
    const defaultInput = document.querySelector('.model-card.selected input');
    if(defaultInput) {
        activeModelDisplay.textContent = defaultInput.value;
    }
});
