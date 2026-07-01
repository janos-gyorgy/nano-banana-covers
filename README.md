# nano-banana-covers

Generate blog cover images that keep the **same recurring characters** on every
post — so a set of covers reads as *one blog*, not thirty unrelated pictures.

![sample cover](examples/sample-cover.png)

It's ~200 lines of Python, standard library only. No SDK, no dependencies.

## The idea

Plain text-to-image gives you a different character every time. The fix is
**image-conditioning**: you hand the model a small reference drawing of your cast
(a mascot, a couple of characters, whatever) and it draws a new scene using *those
exact characters, in that exact style*.

Two things I learned paying for them:

- **Model tier is the whole game.** Cheaper image models drift the characters and
  mangle hands (six fingers, extra arms). The top tier stays clean. This is not a
  place to save money.
- **Let the model read the whole post.** My first instinct was to summarise each
  post into a one-line prompt. The covers were then only as good as my summary. So
  I stopped summarising — the script sends the model the *entire post* and lets it
  pick the metaphor. It's better at it than I am.

Backend is **Google Gemini 3 Pro Image ("Nano Banana Pro")** — the
character-consistency leader at the time of writing. Roughly **$0.12–0.13 per
image**; budget for the odd retry.

## Usage

```bash
export GEMINI_API_KEY=...            # billing-enabled Google AI Studio key
python3 gen-cover.py my-post-slug     # whole-post mode (preferred)
python3 gen-cover.py my-post-slug "two robots argue over a webpage on an easel"
```

- **Whole-post mode** (no scene arg): reads `content/posts/<slug>/index.md` and
  picks the strongest visual metaphor itself.
- **Manual mode** (scene arg): draws exactly the scene you describe. Handy when the
  auto-pick misses, or when you want to break the default cast ("two robots, no
  human") — see the gotcha below.

It writes `cover.jpg` next to the post. On Hugo's **PaperMod** theme it also injects
the `cover:` frontmatter block if it's missing. Other themes: ignore that and wire
`cover.jpg` in however you like.

## Bring your own cast

The `cast/reference.png` in this repo is my blog's mascots (a little robot and a kid
in a cap). **Swap it for your own** reference drawing to get your own characters —
that's the whole point. A few notes from experience:

- The reference carries the characters' **mood**, not just their shape. A gloomy
  reference makes every cover faintly gloomy even when you ask for "happy". Use a
  clean, neutral-to-happy reference.
- Keep it simple and high-contrast. Busy references confuse the model.

## Config (environment variables)

| Var | Default | Purpose |
|-----|---------|---------|
| `GEMINI_API_KEY` | — | **required**, Google AI Studio key |
| `COVER_REF` | `cast/reference.png` | your cast reference image |
| `COVER_MODEL` | `gemini-3-pro-image` | model id |
| `BLOG_CONTENT_DIR` | `content/posts` | posts root |
| `COVER_STYLE` | — | extra style guidance appended to every prompt |

## Gotcha: the reference "sticks"

Because the reference locks your cast, prompts that *drop* a character (e.g. "two
robots, no human" or "add a bird, no robot") often get ignored on the first try —
the model re-inserts whoever's in the reference. Fix: say it loudly in the scene
arg (`"there is NO robot anywhere in this image, only ..."`) and budget for one
retry.

## License

MIT — see [LICENSE](LICENSE).
