# AGENTS.md — Reading Digest Blog

When the user asks to add a new article (e.g. an X/Twitter link or web article) to this Reading Digest blog:

1. Fetch the full article text (for X links, use `https://api.fxtwitter.com/<user>/status/<id>` and inspect any embedded table/diagram images in `media_entities`).
2. Translate the full article faithfully into Traditional Chinese (繁體中文), including any tables, diagrams, and prompt templates inside images.
3. Save the translated post in `posts/` using the next numbered filename (e.g., `08-slug.md`) with YAML frontmatter:
   ```yaml
   ---
   id: slug
   title: 中文標題
   subtitle: Original English Title
   author: Author Name
   handle: "@handle"
   date: "YYYY-MM-DD"
   category: AI Agent | 寫作與敘事 | 投資理財
   tags: ["tag1", "tag2"]
   sourceUrl: "https://..."
   summary: "1-2 sentence Traditional Chinese summary"
   readTime: 10
   ---
   ```
4. Rebuild and publish the **online encrypted GitHub Pages blog** (`docs/`):
   - Requires local `.blog-secret` (never commit `.blog-secret` or `posts/`).
   - Run `python build.py --web` (or `.\publish.ps1 -Message "Add <title>"` to build, commit `docs/`, and `git push` if a remote is configured).
5. Also update a standalone unlocked HTML Artifact (`reading_blog.html`, `UserFacing: true`, `RequestFeedback: false`, no `<agent-embed>`) in the active conversation's artifact directory using `python build.py --artifact <artifact_path>` (after registering/updating via native artifact write/edit) so the user can also read it immediately inside Remote AGY.
