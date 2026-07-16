// Global state to store current document info
window.AppState = {
    documentId: null,
    filePath: null,
    embeddedDocumentId: null,
    chunkCount: 0,
};

document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    
    const progressContainer = document.getElementById('upload-progress-container');
    const progressBar = document.getElementById('upload-progress-bar');
    const uploadFilename = document.getElementById('upload-filename');
    const uploadPercentage = document.getElementById('upload-percentage');
    const uploadSize = document.getElementById('upload-size');
    const uploadStatusText = document.getElementById('upload-status-text');
    const uploadSuccess = document.getElementById('upload-success');

    // Drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    });

    fileInput.addEventListener('change', function() {
        handleFiles(this.files);
    });

    function handleFiles(files) {
        if (files.length === 0) return;
        const file = files[0];
        
        if (file.type !== "application/pdf") {
            Utils.showToast("Only PDF files are allowed", "error");
            return;
        }
        
        uploadFile(file);
    }

    function uploadFile(file) {
        // Reset UI
        uploadSuccess.classList.add('d-none');
        progressContainer.classList.remove('d-none');
        uploadFilename.textContent = file.name;
        uploadSize.textContent = Utils.formatBytes(file.size);
        progressBar.style.width = '0%';
        uploadPercentage.textContent = '0%';
        uploadStatusText.textContent = 'Uploading...';

        const formData = new FormData();
        formData.append('file', file);

        const xhr = new XMLHttpRequest();
        const startTime = performance.now();
        
        xhr.upload.addEventListener("progress", (event) => {
            if (event.lengthComputable) {
                const percentComplete = Math.round((event.loaded / event.total) * 100);
                progressBar.style.width = percentComplete + '%';
                uploadPercentage.textContent = percentComplete + '%';
            }
        });

        xhr.addEventListener("load", () => {
            const duration = ((performance.now() - startTime) / 1000).toFixed(2);
            if (xhr.status >= 200 && xhr.status < 300) {
                const response = JSON.parse(xhr.responseText);
                
                // Store in global state (reset embed cache for new upload)
                window.AppState.documentId = response.document_id;
                window.AppState.filePath = response.file_path;
                window.AppState.embeddedDocumentId = null;
                window.AppState.chunkCount = 0;
                
                progressBar.classList.remove('progress-bar-animated');
                progressBar.classList.add('bg-success');
                uploadStatusText.textContent = 'Complete';
                uploadSuccess.classList.remove('d-none');
                
                Utils.showToast("Document Uploaded Successfully", "success");
                Utils.addLog("Document Service", API.DOCUMENTS + "/upload", "Success", duration);
            } else {
                uploadStatusText.textContent = 'Failed';
                progressBar.classList.add('bg-danger');
                let err = "Upload failed";
                try { err = JSON.parse(xhr.responseText).detail || err; } catch(e){}
                Utils.showToast(err, "error");
                Utils.addLog("Document Service", API.DOCUMENTS + "/upload", "Error", duration);
            }
        });

        xhr.addEventListener("error", () => {
            uploadStatusText.textContent = 'Error';
            progressBar.classList.add('bg-danger');
            Utils.showToast("Network error during upload", "error");
        });

        xhr.open("POST", `${API.DOCUMENTS}/upload`);
        xhr.send(formData);
    }
});
