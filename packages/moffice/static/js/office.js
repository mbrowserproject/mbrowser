document.addEventListener('DOMContentLoaded', async () => {
    // 1. Fetch CSRF Token
    try {
        const response = await fetch('/api/csrf-token');
        const data = await response.json();
        window.csrfToken = data.token;
    } catch (error) {
        console.error('Failed to fetch CSRF token', error);
    }

    // 2. API Handlers
    document.getElementById('generate-word').addEventListener('click', async () => {
        const htmlContent = document.getElementById('editor').innerHTML;
        try {
            const response = await fetch('/api/mword/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': window.csrfToken
                },
                body: JSON.stringify({ html: htmlContent })
            });
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'document.docx';
                document.body.appendChild(a);
                a.click();
                a.remove();
            } else {
                alert('Error generating Word document');
            }
        } catch (error) {
            console.error(error);
        }
    });

    document.getElementById('generate-excel').addEventListener('click', async () => {
        // Example payload for Excel
        const payload = { rows: [['SUM(1,2)'], ['=SUM(A1:A2)']] };
        try {
            const response = await fetch('/api/mexcel/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': window.csrfToken
                },
                body: JSON.stringify(payload)
            });
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'spreadsheet.xlsx';
                document.body.appendChild(a);
                a.click();
                a.remove();
            } else {
                const err = await response.json();
                alert('Error: ' + err.error);
            }
        } catch (error) {
            console.error(error);
        }
    });
});
