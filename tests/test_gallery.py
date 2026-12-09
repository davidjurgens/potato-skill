"""The starter stylesheet and the gallery in visual-design.md must work, not just read well.

`visual-design.md` ships a stylesheet-only starter and a gallery of blocks that
stack on it. The claims worth guarding are that the starter changes how the page
looks and nothing about what it saves, that every hook the CSS names still
exists in Potato, and that each gallery block does what its paragraph says in a
real browser.

Two layers, as in `test_custom_layout.py`:

* Static, fast: every class and id a block names appears in Potato's templates,
  static files or server code; every custom property it reads is defined; the
  event the footer script listens for is dispatched.
* Rendered, `slow`: a stock page and a page carrying every CSS block run on the
  same config and receive the same input. The saved entries must be equal,
  required questions must still block Next, the panel must stick, the whole row
  must be a target. A second server with a dialogue, a metadata strip, a span
  scheme and an image checks the blocks that need those fields.

The blocks are pulled out of the markdown by the first line of their comment, so
the file and the test cannot disagree.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from skillpack import has_potato_repo, potato_repo_path, reference_path
from test_custom_layout import (_browser_available, _free_port, _kill,
                                _potato_text, needs_potato)

DOC = Path(reference_path("visual-design.md"))

CSS_MARKERS = {
    "starter": "/* Starter:",
    "required": "/* Required questions:",
    "banner": "/* Instructions banner:",
    "meta": "/* Metadata strip:",
    "span": "/* Span highlights:",
    "dialogue": "/* Dialogue as chat turns:",
    "reader": "/* Long document:",
    "image": "/* Image items:",
    "saved": "/* Saved:",
}


def _blocks(language: str):
    return re.findall(r"```" + language + r"\n(.*?)```",
                      DOC.read_text(encoding="utf-8"), re.S)


def _css(name: str) -> str:
    hits = [b for b in _blocks("css") if b.lstrip().startswith(CSS_MARKERS[name])]
    assert len(hits) == 1, (
        f"expected exactly one css block starting {CSS_MARKERS[name]!r} in "
        f"visual-design.md, found {len(hits)}")
    return hits[0]


def _yaml(marker: str):
    hits = [b for b in _blocks("yaml") if marker in b]
    assert len(hits) == 1, f"expected one yaml block containing {marker!r}"
    return yaml.safe_load(hits[0])


ALL_CSS = "\n".join(_css(n) for n in CSS_MARKERS)
# What the review config can use: the blocks that need no dialogue, span, image
# or metadata fields. The metadata strip would turn `source` into a tag.
STARTER_CSS = "\n".join(_css(n) for n in ("starter", "banner", "required", "reader", "saved"))


# ---- static -----------------------------------------------------------------

@needs_potato
class TestTheHooksTheBlocksTargetExist:
    def test_every_class_and_id_is_a_potato_hook_or_ours(self):
        ours = re.compile(r"^ux-")
        names = set(re.findall(r"[.#]([A-Za-z][\w-]*)", ALL_CSS))
        names = {n for n in names if not re.fullmatch(r"[0-9a-fA-F]{3,8}", n)}
        theirs = sorted(n for n in names if not ours.match(n))
        corpus = _potato_text("templates", "static", "server_utils", "schemas")
        missing = [n for n in theirs if n not in corpus]
        assert not missing, (
            "the starter or a gallery block targets classes or ids that no "
            f"longer appear in Potato's templates, static or server code: {missing}")

    def test_every_attribute_selector_names_a_real_attribute(self):
        corpus = _potato_text("templates", "static", "server_utils", "schemas")
        attrs = set(re.findall(r"\[([a-z][a-z-]*)(?:[~|^$*]?=|\])", ALL_CSS))
        missing = sorted(a for a in attrs if a not in corpus)
        assert not missing, f"attribute selectors Potato never writes: {missing}"

    def test_every_token_is_defined(self):
        defined = set(re.findall(
            r"(--[a-z0-9-]+)\s*:", Path(potato_repo_path(
                "potato", "static", "styles.css")).read_text(encoding="utf-8")))
        used = set(re.findall(r"var\((--[a-z0-9-]+)", ALL_CSS))
        # --span-colour is set per label chip by span-core.js, not in styles.css
        used -= {"--span-colour"}
        missing = sorted(used - defined)
        assert not missing, f"custom properties read but never defined: {missing}"

    def test_span_colour_is_set_by_potato(self):
        js = _potato_text("static", suffixes=(".js",))
        assert "--span-colour" in js

    def test_the_save_event_the_footer_script_waits_for_is_dispatched(self):
        footer = _yaml("custom_footer_html")["custom_footer_html"]
        event = re.search(r"addEventListener\('([^']+)'", footer).group(1)
        js = _potato_text("static", suffixes=(".js",))
        assert f"new CustomEvent('{event}'" in js

    def test_potato_adds_required_unfilled_and_reads_validation(self):
        js = _potato_text("static", suffixes=(".js",))
        assert "required-unfilled" in js
        assert "validation" in js

    def test_the_card_overflow_the_starter_undoes_is_still_there(self):
        """If Potato stops setting these, the sticky paragraph is moot."""
        css = Path(potato_repo_path(
            "potato", "static", "styles.css")).read_text(encoding="utf-8")
        card = re.search(r"\n\.shadcn-card\s*\{(.*?)\}", css, re.S).group(1)
        content = re.search(r"\n\.shadcn-card-content\s*\{(.*?)\}", css, re.S).group(1)
        assert "overflow: hidden" in card
        assert "overflow-y: auto" in content

    def test_the_navbar_is_sticky_and_56px(self):
        css = Path(potato_repo_path(
            "potato", "static", "styles.css")).read_text(encoding="utf-8")
        nav = re.search(r"\n\.potato-navbar\s*\{(.*?)\}", css, re.S).group(1)
        assert "position: sticky" in nav and "height: 56px" in nav

    def test_the_metadata_yaml_names_fields_the_css_styles(self):
        fields = _yaml("key: id, type: text")
        keys = [f["key"] for f in fields["instance_display"]["fields"]]
        meta = _css("meta")
        for key in keys:
            if key != "text":
                assert f'data-field-key="{key}"' in meta, key


# ---- rendered ---------------------------------------------------------------

LONG = " ".join(
    "The committee reviewed the evidence submitted by the applicants and "
    "asked staff to reconcile the figures before the next session."
    for _ in range(60))

REVIEW_DATA = [
    {"id": "r1", "title": "Review of the Aurora phone", "source": "Product review",
     "text": LONG},
    {"id": "r2", "title": "Review of the Aurora phone", "source": "Product review",
     "text": "Shipping took three weeks. The product itself is fine."},
]

REVIEW_CONFIG = {
    "annotation_instructions": "Label how the **writer** feels about the product.",
    "instance_display": {"fields": [{"key": "title", "type": "text"},
                                     {"key": "source", "type": "text"},
                                     {"key": "text", "type": "text"}]},
    "annotation_schemes": [
        {"annotation_type": "radio", "name": "sentiment",
         "description": "Overall sentiment of the review", "required": True,
         "labels": [{"name": "positive", "key_value": "1"},
                    {"name": "mixed", "key_value": "2"},
                    {"name": "negative", "key_value": "3"}]},
        {"annotation_type": "multiselect", "name": "aspects",
         "description": "Which aspects does it mention?",
         "labels": ["battery", "screen", "shipping"],
         "sequential_key_binding": True},
        {"annotation_type": "likert", "name": "confidence",
         "description": "How confident are you?", "size": 5,
         "min_label": "Guessing", "max_label": "Certain"},
        {"annotation_type": "text", "name": "notes",
         "description": "Notes (optional)",
         "textarea": {"on": True, "rows": 3}, "required": False},
    ],
}

# 1x1 PNG, enlarged by the browser: enough for the framing block to act on.
PIXEL = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUl"
         "EQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")

RICH_DATA = [{
    "id": "x1", "source": "Reuters", "date": "2026-03-03", "text": "x1",
    "conversation": [
        {"speaker": "Agent", "text": "Hello, how can I help?"},
        {"speaker": "Customer", "text": "My order has not arrived."},
        {"speaker": "Agent", "text": "Let me look."},
    ],
    "story": "Maria Okafor told reporters in Rotterdam that the depot will open.",
    "image_url": PIXEL,
}]

RICH_CONFIG = {
    "instance_display": {
        "layout": {"direction": "vertical", "gap": "8px"},
        "fields": [
            {"key": "id", "type": "text", "label": "ID"},
            {"key": "source", "type": "text", "label": "Category"},
            {"key": "date", "type": "text", "label": "Posted"},
            {"key": "conversation", "type": "dialogue"},
            {"key": "story", "type": "text", "span_target": True},
            {"key": "image_url", "type": "image",
             "display_options": {"max_width": 900, "zoomable": True}},
        ]},
    "annotation_schemes": [
        {"annotation_type": "span", "name": "entities",
         "description": "Highlight the entities",
         "labels": ["person", "place"], "sequential_key_binding": True},
        {"annotation_type": "radio", "name": "usable",
         "description": "Is it usable?", "required": True,
         "labels": [{"name": "yes", "key_value": "y"},
                    {"name": "no", "key_value": "n"}]},
    ],
}


def _write_site(work: Path, name: str, config: dict, data: list, css):
    (work / "data").mkdir(parents=True)
    (work / "static").mkdir()
    (work / "data" / "items.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    config = dict(config)
    config.update({
        "annotation_task_name": name, "task_dir": ".", "site_dir": "default",
        "output_annotation_dir": "output/", "export_annotation_format": "jsonl",
        "data_files": ["data/items.jsonl"],
        "item_properties": {"id_key": "id", "text_key": "text"},
        "login": {"type": "url_direct", "url_argument": "user"},
    })
    if css is not None:
        (work / "static" / "custom.css").write_text(css, encoding="utf-8")
        config["base_css"] = "static/custom.css"
    (work / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")


def _start(work: Path, port: int):
    log = work / "server.log"
    with open(log, "w", encoding="utf-8") as fh:
        proc = subprocess.Popen(
            [sys.executable, "-m", "potato.flask_server", "start",
             "config.yaml", "-p", str(port)],
            cwd=str(work), stdout=fh, stderr=subprocess.STDOUT,
            start_new_session=True)
    return proc, log


@pytest.fixture(scope="module")
def sites(tmp_path_factory):
    if not has_potato_repo():
        pytest.skip("no Potato checkout; set POTATO_REPO")
    if not _browser_available():
        pytest.skip("no headless Chromium; run `playwright install chromium`")

    root = Path(tmp_path_factory.mktemp("gallery"))
    footer = _yaml("custom_footer_html")["custom_footer_html"]
    with_footer = dict(REVIEW_CONFIG, custom_footer_html=footer)
    rich = dict(RICH_CONFIG, custom_footer_html=footer)

    specs = {
        "stock": (REVIEW_CONFIG, REVIEW_DATA, None),
        "starter": (with_footer, REVIEW_DATA, STARTER_CSS),
        "rich": (rich, RICH_DATA, ALL_CSS),
    }
    started = {}
    for key, (config, data, css) in specs.items():
        work = root / key
        work.mkdir()
        # A distinct task name per server: two on one install overwrite each
        # other's generated page.
        _write_site(work, f"gallery {key}", config, data, css)
        port = _free_port()
        proc, log = _start(work, port)
        started[key] = {"dir": work, "port": port, "proc": proc, "log": log}

    deadline = time.time() + 240
    pending = set(started)
    while pending and time.time() < deadline:
        for key in list(pending):
            info = started[key]
            text = info["log"].read_text(encoding="utf-8", errors="replace")
            if "Running on" in text or "Serving Flask" in text:
                pending.discard(key)
            elif info["proc"].poll() is not None:
                for other in started.values():
                    _kill(other["proc"])
                pytest.fail(f"{key} exited before it was ready:\n"
                            + "\n".join(text.splitlines()[-30:]))
        time.sleep(1)
    if pending:
        tails = {k: started[k]["log"].read_text(
            encoding="utf-8", errors="replace")[-1500:] for k in pending}
        for info in started.values():
            _kill(info["proc"])
        pytest.fail(f"never ready: {tails}")
    time.sleep(2)
    try:
        yield started
    finally:
        for info in started.values():
            _kill(info["proc"])


def _open(play, sites, key, user, width=1280, height=900, theme=None):
    browser = play.chromium.launch()
    page = browser.new_page(viewport={"width": width, "height": height})
    page.goto(f"http://127.0.0.1:{sites[key]['port']}/?user={user}",
              wait_until="load", timeout=90000)
    page.wait_for_selector("#annotation-forms", timeout=60000)
    page.wait_for_timeout(800)
    if theme == "dark":
        page.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
    return browser, page


def _stored(work: Path, user: str) -> dict:
    path = work / "output" / user / "user_state.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item: sorted((e[0]["schema"], e[0]["name"], e[1]) for e in entries)
            for item, entries in data["instance_id_to_label_to_value"].items()}


CONTRAST_JS = """
(spec) => {
  // color-mix() computes to color(srgb 0.9 0.9 1), channels 0 to 1
  const parse = c => { const m = c.match(/[\\d.]+/g).map(Number);
    const k = c.startsWith('color(') ? 255 : 1;
    return {r: m[0] * k, g: m[1] * k, b: m[2] * k, a: m.length > 3 ? m[3] : 1}; };
  const lum = ({r, g, b}) => { const f = v => { v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const over = (t, b) => ({r: t.r*t.a + b.r*(1-t.a), g: t.g*t.a + b.g*(1-t.a),
                           b: t.b*t.a + b.b*(1-t.a), a: 1});
  const bgOf = el => { const stack = [];
    for (let e = el; e; e = e.parentElement) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c.a > 0) stack.push(c); if (c.a === 1) break; }
    let base = {r: 255, g: 255, b: 255, a: 1};
    for (const c of stack.reverse()) base = over(c, base); return base; };
  const out = {};
  for (const [name, sel, mode, pseudo] of spec) {
    const el = document.querySelector(sel);
    if (!el) { out[name] = null; continue; }
    const cs = getComputedStyle(el, pseudo || null);
    const bg = bgOf(el);
    const col = mode === 'border' ? cs.borderTopColor : cs.color;
    const fg = over(parse(col), bg);
    const [hi, lo] = [lum(fg), lum(bg)].sort((x, y) => y - x);
    out[name] = +(((hi + 0.05) / (lo + 0.05)).toFixed(2));
  }
  return out;
}
"""


@pytest.mark.slow
class TestTheStarterChangesTheLookAndNothingElse:
    def _drive(self, play, sites, key, user):
        browser, page = _open(play, sites, key, user)
        try:
            page.mouse.click(5, 300)
            page.keyboard.press("2")      # sentiment: mixed
            page.keyboard.press("4")      # aspects: battery
            # Playwright refuses to click Potato's own zero-size likert input, so
            # both pages are driven the same way here; the row-target test clicks
            # the starter's circle with the mouse.
            page.evaluate("document.getElementById('confidence_4_radio').click()")
            page.fill("#notes_text_box_text", "fine battery")
            page.wait_for_timeout(1500)
            page.click("#next-btn")
            page.wait_for_timeout(1500)
        finally:
            browser.close()

    def test_saved_answers_equal_the_stock_pages(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            self._drive(play, sites, "stock", "same_stock")
            self._drive(play, sites, "starter", "same_starter")
        stock = _stored(sites["stock"]["dir"], "same_stock")
        starter = _stored(sites["starter"]["dir"], "same_starter")
        assert stock == starter
        assert stock["r1"] == [
            ("aspects", "battery", "battery"),
            ("confidence", "4", "4"),
            ("notes", "text_box", "fine battery"),
            ("sentiment", "mixed", "mixed"),
        ]

    def test_a_required_question_still_blocks_next_and_says_so(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "req_user")
            try:
                before = page.evaluate(
                    "getComputedStyle(document.querySelector('#sentiment legend'),"
                    "'::after').content")
                page.click("#next-btn")
                page.wait_for_timeout(800)
                where = page.inner_text("#instance-number")
                banner = page.inner_text("#required-fields-error")
                outlined = page.evaluate(
                    "document.querySelector('#sentiment')"
                    ".classList.contains('required-unfilled')")
                after = page.evaluate(
                    "getComputedStyle(document.querySelector('#sentiment legend'),"
                    "'::after').content")
                shown = page.evaluate(
                    "getComputedStyle(document.querySelector("
                    "'#required-fields-error')).display")
            finally:
                browser.close()
        assert where == "#1"
        assert "Overall sentiment of the review" in banner
        assert outlined and shown == "flex"
        assert before == '"required"'
        assert after == '"Answer required"'

    def test_the_whole_option_row_is_a_target(self, sites):
        """A click on the far end of the row, away from the label text."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "row_user")
            try:
                row = page.locator("#sentiment .shadcn-radio-option").nth(1)
                box = row.bounding_box()
                page.mouse.click(box["x"] + box["width"] - 6,
                                 box["y"] + box["height"] / 2)
                page.wait_for_timeout(300)
                checked = page.is_checked("#sentiment_mixed_radio")
                height = box["height"]
                likert = page.locator("#confidence .shadcn-likert-option").nth(2)
                lbox = likert.bounding_box()
                page.mouse.click(lbox["x"] + lbox["width"] / 2,
                                 lbox["y"] + lbox["height"] - 3)
                page.wait_for_timeout(300)
                likert_checked = page.is_checked("#confidence_3_radio")
            finally:
                browser.close()
        assert checked, "a click on the end of the row did not select the radio"
        assert likert_checked, "a click on the number under a circle did not select it"
        assert height >= 44

    def test_the_panel_sticks_below_the_navbar_on_a_long_item(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "stick_user")
            try:
                page.mouse.wheel(0, 900)
                page.wait_for_timeout(400)
                top = page.evaluate("document.querySelector("
                                    "'#annotation-forms').getBoundingClientRect().top")
                scrolled = page.evaluate("scrollY")
            finally:
                browser.close()
        assert scrolled >= 800, "the item was not long enough to scroll"
        assert top == pytest.approx(72, abs=1), (
            f"the panel sat at y={top} after scrolling; sticky is not working")

    def test_the_document_title_sticks_under_the_navbar(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "title_user")
            try:
                page.mouse.wheel(0, 900)
                page.wait_for_timeout(400)
                box = page.evaluate("""() => { const r = document.querySelector(
                  '.display-field-resizable:has([data-field-key=title])').getBoundingClientRect();
                  return [r.top, r.bottom]; }""")
            finally:
                browser.close()
        assert box[0] == pytest.approx(56, abs=1)
        assert box[1] > 56

    def test_focus_shows_a_ring_on_the_row_and_space_toggles_a_checkbox(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "focus_user")
            try:
                page.focus("#aspects_battery_checkbox")
                page.keyboard.press("Tab")
                page.keyboard.press("Shift+Tab")
                ring = page.evaluate(
                    "(() => { const cs = getComputedStyle(document.querySelector("
                    "'#aspects .shadcn-multiselect-item')); return [cs.outlineStyle,"
                    " cs.outlineWidth]; })()")
                page.keyboard.press("Space")
                page.wait_for_timeout(300)
                ticked = page.is_checked("#aspects_battery_checkbox")
                # the row that is focused but not selected differs from one that
                # is selected but not focused
                page.keyboard.press("Tab")
                moved = page.evaluate(
                    "(() => { const cs = getComputedStyle(document.querySelector("
                    "'#aspects .shadcn-multiselect-item')); return cs.outlineStyle; })()")
            finally:
                browser.close()
        assert ring == ["solid", "3px"], ring
        assert ticked, "Space did not tick the focused checkbox"
        assert moved == "none", "a selected row that is not focused still shows the ring"

    def test_a_tall_panel_scrolls_inside_itself(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "tall_user",
                                  height=560)
            try:
                dims = page.evaluate(
                    "(() => { const p = document.querySelector('#annotation-forms');"
                    " return [p.clientHeight, p.scrollHeight]; })()")
            finally:
                browser.close()
        assert dims[1] > dims[0], "the panel fit a 560px window; make the test taller"
        assert dims[0] <= 560 - 56 - 32

    def test_one_column_and_no_sideways_scroll_at_390px(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "phone_user",
                                  width=390, height=844)
            try:
                width = page.evaluate("document.documentElement.scrollWidth")
                position = page.evaluate(
                    "getComputedStyle(document.querySelector("
                    "'#annotation-forms')).position")
                display = page.evaluate(
                    "getComputedStyle(document.querySelector("
                    "'#main-content')).display")
            finally:
                browser.close()
        assert width == 390
        assert position == "static" and display == "block"

    def test_the_item_reads_at_a_measure_and_the_panel_is_24rem(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "measure_user")
            try:
                m = page.evaluate("""() => {
                  const t = document.querySelector('[data-field-key=text] .text-display-content');
                  const p = document.querySelector('#annotation-forms');
                  const cs = getComputedStyle(t);
                  return {item: t.getBoundingClientRect().width,
                          size: parseFloat(cs.fontSize), line: parseFloat(cs.lineHeight),
                          panel: p.getBoundingClientRect().width,
                          gap: getComputedStyle(document.querySelector(
                            '.instance-display-container')).rowGap};
                }""")
            finally:
                browser.close()
        assert m["panel"] == pytest.approx(384, abs=1)
        assert m["size"] == pytest.approx(19, abs=0.1)
        assert m["line"] / m["size"] >= 1.6
        assert m["gap"] == "8px", "the !important gap did not beat the inline one"

    def test_the_saved_pill_follows_potatos_own_event(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", "saved_user")
            try:
                page.evaluate("window.__saves = 0;"
                              "document.addEventListener('potato:annotations-saved',"
                              " () => window.__saves++)")
                idle = page.inner_text(".ux-saved")
                page.mouse.click(5, 300)
                page.keyboard.press("1")
                page.wait_for_timeout(1500)
                shown = page.inner_text(".ux-saved")
                saves = page.evaluate("window.__saves")
                page.wait_for_timeout(2500)
                gone = page.inner_text(".ux-saved")
                role = page.get_attribute(".ux-saved", "role")
            finally:
                browser.close()
        assert idle == "" and gone == ""
        assert shown == "Saved" and saves >= 1
        assert role == "status"

    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_contrast_of_the_starter_and_the_banner(self, sites, theme):
        from playwright.sync_api import sync_playwright
        spec = [
            ["item", "[data-field-key=text] .text-display-content", "text"],
            ["caption", "[data-field-key=source] .text-display-content", "text"],
            ["legend", "#sentiment legend", "text"],
            ["cue", "#sentiment legend", "text", "::after"],
            ["option", "#sentiment .shadcn-radio-option:first-child .shadcn-radio-label", "text"],
            ["selected", "#sentiment .shadcn-radio-option:nth-child(2) .shadcn-radio-label", "text"],
            ["badge", "#sentiment .keybinding-badge", "text"],
            ["likert number", "#confidence .shadcn-likert-label", "text"],
            ["likert end", "#confidence .shadcn-likert-endpoint", "text"],
            ["banner", ".annotation-instructions-content", "text"],
            ["banner title", ".annotation-instructions-banner summary", "text"],
        ]
        edges = [
            ["radio edge", "#sentiment .shadcn-radio-input", "border"],
            ["checkbox edge", "#aspects .shadcn-multiselect-checkbox", "border"],
            ["likert edge", "#confidence .shadcn-likert-button", "border"],
            ["textarea edge", "#notes textarea", "border"],
        ]
        with sync_playwright() as play:
            browser, page = _open(play, sites, "starter", f"contrast_{theme}",
                                  theme=theme)
            try:
                page.mouse.click(5, 300)
                page.keyboard.press("2")
                page.wait_for_timeout(300)
                got = page.evaluate(CONTRAST_JS, spec)
                got.update(page.evaluate(CONTRAST_JS, edges))
                # the cue is hidden once answered; measure it on a fresh item
                page2 = browser.new_page(viewport={"width": 1280, "height": 900})
                page2.goto(f"http://127.0.0.1:{sites['starter']['port']}/"
                           f"?user=cue_{theme}", wait_until="load")
                page2.wait_for_selector("#annotation-forms")
                page2.wait_for_timeout(600)
                if theme == "dark":
                    page2.evaluate("document.documentElement.setAttribute("
                                   "'data-theme', 'dark')")
                got["cue"] = page2.evaluate(CONTRAST_JS, [spec[3]])["cue"]
            finally:
                browser.close()
        print(theme, got)
        for name in ("item", "legend", "option", "selected", "badge",
                     "likert number", "likert end", "banner", "banner title",
                     "caption", "cue"):
            assert got[name] >= 4.5, (theme, name, got[name])
        for name in ("radio edge", "checkbox edge", "likert edge", "textarea edge"):
            assert got[name] >= 3, (theme, name, got[name])


@pytest.mark.slow
class TestTheGalleryBlocksActOnTheirFields:
    def _span(self, page, phrase):
        box = page.evaluate("""(ph) => {
          const el = document.querySelector('#text-content-story');
          const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let n;
          while ((n = w.nextNode())) { const i = n.data.indexOf(ph); if (i >= 0) {
            const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + ph.length);
            const b = r.getBoundingClientRect();
            return [b.left + 1, b.top + b.height / 2, b.right - 1]; } }
          return null; }""", phrase)
        page.keyboard.press("1")
        page.wait_for_timeout(150)
        page.mouse.move(box[0], box[1])
        page.mouse.down()
        page.mouse.move(box[2], box[1], steps=6)
        page.mouse.up()
        page.wait_for_timeout(400)

    def test_dialogue_turns_sit_left_and_right(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "rich", "dlg_user")
            try:
                rects = page.evaluate("""() => {
                  const c = document.querySelector('.dialogue-display-content').getBoundingClientRect();
                  return {box: [c.left, c.right],
                    turns: [...document.querySelectorAll('.dialogue-turn')].map(t => {
                      const r = t.getBoundingClientRect();
                      return [r.left, r.right, getComputedStyle(t).backgroundColor,
                              getComputedStyle(t.querySelector('.dialogue-speaker')).display]; })};
                }""")
                text_before = page.inner_text(".dialogue-display-content")
            finally:
                browser.close()
        agent, customer = rects["turns"][0], rects["turns"][1]
        assert agent[0] == pytest.approx(rects["box"][0], abs=1)
        assert customer[1] == pytest.approx(rects["box"][1], abs=1)
        assert agent[2] != customer[2]
        assert agent[3] == "block"
        assert "Agent:" in text_before and "Customer:" in text_before

    def test_metadata_tags_share_a_row_above_the_item(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "rich", "meta_user", width=1280)
            try:
                tops = page.evaluate("""() => ['id', 'source', 'date', 'conversation']
                  .map(k => { const r = document.querySelector(
                    '[data-field-key=' + k + ']').getBoundingClientRect();
                    return [Math.round(r.top), Math.round(r.height)]; })""")
            finally:
                browser.close()
        id_, source, date, conversation = tops
        assert id_[0] == source[0] == date[0], "the tags are not on one row"
        assert conversation[0] > id_[0] + id_[1], "the item is not below the tags"

    def test_a_span_still_saves_and_its_label_chip_is_restyled(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "rich", "span_user")
            try:
                page.mouse.click(5, 300)
                self._span(page, "Maria Okafor")
                chip = page.evaluate("""() => {
                  const l = document.querySelector('.span-overlay-pure .span-label');
                  const cs = getComputedStyle(l);
                  return [cs.backgroundColor, cs.color, cs.fontSize, l.textContent]; }""")
                page.keyboard.press("y")
                page.wait_for_timeout(1500)
            finally:
                browser.close()
        assert chip[3] == "person"
        assert chip[0] != "rgba(0, 0, 0, 0.85)", "Potato's black chip was not overridden"
        assert chip[2] == "12px"
        spans = json.loads((sites["rich"]["dir"] / "output" / "span_user"
                            / "user_state.json").read_text(encoding="utf-8"))
        stored = json.dumps(spans["instance_id_to_span_to_value"])
        assert "Maria Okafor" in stored or "person" in stored

    def test_the_image_fits_the_window_beside_the_panel(self, sites):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = _open(play, sites, "rich", "img_user", height=900)
            try:
                m = page.evaluate("""() => {
                  const i = document.querySelector('.display-image');
                  const mat = document.querySelector('.image-zoom-container');
                  return {h: i.getBoundingClientRect().height,
                          w: i.getBoundingClientRect().width,
                          mat: getComputedStyle(mat).backgroundColor,
                          matw: mat.getBoundingClientRect().width};
                }""")
            finally:
                browser.close()
        assert m["h"] <= 900 - 56 - 96 + 1
        assert m["w"] <= m["matw"]
        assert m["mat"] != "rgba(0, 0, 0, 0)"

    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_contrast_of_the_gallery_blocks(self, sites, theme):
        from playwright.sync_api import sync_playwright
        spec = [
            ["agent bubble", ".dialogue-turn:nth-child(1) .dialogue-text", "text"],
            ["agent name", ".dialogue-turn:nth-child(1) .dialogue-speaker", "text"],
            ["customer bubble", ".dialogue-turn:nth-child(2) .dialogue-text", "text"],
            ["customer name", ".dialogue-turn:nth-child(2) .dialogue-speaker", "text"],
            ["tag label", "[data-field-key=id] .display-field-label", "text"],
            ["tag value", "[data-field-key=id] .text-display-content", "text"],
            ["tag edge", "[data-field-key=id]", "border"],
            ["span chip", ".span-overlay-pure .span-label", "text"],
            ["span delete", ".span-overlay-pure .span-delete-btn", "text"],
            ["saved pill", ".ux-saved", "text"],
        ]
        with sync_playwright() as play:
            browser, page = _open(play, sites, "rich", f"gal_{theme}", theme=theme)
            try:
                page.mouse.click(5, 300)
                self._span(page, "Maria Okafor")
                page.evaluate("document.querySelector('.ux-saved').textContent = 'Saved'")
                got = page.evaluate(CONTRAST_JS, spec)
            finally:
                browser.close()
        print(theme, got)
        for name in ("agent bubble", "agent name", "customer bubble",
                     "customer name", "tag label", "tag value", "span chip",
                     "saved pill"):
            assert got[name] >= 4.5, (theme, name, got[name])
        assert got["tag edge"] is not None
