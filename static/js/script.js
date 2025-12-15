document.addEventListener('DOMContentLoaded', () => {
    const reportForm = document.getElementById('reportForm');
    const generateBtn = document.getElementById('generateBtn');
    const btnText = generateBtn.querySelector('.btn-text');
    const loader = generateBtn.querySelector('.loader');
    const resultSection = document.getElementById('resultSection');
    const statusMessage = document.getElementById('statusMessage');
    const resetBtn = document.getElementById('resetBtn');
    const downloadPdf = document.getElementById('downloadPdf');
    const downloadDocx = document.getElementById('downloadDocx');

    reportForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        // UI State: Loading
        setLoading(true);
        hideError();
        resultSection.classList.add('hidden');

        const formData = {
            topic: document.getElementById('topic').value.trim(),
            pages: parseInt(document.getElementById('pages').value),
            level: document.getElementById('level').value
        };

        try {
            const response = await fetch('/generate-report', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to generate report');
            }

            // Success
            handleSuccess(data);

        } catch (error) {
            showError(error.message);
        } finally {
            setLoading(false);
        }
    });

    resetBtn.addEventListener('click', () => {
        resultSection.classList.add('hidden');
        reportForm.reset();
        hideError();
    });

    function setLoading(isLoading) {
        generateBtn.disabled = isLoading;
        if (isLoading) {
            loader.classList.remove('hidden');
            btnText.textContent = 'Generating... (This may take a minute)';
        } else {
            loader.classList.add('hidden');
            btnText.textContent = 'Generate Academic Report';
        }
    }

    function handleSuccess(data) {
        resultSection.classList.remove('hidden');
        downloadPdf.href = data.pdf_url;
        downloadDocx.href = data.docx_url;

        // Scroll to result
        resultSection.scrollIntoView({ behavior: 'smooth' });
    }

    function showError(message) {
        statusMessage.textContent = `Error: ${message}`;
        statusMessage.className = 'status-panel status-error';
        statusMessage.classList.remove('hidden');
    }

    function hideError() {
        statusMessage.classList.add('hidden');
    }
});
