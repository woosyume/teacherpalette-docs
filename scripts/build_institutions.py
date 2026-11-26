#!/usr/bin/env python3
"""Render the three crawlable institutional landing pages for the static site."""

import argparse
import json
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "institutions"
ORIGIN = "https://teacherpalette.com"
LOCALES = json.loads((SOURCE / "content.json").read_text())
TEMPLATE = Template((SOURCE / "template.html").read_text())

PRODUCT_IMAGES = (
    ("screen-annotation.webp", 1586, 992),
    ("attention-tools.webp", 1672, 941),
    ("whiteboard-pdf.webp", 1585, 992),
)
LICENSE_ICONS = (
    '<path d="M4 21h16M6 21V9l6-5 6 5v12M10 21v-5h4v5M12 10h.01"/>',
    '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18m-14 4h3"/>',
    '<rect x="4" y="6" width="16" height="15" rx="2"/><path d="M8 3v5m8-5v5M4 11h16m-11 5h6"/>',
    '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M17.5 14v7M14 17.5h7"/>',
    '<path d="M5 17l-2 4 5-2h8a4 4 0 0 0 4-4V8a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v7c0 1 .4 1.6 2 2Z"/><path d="M8 10h7m-7 4h5"/>',
)
WINDOW_CHROME = '''      <div class="hero-video-chrome" aria-hidden="true">
        <span class="hvc-dot hvc-r"></span><span class="hvc-dot hvc-y"></span><span class="hvc-dot hvc-g"></span>
      </div>'''


def path(locale):
    return f"/{locale}/institutions/"


def audience_cards(audiences):
    blocks = []
    for title, items in audiences:
        bullets = "\n".join(f"            <li>{escape(item)}</li>" for item in items)
        blocks.append(f'''        <article class="supporting-copy">
          <h3>{escape(title)}</h3>
          <ul>
{bullets}
          </ul>
        </article>''')
    return "\n".join(blocks)


def feature_chapters(chapters):
    blocks = []
    for index, ((title, copy, alt), (image, width, height)) in enumerate(zip(chapters, PRODUCT_IMAGES)):
        modifier = " reverse" if index == 1 else ""
        blocks.append(f'''        <article class="chapter{modifier}">
          <div class="chapter-copy">
            <h3>{escape(title)}</h3>
            <p>{escape(copy)}</p>
          </div>
          <figure>
            <div class="product-art institution-chapter-art {Path(image).stem}">
              <img src="/media/home/{image}" width="{width}" height="{height}" alt="{escape(alt)}" loading="lazy" decoding="async">
            </div>
          </figure>
        </article>''')
    return "\n".join(blocks)


def license_items(items):
    return "\n".join(
        f'''        <li>
          <span class="institution-license-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{icon}</svg>
          </span>
          <div><h3>{escape(title)}</h3><p>{escape(copy)}</p></div>
        </li>'''
        for (title, copy), icon in zip(items, LICENSE_ICONS)
    )


def render(locale, content):
    canonical = ORIGIN + path(locale)
    alternate_locales = {code: code for code in LOCALES} | {"x-default": "en"}
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{code}" href="{ORIGIN + path(target)}">'
        for code, target in alternate_locales.items()
    )
    og_alternates = "\n".join(
        f'  <meta property="og:locale:alternate" content="{other["og_locale"]}">'
        for code, other in LOCALES.items() if code != locale
    )
    language_links = []
    for code, other in LOCALES.items():
        current = ' aria-current="page"' if code == locale else ""
        language_links.append(
            f'          <a href="{path(code)}" lang="{code}" hreflang="{code}"{current}>{escape(other["language_name"])}</a>'
        )
    schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "url": canonical,
        "name": content["title"],
        "description": content["description"],
        "inLanguage": locale,
        "mainEntity": {
            "@type": "SoftwareApplication",
            "name": "TeacherPalette Pro",
            "url": canonical,
            "image": ORIGIN + "/img/icon-512.png",
            "applicationCategory": "ProductivityApplication",
            "operatingSystem": "macOS",
        },
    }
    steps = "\n".join(
        f'        <li><h3>{escape(title)}</h3><p>{escape(copy)}</p></li>'
        for title, copy in content["steps"]
    )
    faq = "\n".join(
        f'''      <details class="legal-disclosure">
        <summary>{escape(question)}</summary>
        <p>{escape(answer)}</p>
      </details>'''
        for question, answer in content["faq"]
    )
    inquiry_types = "\n".join(
        f'              <option value="{code}">{escape(label)}</option>'
        for code, label in zip(("pricing", "demo", "deployment", "general"), content["inquiry_types"])
    )
    video_id = content["video_id"]
    strings = {key: escape(value) for key, value in content.items() if isinstance(value, str)}
    return TEMPLATE.substitute(
        **(strings | {
            "lang": locale,
            "canonical": canonical,
            "alternates": alternates,
            "og_alternates": og_alternates,
            "language_links": "\n".join(language_links),
            "schema": json.dumps(schema, ensure_ascii=False, indent=2).replace("<", "\\u003c"),
            "window_chrome": WINDOW_CHROME,
            "audiences": audience_cards(content["audiences"]),
            "chapters": feature_chapters(content["chapters"]),
            "license_items": license_items(content["license_items"]),
            "steps": steps,
            "faq": faq,
            "inquiry_types": inquiry_types,
            "video_url": f"https://www.youtube.com/watch?v={video_id}",
            "video_embed": escape(f"https://www.youtube-nocookie.com/embed/{video_id}?autoplay=1&rel=0"),
        })
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the committed HTML without writing it")
    args = parser.parse_args()
    stale = []
    for locale, content in LOCALES.items():
        output = ROOT / path(locale).strip("/") / "index.html"
        html = render(locale, content)
        if args.check:
            if not output.is_file() or output.read_text() != html:
                stale.append(str(output.relative_to(ROOT)))
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(html)
    if stale:
        raise SystemExit("Generated pages are stale: " + ", ".join(stale))
    print(f"{'Verified' if args.check else 'Built'} {len(LOCALES)} institutional pages.")


if __name__ == "__main__":
    main()
