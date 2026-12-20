"""Local page: paste Cantonese, choose what to convert, see the result."""

from __future__ import annotations

import json
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

from .convert import MODES, convert
from .lexicon import load_lexicon
from .policy import POLICY_PATH, policy_from_names

SAMPLE_PATH = Path(__file__).resolve().parent / "data" / "sample.txt"
DEFAULT_PORT = 8777

LABELS = {
    "sfp": "sentence particles",
    "aspect": "aspect",
    "structural": "structural particles",
    "topic": "topic marker",
    "complementizer": "complementizer",
    "negator": "negators",
    "copula": "copula",
    "comparative": "comparative",
    "directional": "directionals",
    "adverbial": "viewpoint ending",
    "pronoun": "pronouns",
    "demonstrative": "demonstratives",
    "classifier": "classifiers",
    "question": "question words",
    "coverb": "coverbs",
    "localizer": "localizers",
}


def sample_text() -> str:
    return SAMPLE_PATH.read_text(encoding="utf-8")


def category_options() -> list[tuple[str, str]]:
    """Every lexicon category. The page defaults to all of them."""
    data = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
    known = set(load_lexicon().categories())
    ordered = [name for name in data["convert"] if name in known]
    ordered.extend(sorted(known - set(ordered)))
    return [(name, LABELS.get(name, name)) for name in ordered]


def convert_payload(payload: dict) -> str:
    """The body the page posts. A missing category list uses the default policy."""
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    text = payload.get("text")
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    mode = payload.get("mode") or "johab"
    if mode not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}")
    names = payload.get("categories", None)
    policy = None
    if names is not None:
        if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
            raise ValueError("categories must be a list of strings")
        policy = policy_from_names(names)
    ruleset = payload.get("ruleset", True)
    if not isinstance(ruleset, bool):
        raise ValueError("ruleset must be a boolean")
    return convert(
        text,
        mode=mode,
        segment_only=bool(payload.get("segment_only")),
        policy=policy,
        latex_wrap=bool(payload.get("latex")),
        ruleset=ruleset,
    )


def localhost(host_header: str) -> bool:
    name = host_header.split(":")[0].strip().lower()
    return name in {"127.0.0.1", "localhost", "[::1]"}


def page_html() -> str:
    boxes = []
    for name, label in category_options():
        boxes.append(
            f'<label><input type="checkbox" name="cat" value="{escape(name)}" checked>'
            f"{escape(label)}</label>"
        )
    source = escape(sample_text())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Jyutcitzi convert</title>
<style>
  :root {{
    color-scheme: light;
    --line: #dadce0;
    --ink: #202124;
    --muted: #5f6368;
    --bar: #f8f9fa;
    --blue: #1a73e8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    min-height: 100vh;
    background: #fff;
    color: var(--ink);
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  }}
  .bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem 1.25rem;
    padding: 0.85rem 1.25rem;
    border-bottom: 1px solid var(--line);
    background: var(--bar);
  }}
  .bar label {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.92rem;
    color: var(--ink);
  }}
  select {{
    font: inherit;
    font-size: 0.92rem;
    color: var(--ink);
    background: #fff;
    border: 1px solid var(--line);
    border-radius: 4px;
    padding: 0.35rem 0.5rem;
  }}
  select:disabled, .cats label:has(input:disabled) {{ opacity: 0.45; }}
  .cats {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem 0.9rem;
    width: 100%;
    padding-top: 0.15rem;
  }}
  #status {{ color: var(--muted); font-size: 0.85rem; margin-left: auto; }}
  .panels {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    min-height: calc(100vh - 4.2rem);
  }}
  .panel {{
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 24rem;
  }}
  .panel + .panel {{ border-left: 1px solid var(--line); }}
  .panel header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.85rem 1.25rem 0;
    color: var(--muted);
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }}
  #copy {{
    border: 0;
    background: transparent;
    color: var(--blue);
    font: inherit;
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0;
    text-transform: none;
    cursor: pointer;
    padding: 0.2rem 0.4rem;
  }}
  textarea, #out {{
    flex: 1;
    margin: 0;
    border: 0;
    resize: none;
    padding: 0.6rem 1.25rem 1.5rem;
    font-family: "Jyutcitzi Johab Serif", "BabelStone Han", "Source Han Serif TC", serif;
    font-size: 1.35rem;
    line-height: 1.65;
    color: var(--ink);
    background: transparent;
  }}
  textarea:focus {{ outline: none; }}
  #out {{ white-space: pre-wrap; overflow: auto; }}
  @media (max-width: 800px) {{
    .panels {{ grid-template-columns: 1fr; }}
    .panel + .panel {{ border-left: 0; border-top: 1px solid var(--line); }}
  }}
