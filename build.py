
from pathlib import Path

site = Path("docs")
site.mkdir(exist_ok=True)

html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WishBerry</title>
    <link rel="stylesheet" href="style.css">
</head>

<body>
    <main class="container">

        <p class="small-heading">A LITTLE WISH SENT WITH LOVE</p>

        <h1>best wishes</h1>

        <p class="subtitle">
            Send a little happiness to someone special.
        </p>

        <div class="choices">

            <a href="#flowers" class="choice">
                <span class="symbol">✿</span>
                <span>send flowers</span>
                <small>a flower and a little note</small>
            </a>

            <a href="#teddy" class="choice">
                <span class="symbol">♡</span>
                <span>send a teddy</span>
                <small>a soft little surprise</small>
            </a>

        </div>

        <footer>made to make someone's day</footer>

    </main>
</body>
</html>
"""

css = """
@import url('https://fonts.googleapis.com/css2?family=DM+Mono&family=Playfair+Display:ital,wght@1,600&display=swap');

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    min-height: 100vh;
    background: #080708;
    color: #f4e9dc;
    font-family: 'DM Mono', monospace;
}

.container {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 25px;
    animation: appear 1s ease;
}

.small-heading {
    color: #99858c;
    font-size: 9px;
    letter-spacing: 4px;
    margin-bottom: 20px;
}

h1 {
    color: #ff907d;
    font-family: 'Playfair Display', Georgia, serif;
    font-size: clamp(48px, 10vw, 75px);
    font-style: italic;
    margin: 0;
}

.subtitle {
    color: #b9a9ae;
    font-size: 11px;
    margin: 20px 0 40px;
}

.choices {
    width: 280px;
    display: flex;
    flex-direction: column;
    gap: 15px;
}

.choice {
    display: grid;
    grid-template-columns: 35px 1fr;
    text-align: left;
    align-items: center;
    padding: 15px;
    border: 1px solid #49343b;
    border-radius: 5px;
    color: #f3b9c8;
    text-decoration: none;
    transition: 0.3s;
}

.choice:hover {
    border-color: #ff907d;
    background: #ff907d12;
    transform: translateY(-3px);
}

.symbol {
    grid-row: span 2;
    color: #ff907d;
    font-size: 24px;
}

.choice span:nth-child(2) {
    font-size: 12px;
}

.choice small {
    color: #99858c;
    font-size: 9px;
    margin-top: 5px;
}

footer {
    color: #76686d;
    font-size: 9px;
    letter-spacing: 2px;
    margin-top: 55px;
}

@keyframes appear {
    from {
        opacity: 0;
        transform: translateY(15px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none;
        transition: none;
    }
}
"""

(site / "index.html").write_text(html, encoding="utf-8")
(site / "style.css").write_text(css, encoding="utf-8")

print("Petal & Post first page created!")
