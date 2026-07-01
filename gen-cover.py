#!/usr/bin/env python3
"""Generate blog cover images that keep the SAME recurring characters on every post.

The trick is image-conditioning: you hand the model a small reference drawing of
your "cast" (a mascot, a couple of characters, whatever) and it draws a brand-new
scene using those exact characters, in that exact style. That's what makes a set of
covers read as one blog instead of thirty unrelated pictures.

Two modes:
  * whole-post (preferred) — no scene given, the model reads the entire post and
    picks the strongest visual metaphor itself. It's usually better at this than a
    one-line summary you'd write.
  * manual — pass a scene string and the model draws exactly that.

Backend: Google Gemini 3 Pro Image ("Nano Banana Pro"), the character-consistency
leader at time of writing. Model tier matters a lot here — cheaper image models
drift the characters and mangle hands. Requires a billing-enabled Google AI Studio
project (image generation is off the free tier).

Usage:
    export GEMINI_API_KEY=...
    python3 gen-cover.py <post-slug> ["<optional scene description>"]

Layout it expects (override with env vars):
    ./content/posts/<slug>/index.md   <- the post (BLOG_CONTENT_DIR)
    ./cast/reference.png              <- your cast reference image (COVER_REF)
It writes cover.jpg next to the post and, for Hugo's PaperMod theme, injects the
`cover:` frontmatter block if it's missing. Not on PaperMod? Ignore that part and
just use the emitted cover.jpg however your theme wants.

Config via environment:
    GEMINI_API_KEY     (required) Google AI Studio key
    COVER_REF          reference image path         (default: cast/reference.png)
    COVER_MODEL        model id                      (default: gemini-3-pro-image)
    BLOG_CONTENT_DIR   posts root                    (default: content/posts)
    COVER_STYLE        extra style guidance appended to every prompt (optional)
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REF = Path(os.environ.get("COVER_REF", "cast/reference.png"))
MODEL = os.environ.get("COVER_MODEL", "gemini-3-pro-image")
CONTENT_DIR = Path(os.environ.get("BLOG_CONTENT_DIR", "content/posts"))
EXTRA_STYLE = os.environ.get("COVER_STYLE", "")

# The reference image carries the characters AND the art style; this text just
# tells the model to honour both and leave room for a clean cover.
STYLE_PREAMBLE = (
    "Using the character(s) in the reference image, draw a NEW scene in the EXACT "
    "same art style as the reference — same line work, same colours (or lack of "
    "them), same character designs. Clean, uncluttered background. No text, no "
    "letters, no logos. Any screens or signs are blank. Correct anatomy."
)
POST_MODE_INSTRUCTION = (
    " Read the blog post below and depict its single core idea as ONE clear cover "
    "scene starring the reference character(s). Choose the strongest visual "
    "metaphor yourself. Each character holds at most one object.\n\nBLOG POST:\n"
)


def _strip_frontmatter(md: str) -> str:
    if md.startswith("---"):
        parts = md.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return md


def generate(scene: str | None, post_text: str | None) -> bytes:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY not set")
    if not REF.is_file():
        sys.exit(f"reference image not found: {REF} (set COVER_REF)")
    style = STYLE_PREAMBLE + (f" {EXTRA_STYLE}" if EXTRA_STYLE else "")
    if scene:
        prompt = f"{style} Scene: {scene}"
    else:
        prompt = style + POST_MODE_INSTRUCTION + _strip_frontmatter(post_text or "")
    b64 = base64.b64encode(REF.read_bytes()).decode()
    mime = "image/png" if REF.suffix.lower() == ".png" else "image/jpeg"
    body = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": mime, "data": b64}},
        ]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODEL}:generateContent?key={key}"
    )
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=200) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"gemini error {e.code}: {e.read().decode()[:300]}")
    for part in out["candidates"][0]["content"]["parts"]:
        data = part.get("inlineData") or part.get("inline_data")
        if data:
            return base64.b64decode(data["data"])
    sys.exit(f"no image in response: {json.dumps(out)[:300]}")


def inject_papermod_frontmatter(index_md: Path, alt: str) -> None:
    """Best-effort: add a PaperMod `cover:` block if the post has none. No-op otherwise."""
    text = index_md.read_text()
    if "\ncover:" in text or text.startswith("cover:"):
        return
    lines = text.splitlines()
    fences = [i for i, l in enumerate(lines) if l.strip() == "---"]
    if len(fences) < 2:
        print("! no frontmatter fence found; add the cover block manually")
        return
    block = ["cover:", '  image: "cover.jpg"', f'  alt: "{alt}"', "  relative: true"]
    lines[fences[1]:fences[1]] = block
    index_md.write_text("\n".join(lines) + "\n")


def _title_of(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("title:"):
            return line.split(":", 1)[1].strip().strip('"').strip()
    return "blog cover"


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    scene = sys.argv[2] if len(sys.argv) >= 3 else None
    post_dir = CONTENT_DIR / slug
    if not post_dir.is_dir():
        sys.exit(f"no such post dir: {post_dir} (set BLOG_CONTENT_DIR)")
    index_md = post_dir / "index.md"
    md = index_md.read_text() if index_md.is_file() else ""
    img = generate(scene=scene, post_text=md)
    out = post_dir / "cover.jpg"
    out.write_bytes(img)
    print(f"wrote {out} ({len(img)} bytes)")
    if index_md.is_file():
        alt = scene or f"cover for: {_title_of(md)}"
        inject_papermod_frontmatter(index_md, alt)


if __name__ == "__main__":
    main()
