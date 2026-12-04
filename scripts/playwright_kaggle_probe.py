#!/usr/bin/env python3
"""
Use headless Chrome (via Playwright) in GitHub Actions to check whether
Kaggle's public competition code page renders without credentials or hits
reCAPTCHA challenge. Captures API XHR responses and rendered kernel links.
"""

import json
import pathlib
import re
from playwright.sync_api import sync_playwright

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
URL = (
    f"https://www.kaggle.com/competitions/{COMP_SLUG}/code"
    f"?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
OUT_DIR = pathlib.Path("kaggle_downloads") / "playwright"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    captured_api = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        def on_response(resp):
            u = resp.url
            if "/api/i/" in u or "/api/v1/" in u or "recaptcha" in u:
                entry = {"url": u, "status": resp.status}
                try:
                    if "/api/i/" in u or "/api/v1/" in u:
                        body = resp.text()
                        entry["len"] = len(body)
                        entry["preview"] = body[:1000]
                        slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", u.split("kaggle.com")[-1])[:80]
                        (OUT_DIR / f"api_{len(captured_api)}_{slug}.txt").write_text(body[:500000])
                except Exception as e:
                    entry["err"] = str(e)
                captured_api.append(entry)

        page.on("response", on_response)
        print(f"Navigating to {URL}")
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(8000)

        title = page.title()
        final_url = page.url
        body_text = page.inner_text("body")[:15000]
        links = page.eval_on_selector_all(
            "a[href]",
            "els => els.map(e => ({href: e.getAttribute('href'), text: (e.innerText || '').trim()})).filter(x => x.href.includes('/code/'))",
        )

        print("Title:", title)
        print("Final URL:", final_url)
        print(f"Captured API/recaptcha responses: {len(captured_api)}")
        for c in captured_api:
            print(" ", json.dumps(c)[:300])
        print(f"Found /code/ links: {len(links)}")
        for l in links[:30]:
            print(" ", l)

        (OUT_DIR / "summary.json").write_text(
            json.dumps(
                {
                    "title": title,
                    "final_url": final_url,
                    "captured_api": captured_api,
                    "code_links": links[:50],
                    "body_text_preview": body_text,
                },
                indent=2,
            )
        )
        browser.close()


if __name__ == "__main__":
    main()
