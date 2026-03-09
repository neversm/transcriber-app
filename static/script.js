const fileInput = document.getElementById('fileInput');
const imagePreview = document.getElementById('imagePreview');
const pdfPreview = document.getElementById('pdfPreview');
const transcribeBtn = document.getElementById('transcribeBtn');
const outputText = document.getElementById('outputText');
const copyBtn = document.getElementById('copyBtn');
const loading = document.getElementById('loading');

// Handle File Selection and Dynamic Preview
fileInput.addEventListener('change', function() {
    const file = this.files[0];
    
    // Hide both previews initially
    imagePreview.style.display = 'none';
    pdfPreview.style.display = 'none';
    imagePreview.src = '';
    pdfPreview.src = '';

    if (file) {
        const fileURL = URL.createObjectURL(file);
        
        if (file.type === "application/pdf") {
            // Show PDF preview
            pdfPreview.src = fileURL;
            pdfPreview.style.display = 'block';
        } else if (file.type.startsWith("image/")) {
            // Show Image preview
            imagePreview.src = fileURL;
            imagePreview.style.display = 'block';
        }
    }
});

// Handle the Transcription process
transcribeBtn.addEventListener('click', async () => {
    const file = fileInput.files[0];
    if (!file) {
        alert("Please select a file first.");
        return;
    }

    // Package the file to send to Python
    const formData = new FormData();
    formData.append('file', file);

    // Update UI to show loading state
    transcribeBtn.disabled = true;
    loading.style.display = 'block';
    outputText.value = '';

    try {
        const response = await fetch('/transcribe', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            outputText.value = data.text; // Output the result
        } else {
            alert("API Error: " + data.error);
        }
    } catch (error) {
        alert("A network error occurred.");
        console.error(error);
    } finally {
        // Reset UI
        transcribeBtn.disabled = false;
        loading.style.display = 'none';
    }
});

// One-Click Copy functionality
copyBtn.addEventListener('click', () => {
    if (!outputText.value) {
        alert("No text to copy yet!");
        return;
    }
    
    navigator.clipboard.writeText(outputText.value).then(() => {
        const originalText = copyBtn.innerText;
        copyBtn.innerText = "Copied!";
        setTimeout(() => {
            copyBtn.innerText = originalText;
        }, 2000);
    }).catch(err => {
        alert("Failed to copy text. Please copy manually.");
    });
});