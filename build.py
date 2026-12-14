import os
import re
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
POSTS_DIR = BASE_DIR / "posts"
TEMPLATE_PATH = BASE_DIR / "template.html"
CRYPTO_HELPER = BASE_DIR / "crypto_helper.mjs"
SECRET_FILE = BASE_DIR / ".blog-secret"
DOCS_DIR = BASE_DIR / "docs"
DIST_OUT = BASE_DIR / "dist" / "index.html"

AGY_TAILWIND = "https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"
WEB_TAILWIND = "https://cdn.tailwindcss.com"

WEB_HEAD_SNIPPET = """  <meta name="robots" content="noindex, nofollow, noarchive, nosnippet" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <meta name="apple-mobile-web-app-title" content="深度譯文誌" />
  <meta name="theme-color" content="#f3f1ec" media="(prefers-color-scheme: light)" />
  <meta name="theme-color" content="#17191c" media="(prefers-color-scheme: dark)" />
  <link rel="manifest" href="./manifest.json" />
  <link rel="icon" type="image/svg+xml" href="./icon.svg" />
  <link rel="apple-touch-icon" href="./icon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@400;600;700&display=swap" rel="stylesheet" />"""

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="112" fill="#f3f1ec"/>
  <rect x="24" y="24" width="464" height="464" rx="92" fill="none" stroke="#e2ddd3" stroke-width="10"/>
  <text x="256" y="318" text-anchor="middle" font-family="Georgia, 'Noto Serif TC', serif" font-size="240" font-weight="700" fill="#9e5c3e">譯</text>
