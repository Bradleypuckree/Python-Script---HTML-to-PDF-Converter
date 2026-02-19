import sys
import os
import re
from playwright.sync_api import sync_playwright

FRAME_INTERVAL_MS = 3000
TOTAL_FRAMES = 6  # Keep 6 frames

# Add your frame descriptions here (one per frame)
FRAME_DESCRIPTIONS = [
    "Frame 1: Displays blue people, and statistics related to how many adults where healed and length of healing time",
    "Frame 2: Displays Disappearing people and some text",
    "Frame 3: Displays green people and statistics related to the Maintenance Treatment",
    "Frame 4: Displays some text",
    "Frame 5: Displays some text and call to action button",
    "Frame 6: Displays some text and call to action button"
]


def convert_to_pdf(input_html, output_pdf):
    input_html = os.path.abspath(input_html)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(device_scale_factor=2)
        page = context.new_page()

        page.goto(f"file:///{input_html}", wait_until="networkidle")
        page.wait_for_timeout(3000)

        # Detect banner (300x600)
        banner = page.evaluate_handle("""
        () => {
            return Array.from(document.querySelectorAll("*")).find(el => {
                const r = el.getBoundingClientRect();
                return Math.round(r.width) === 300 && Math.round(r.height) === 600;
            });
        }
        """)

        if not banner:
            print("Banner not found.")
            browser.close()
            return

        # Extract FULL HTML
        full_html = page.content()

        # Detect ALL https URLs
        urls = set(re.findall(r'https?://[^"\'<> ]+', full_html))

        # Filter out unwanted links
        filtered_urls = [
            u for u in urls
            if "fonts.googleapis.com" not in u
            and "fonts.gstatic.com" not in u
            and "Enabler.js" not in u
        ]

        frames = []

        for i in range(TOTAL_FRAMES):
            page.wait_for_timeout(FRAME_INTERVAL_MS)
            screenshot = banner.screenshot()
            frames.append((i + 1, (i + 1) * 3, screenshot))

        # Build PDF layout
        page.set_content("""
        <html>
        <head>
        <style>
            @page {
                margin-top: 60px;
                margin-bottom: 60px;
            }

            body {
                font-family: Arial;
                padding: 60px 40px;
            }

            .frame {
                display: flex;
                gap: 60px;
                margin-bottom: 100px;
                page-break-inside: avoid;
            }

            .banner-img {
                width: 300px;
                height: 600px;
                border: 2px solid black;
            }

            .info {
                font-size: 16px;
                line-height: 1.8;
                word-break: break-word;
                max-width: 450px;
            }

            .links {
                margin-top: 15px;
                font-size: 14px;
            }

            .description {
                margin-top: 15px;
                font-size: 15px;
                font-style: italic;
            }

        </style>
        </head>
        <body>

        <h1 style="text-align:center; margin-bottom:60px;">
        VOQUEZNA Tablets Animated Banner
        </h1>

        </body>
        </html>
        """)

        # Prepare filtered URL list
        link_html = ""
        if filtered_urls:
            for url in sorted(filtered_urls):
                link_html += f'<div><a href="{url}" target="_blank">{url}</a></div>'
        else:
            link_html = "<div>No URLs detected</div>"

        for idx, (frame_num, cumulative_seconds, image_bytes) in enumerate(frames):
            img_path = f"frame_{frame_num}.png"
            with open(img_path, "wb") as f:
                f.write(image_bytes)

            # Get the description for this frame
            description = FRAME_DESCRIPTIONS[idx] if idx < len(FRAME_DESCRIPTIONS) else "No description available."

            page.evaluate(f"""
            () => {{
                const block = document.createElement("div");
                block.className = "frame";

                const img = document.createElement("img");
                img.src = "{img_path}";
                img.className = "banner-img";

                const info = document.createElement("div");
                info.className = "info";
                info.innerHTML = `
                    <div><strong>300x600</strong></div>
                    <div><strong>Frame:</strong> {frame_num}</div>
                    <div><strong>Time:</strong> 3.0s</div>
                    <div><strong>Cumulative:</strong> {cumulative_seconds:.1f}s</div>
                    <div><strong>Animation Details:</strong> 3s animated state capture</div>

                    <div class="description"><strong>Frame Description:</strong> {description}</div>

                    <div class="links">
                        <strong>Detected URLs:</strong>
                        {link_html}
                    </div>
                `;

                block.appendChild(img);
                block.appendChild(info);
                document.body.appendChild(block);
            }}
            """)

        page.pdf(
            path=output_pdf,
            format="A4",
            print_background=True,
            prefer_css_page_size=True
        )

        browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python convert_banner_to_pdf.py yourfile.html")
        sys.exit(1)

    input_html = sys.argv[1]
    output_pdf = os.path.splitext(input_html)[0] + "_FINAL_6FRAMES_DESCRIPTIONS.pdf"

    convert_to_pdf(input_html, output_pdf)
    print(f"PDF created successfully: {output_pdf}")