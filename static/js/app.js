document.addEventListener('DOMContentLoaded', () => {
    const urlBar = document.getElementById('url-bar');
    const goBtn = document.getElementById('go-btn');
    const webFrame = document.getElementById('web-frame');

    const navigateTo = (url) => {
        if (!url.startsWith('http')) {
            if (url.includes('.') && !url.includes(' ')) {
                url = 'https://' + url;
            } else {
                url = 'https://www.google.com/search?q=' + encodeURIComponent(url);
            }
        }
        webFrame.src = url;
        
        // Add to history
        fetch('/api/history', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: url })
        });
    };

    goBtn.addEventListener('click', () => {
        navigateTo(urlBar.value);
    });

    urlBar.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            navigateTo(urlBar.value);
        }
    });
});