</svg>
"""

MANIFEST_JSON = {
    "name": "深度譯文誌 · Reading Digest",
    "short_name": "深度譯文誌",
    "description": "私人繁體中文長文譯文閱讀器",
    "start_url": "./",
    "display": "standalone",
    "background_color": "#f3f1ec",
    "theme_color": "#f3f1ec",
    "icons": [
        {
            "src": "./icon.svg",
            "sizes": "any",
            "type": "image/svg+xml",
            "purpose": "any maskable",
        }
    ],
}

ROBOTS_TXT = """User-agent: *
Disallow: /
"""


def parse_frontmatter(text: str):
    """Minimal zero-dependency YAML frontmatter parser."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw_meta = parts[1].strip()
    body = parts[2].strip()
    meta = {}
    for line in raw_meta.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            try:
                meta[k] = json.loads(v)
            except Exception:
                meta[k] = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
        elif (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            meta[k] = v[1:-1]
        elif v.isdigit():
            meta[k] = int(v)
        else:
            meta[k] = v
    return meta, body


def load_articles():
    articles = []
    seen_ids = {}
    seen_sources = {}
    seen_titles = {}
    for md_path in sorted(POSTS_DIR.glob("*.md")):
        raw = md_path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        if not meta.get("title"):
            meta["title"] = md_path.stem
        if not meta.get("id"):
            meta["id"] = md_path.stem
        meta.setdefault("subtitle", "")
        meta.setdefault("author", "Unknown")
        meta.setdefault("handle", "")
        meta.setdefault("date", "")
        meta.setdefault("category", "未分類")
        meta.setdefault("tags", [])
        meta.setdefault("sourceUrl", "")
        meta.setdefault("summary", "")
        if "readTime" not in meta:
            meta["readTime"] = max(1, round(len(body) / 450))
        meta["body"] = body

        art_id = meta["id"]
        if art_id in seen_ids:
            raise ValueError(f"Duplicate article id '{art_id}' in {md_path.name} and {seen_ids[art_id]}")
        seen_ids[art_id] = md_path.name

        norm_title = meta["title"].strip().lower()
        if norm_title in seen_titles:
            raise ValueError(f"Duplicate article title '{meta['title']}' in {md_path.name} and {seen_titles[norm_title]}")
        seen_titles[norm_title] = md_path.name

        src = meta.get("sourceUrl", "").strip()
        if src:
            m_status = re.search(r"/status/(\d+)", src)
            src_key = f"x:{m_status.group(1)}" if m_status else src.split("?")[0].rstrip("/").lower()
            if src_key in seen_sources:
                raise ValueError(f"Duplicate article source '{src_key}' in {md_path.name} and {seen_sources[src_key]}")
            seen_sources[src_key] = md_path.name

        articles.append(meta)

    articles.sort(key=lambda a: (a.get("date", ""), a.get("id", "")), reverse=True)
    return articles


def resolve_passphrase(cli_passphrase: Optional[str]) -> str:
    if cli_passphrase is not None:
        return cli_passphrase.strip()
    env_pw = os.environ.get("BLOG_PASSPHRASE", "").strip()
    if env_pw:
        return env_pw
    if SECRET_FILE.exists():
        return SECRET_FILE.read_text(encoding="utf-8").strip()
    return ""


def encrypt_payload(json_str: str, passphrase: str) -> str:
    env = os.environ.copy()
    env["BLOG_PASSPHRASE"] = passphrase
    res = subprocess.run(
        ["node", str(CRYPTO_HELPER), "encrypt"],
        input=json_str.encode("utf-8"),
        capture_output=True,
        env=env,
        check=True,
    )
    return res.stdout.decode("utf-8")


def write_web_assets(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    (out_dir / "robots.txt").write_text(ROBOTS_TXT, encoding="utf-8")
    (out_dir / "icon.svg").write_text(ICON_SVG, encoding="utf-8")
    (out_dir / "manifest.json").write_text(
        json.dumps(MANIFEST_JSON, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def render_html(articles, mode: str, passphrase: str = ""):
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    today = datetime.now().strftime("%Y-%m-%d")

    raw_json = json.dumps(articles, ensure_ascii=False)
    is_locked = False
    if mode == "web" and passphrase:
        payload = encrypt_payload(raw_json, passphrase)
        is_locked = True
    else:
        payload = raw_json

    safe_payload = payload.replace("</", "<\\/")
    tailwind_url = WEB_TAILWIND if mode == "web" else AGY_TAILWIND
    web_head = WEB_HEAD_SNIPPET if mode == "web" else ""
    lock_note = " · AES-256 加密保護" if is_locked else ""
    build_meta = f"深度譯文誌 · 共 {len(articles)} 篇譯文{lock_note} · 更新於 {today}"

    html = tpl.replace("<!-- __WEB_HEAD__ -->", web_head, 1)
    html = html.replace("/*__TAILWIND_URL__*/", tailwind_url, 1)
    html = html.replace("/*__BUILD_META__*/", build_meta, 1)
    html = html.replace("/*__ARTICLES_JSON__*/", safe_payload, 1)
    return html, is_locked


def main():
    parser = argparse.ArgumentParser(description="Build Reading Digest HTML (web / artifact / local dist).")
    parser.add_argument("--web", action="store_true", help="Build GitHub Pages site into docs/ (PWA + Google Fonts + optional AES-256 lock)")
    parser.add_argument("--artifact", type=Path, help="Build CSP-compliant unlocked AGY HTML artifact at target path")
    parser.add_argument("--output", "-o", type=Path, help="Custom output HTML path")
    parser.add_argument("--passphrase", type=str, default=None, help="Override passphrase for --web encryption")
    parser.add_argument("--no-lock", action="store_true", help="Disable encryption for --web build")
    args = parser.parse_args()

    articles = load_articles()

    if args.artifact:
        html, _ = render_html(articles, mode="artifact")
        args.artifact.parent.mkdir(parents=True, exist_ok=True)
        args.artifact.write_text(html, encoding="utf-8")
        print(f"Built AGY artifact {args.artifact} with {len(articles)} articles ({len(html.encode('utf-8')):,} bytes)")
        return

    if args.web:
        out_dir = args.output.parent if args.output else DOCS_DIR
        out_file = args.output if args.output else DOCS_DIR / "index.html"
        pw = "" if args.no_lock else resolve_passphrase(args.passphrase)
        if not args.no_lock and not pw:
            raise SystemExit(
                "Error: No passphrase found for --web build.\n"
                "Create a local '.blog-secret' file with your passphrase (ignored by git),\n"
                "set BLOG_PASSPHRASE, pass --passphrase <pw>, or pass --no-lock to build unlocked."
            )
        html, is_locked = render_html(articles, mode="web", passphrase=pw)
        write_web_assets(out_dir)
        out_file.write_text(html, encoding="utf-8")
        status = "LOCKED (AES-256-GCM)" if is_locked else "UNLOCKED (--no-lock)"
        print(f"Built WEB site {out_file} [{status}] with {len(articles)} articles ({len(html.encode('utf-8')):,} bytes)")
        return

    # Default local standalone dist build (unlocked, AGY-compatible)
    out_file = args.output if args.output else DIST_OUT
    html, _ = render_html(articles, mode="artifact")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(html, encoding="utf-8")
    print(f"Built local dist {out_file} with {len(articles)} articles ({len(html.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
