const uploadForm = document.getElementById('uploadForm');
const audioInput = document.getElementById('audioFile');
const fileNameDisplay = document.getElementById('fileNameDisplay');
const loading = document.getElementById('loading');
const resultArea = document.getElementById('resultArea');

// File select hone par naam dikhao
audioInput.addEventListener('change', function() {
    if (this.files[0]) {
        const file = this.files[0];
        const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
        fileNameDisplay.innerHTML = `
            <i class="fas fa-check-circle" style="color:#22c55e; font-size:1.5rem;"></i><br>
            <strong style="color:#4f46e5;">${file.name}</strong><br>
            <span style="color:#64748b; font-size:0.85rem;">Size: ${sizeMB} MB</span>
        `;
        document.getElementById('dropArea').style.borderColor = '#22c55e';
        document.getElementById('dropArea').style.background = '#f0fdf4';
    }
});

// Drag and drop support
const dropArea = document.getElementById('dropArea');

dropArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropArea.style.borderColor = '#4f46e5';
    dropArea.style.background = '#eff6ff';
});

dropArea.addEventListener('dragleave', () => {
    dropArea.style.borderColor = '#cbd5e1';
    dropArea.style.background = '#f8fafc';
});

dropArea.addEventListener('drop', (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file) {
        audioInput.files = e.dataTransfer.files;
        const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
        fileNameDisplay.innerHTML = `
            <i class="fas fa-check-circle" style="color:#22c55e; font-size:1.5rem;"></i><br>
            <strong style="color:#4f46e5;">${file.name}</strong><br>
            <span style="color:#64748b; font-size:0.85rem;">Size: ${sizeMB} MB</span>
        `;
        dropArea.style.borderColor = '#22c55e';
        dropArea.style.background = '#f0fdf4';
    }
});

uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!audioInput.files[0]) {
        alert("Please select an audio file!");
        return;
    }

    loading.classList.remove('hidden');
    resultArea.classList.add('hidden');

    const formData = new FormData();
    formData.append('audio_file', audioInput.files[0]);

    try {
        const response = await fetch('/process', { method: 'POST', body: formData });
        const data = await response.json();

        if (data.success) {
            document.getElementById('transcriptionText').innerText = data.transcription;
            document.getElementById('summaryText').innerText = data.summary;
            resultArea.classList.remove('hidden');

            // FIX: Reset - sirf ek icon show ho, double nahi
            fileNameDisplay.innerHTML = `<i class="fas fa-cloud-upload-alt" style="font-size:1.5rem; color:#94a3b8;"></i><br>Drag & drop or click to upload audio`;
            dropArea.style.borderColor = '#cbd5e1';
            dropArea.style.background = '#f8fafc';
            audioInput.value = '';
        } else {
            alert("Error: " + data.error);
        }
    } catch (error) {
        alert("Server connection failed!");
    } finally {
        loading.classList.add('hidden');
    }
});

// DOWNLOAD LOGICS
document.getElementById('downloadPdf').addEventListener('click', () => {
    const element = document.getElementById('exportContent');
    html2pdf().from(element).save('AI_Notes.pdf');
});

document.getElementById('downloadWord').addEventListener('click', () => {
    const text = document.getElementById('exportContent').innerText;
    const blob = new Blob(['\ufeff', text], { type: 'application/msword' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'AI_Notes.doc';
    link.click();
});

document.getElementById('downloadText').addEventListener('click', () => {
    const text = document.getElementById('exportContent').innerText;
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'AI_Notes.txt';
    link.click();
});