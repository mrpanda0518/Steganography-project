// Wait for the DOM to be fully loaded
document.addEventListener('DOMContentLoaded', function() {

    // ----- ENCODE PAGE -----
    const encodeForm = document.getElementById('encode-form');
    if (encodeForm) {
        const resultDiv = document.getElementById('result');
        const capacityInfo = document.getElementById('capacity-info');
        const fileTypeSelect = document.getElementById('file_type');
        const textInputDiv = document.getElementById('text-input');
        const fileInputDiv = document.getElementById('file-input');
        const textArea = document.getElementById('text_content');
        const fileInput = document.getElementById('data_file');

        // Toggle between text and file input
        if (fileTypeSelect) {
            fileTypeSelect.addEventListener('change', function(e) {
                if (e.target.value === 'text') {
                    textInputDiv.style.display = 'block';
                    fileInputDiv.style.display = 'none';
                    if (fileInput) fileInput.required = false;
                } else {
                    textInputDiv.style.display = 'none';
                    fileInputDiv.style.display = 'block';
                    if (fileInput) fileInput.required = true;
                }
            });
        }

        // Capacity check when image is selected
        const coverImageInput = document.getElementById('cover_image');
        if (coverImageInput) {
            coverImageInput.addEventListener('change', async function(e) {
                const file = e.target.files[0];
                if (!file) return;
                const formData = new FormData();
                formData.append('cover_image', file);
                try {
                    const response = await fetch('/check_capacity', { method: 'POST', body: formData });
                    const data = await response.json();
                    if (data.success && capacityInfo) {
                        capacityInfo.innerHTML = `📦 Available capacity: <strong>${data.text}</strong>`;
                    }
                } catch (err) {
                    console.error('Capacity check failed:', err);
                }
            });
        }

        // Encode form submission
        encodeForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const formData = new FormData();
            const coverImage = coverImageInput?.files[0];
            const password = document.getElementById('password')?.value;
            const fileType = fileTypeSelect?.value;

            // Validation
            if (!coverImage) {
                showResult(resultDiv, 'Please select an image.', 'error');
                return;
            }
            if (!password || password.length < 4) {
                showResult(resultDiv, 'Password must be at least 4 characters.', 'error');
                return;
            }

            formData.append('cover_image', coverImage);
            formData.append('password', password);
            formData.append('file_type', fileType);

            if (fileType === 'text') {
                const text = textArea?.value.trim();
                if (!text) {
                    showResult(resultDiv, 'Please enter text to hide.', 'error');
                    return;
                }
                formData.append('text_content', text);
            } else {
                const dataFile = fileInput?.files[0];
                if (!dataFile) {
                    showResult(resultDiv, 'Please select a file.', 'error');
                    return;
                }
                formData.append('data_file', dataFile);
            }

            try {
                const response = await fetch('/encode', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Encoding failed');
                }

                // Success: display random key and image preview
                if (resultDiv) {
                    resultDiv.innerHTML = `
                        <div class="success">
                            <p>✅ Encoding successful!</p>
                            <p><strong>Random Key:</strong> ${data.random_key}</p>
                            <p>Save this key to decode the image later.</p>
                            <img src="data:image/png;base64,${data.transformed_image}" style="max-width: 100%; margin-top: 10px;">
                            <br>
                            <a href="data:image/png;base64,${data.transformed_image}" download="stego_image.png" class="download-link">Download Stego Image</a>
                        </div>
                    `;
                }
            } catch (error) {
                showResult(resultDiv, error.message, 'error');
            }
        });
    }

    // ----- DECODE PAGE -----
    const decodeForm = document.getElementById('decode-form');
    if (decodeForm) {
        const resultDiv = document.getElementById('result');

        decodeForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const formData = new FormData();
            const transformedImage = document.getElementById('transformed_image')?.files[0];
            const randomKey = document.getElementById('random_key')?.value.trim();
            const password = document.getElementById('password')?.value;

            if (!transformedImage) {
                showResult(resultDiv, 'Please select an image.', 'error');
                return;
            }
            if (!randomKey) {
                showResult(resultDiv, 'Please enter the random key.', 'error');
                return;
            }
            if (!password) {
                showResult(resultDiv, 'Please enter the password.', 'error');
                return;
            }

            formData.append('transformed_image', transformedImage);
            formData.append('random_key', randomKey);
            formData.append('password', password);

            try {
                const response = await fetch('/decode', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.error || 'Decoding failed');
                }

                // Server returns the file directly – trigger download
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                // Try to get filename from Content-Disposition header
                const contentDisposition = response.headers.get('Content-Disposition');
                let filename = 'extracted_file';
                if (contentDisposition) {
                    const match = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
                    if (match && match[1]) {
                        filename = match[1].replace(/['"]/g, '');
                    }
                }
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);

                showResult(resultDiv, '✅ Decoding successful! File downloaded.', 'success');
            } catch (error) {
                showResult(resultDiv, error.message, 'error');
            }
        });
    }

    // Helper function to display messages
    function showResult(element, message, type) {
        if (element) {
            element.innerHTML = `<div class="${type}">${message}</div>`;
        } else {
            console.error('Result element not found:', message);
        }
    }
});