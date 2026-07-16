// Handles chat UI updates
window.ChatUI = {
    outputPanel: document.getElementById('output-panel'),
    outModel: document.getElementById('out-model'),
    outQuestion: document.getElementById('out-question'),
    outWarning: document.getElementById('out-warning'),
    outWarningText: document.getElementById('out-warning-text'),
    outAnswer: document.getElementById('out-answer'),
    outTime: document.getElementById('out-time'),
    outRetrieved: document.getElementById('out-retrieved'),
    outReranked: document.getElementById('out-reranked'),
    rawDataAccordion: document.getElementById('raw-data-accordion'),
    outRawData: document.getElementById('out-raw-data'),

    clearOutput() {
        this.outputPanel.classList.add('d-none');
        this.outWarning.classList.add('d-none');
        this.outAnswer.innerHTML = '';
        this.rawDataAccordion.classList.add('d-none');
        this.outRawData.textContent = '';
        this.outTime.textContent = '0.0s';
        this.outRetrieved.textContent = '0';
        this.outReranked.textContent = '0';
    },

    showWarning(msg) {
        this.outWarning.classList.remove('d-none');
        this.outWarningText.textContent = msg;
    },

    renderOutput(question, model, answer, time, retrievedCount = 0, rerankedCount = 0, rawData = null) {
        this.outputPanel.classList.remove('d-none');
        this.outQuestion.textContent = question || "N/A";
        this.outModel.textContent = model || document.getElementById('active-model-display').textContent;
        this.outTime.textContent = `${Number(time).toFixed(2)}s`;
        this.outRetrieved.textContent = retrievedCount;
        this.outReranked.textContent = rerankedCount;
        
        if (answer) {
            // Check for strict warning
            if (answer.toLowerCase().includes("not related to the uploaded document")) {
                this.showWarning("The AI determined that the question is not related to the uploaded document.");
            } else {
                this.outWarning.classList.add('d-none');
            }
            
            // simple markdown bold parsing for better formatting
            let formattedAnswer = answer.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            // convert newlines to br
            formattedAnswer = formattedAnswer.replace(/\n/g, '<br>');
            this.outAnswer.innerHTML = formattedAnswer;
        } else {
            this.outAnswer.innerHTML = '<span class="text-muted fst-italic">No answer generated.</span>';
        }

        if (rawData) {
            this.rawDataAccordion.classList.remove('d-none');
            this.outRawData.textContent = JSON.stringify(rawData, null, 2);
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    const questionInput = document.getElementById('question-input');
    const btnClear = document.getElementById('btn-clear');

    btnClear.addEventListener('click', () => {
        questionInput.value = '';
        ChatUI.clearOutput();
    });

    questionInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            document.getElementById('btn-run-ai').click();
        }
    });
});