</style>
</head>
<body>
<div class="bar">
  <label><input type="checkbox" id="grammatical" checked>Grammatical components in Jyutcitzi</label>
  <label><input type="checkbox" id="ruleset" checked>Canonical ruleset</label>
  <label>Jyutcitzi mode
    <select id="mode">
      <option value="johab" selected>composed</option>
      <option value="johab_linear">linear</option>
    </select>
  </label>
  <span id="status"></span>
  <div class="cats">
    {"".join(boxes)}
  </div>
</div>
<div class="panels">
  <section class="panel">
    <header>Cantonese</header>
    <textarea id="src" aria-label="Cantonese">{source}</textarea>
  </section>
  <section class="panel">
    <header>Jyutcitzi <button type="button" id="copy">Copy</button></header>
    <div id="out" aria-label="Jyutcitzi"></div>
  </section>
</div>
<script>
const src = document.querySelector("#src");
const out = document.querySelector("#out");
const status = document.querySelector("#status");
const grammatical = document.querySelector("#grammatical");
const ruleset = document.querySelector("#ruleset");
const mode = document.querySelector("#mode");
const categoryBoxes = () => document.querySelectorAll('input[name="cat"]');
let ticket = 0;
let timer = 0;

function chosenCategories() {{
  return [...categoryBoxes()].filter((box) => box.checked).map((box) => box.value);
}}

function syncMode() {{
  const on = grammatical.checked;
  mode.disabled = !on && !ruleset.checked;
  categoryBoxes().forEach((box) => {{ box.disabled = !on; }});
}}

async function run() {{
  const mine = ++ticket;
  status.textContent = "";
  const body = {{
    text: src.value,
    mode: mode.value,
    segment_only: !grammatical.checked,
    latex: false,
    ruleset: ruleset.checked,
    categories: grammatical.checked ? chosenCategories() : [],
  }};
  try {{
    const response = await fetch("/convert", {{
      method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify(body),
    }});
    const data = await response.json();
    if (mine !== ticket) return;
    if (!response.ok) throw new Error(data.error || response.statusText);
    out.textContent = data.text;
  }} catch (error) {{
    if (mine !== ticket) return;
    status.textContent = error.message;
  }}
}}

function schedule() {{
  clearTimeout(timer);
  timer = setTimeout(run, 300);
}}

grammatical.addEventListener("change", () => {{ syncMode(); run(); }});
ruleset.addEventListener("change", () => {{ syncMode(); run(); }});
mode.addEventListener("change", run);
categoryBoxes().forEach((box) => box.addEventListener("change", run));
src.addEventListener("input", schedule);
document.querySelector("#copy").addEventListener("click", async () => {{
  const text = out.textContent;
  if (!text) return;
  await navigator.clipboard.writeText(text);
  status.textContent = "Copied";
}});
syncMode();
run();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _refuse_remote(self) -> bool:
        if localhost(self.headers.get("Host", "")):
            return False
        self.send_error(403, "localhost only")
        return True

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self._refuse_remote():
            return
        if self.path.split("?", 1)[0] not in {"/", "/index.html"}:
            self.send_error(404)
            return
        body = page_html().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self._refuse_remote():
            return
        if self.path.split("?", 1)[0] != "/convert":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
            text = convert_payload(payload)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            self._json(400, {"error": str(exc)})
            return
        self._json(200, {"text": text})

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}", file=sys.stderr)


def serve(port: int = DEFAULT_PORT, host: str = "127.0.0.1") -> None:
    if host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("serve binds to localhost only")
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"http://{host}:{port}/", file=sys.stderr)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print(file=sys.stderr)
    finally:
        httpd.server_close()
