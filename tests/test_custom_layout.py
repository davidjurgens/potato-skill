"""The custom-interface example in visual-design.md must work, not just read well.

`visual-design.md` ships a stylesheet and a form layout an agent is meant to
copy, and makes claims about how Potato's page treats them: which hooks exist,
which tokens are defined, which attributes make an answer save. Prose checks
cannot reach any of that, and a layout that looks right and drops answers is
the failure that matters.

Two layers:

* Static, fast: every class, id and custom property the example's CSS names
  exists in the Potato checkout, the handlers its markup calls are defined, and
  its markup carries the attributes the contract table lists.
* Rendered, `slow`: the example is written to a directory, booted, and driven
  with the keyboard. Answers must reach `user_state.json`, a required question
  must block Next, and the two Potato behaviours the prose reports as
  limitations (Left/Right change the item while a radio has focus; the
  instructions banner reopens on every item) must still hold. When Potato
  fixes either, this fails, and the prose should be rewritten rather than the
  test loosened.

The example is pulled out of the markdown, so the file and the test cannot
disagree.
"""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from skillpack import has_potato_repo, potato_repo_path, reference_path

DOC = Path(reference_path("visual-design.md"))

DATA = [
    {"id": "r1", "source": "Product review",
     "text": "The battery lasts two days but the screen scratches."},
    {"id": "r2", "source": "Product review",
     "text": "Shipping took three weeks. The product itself is fine."},
]


def _blocks(language: str):
    return re.findall(r"```" + language + r"\n(.*?)```",
                      DOC.read_text(encoding="utf-8"), re.S)


def _find(language: str, marker: str) -> str:
    hits = [b for b in _blocks(language) if marker in b]
    assert len(hits) == 1, (
        f"expected exactly one {language} block containing {marker!r} in "
        f"visual-design.md, found {len(hits)}")
    return hits[0]


@pytest.fixture(scope="module")
def example():
    return {
        "config": _find("yaml", "annotation_task_name: Review sentiment"),
        "css": _find("css", ".ux-chip-body"),
        "html": _find("html", 'class="annotation_schema ux-form"'),
    }


needs_potato = pytest.mark.skipif(
    not has_potato_repo(), reason="no Potato checkout; set POTATO_REPO")


def _potato_text(*subdirs: str, suffixes=(".html", ".css", ".js", ".py")) -> str:
    chunks = []
    for sub in subdirs:
        root = potato_repo_path("potato", sub)
        for base, _dirs, files in os.walk(root):
            for name in files:
                if name.endswith(suffixes):
                    chunks.append(Path(base, name).read_text(
                        encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


@needs_potato
class TestTheHooksTheExampleStylesExist:
    def test_every_class_and_id_in_the_css_is_a_potato_hook_or_ours(self, example):
        """A selector for something Potato does not render styles nothing."""
        ours = re.compile(r"^(ux-|tone-)")
        names = set(re.findall(r"[.#]([A-Za-z][\w-]*)", example["css"]))
        # strip things that are not selectors: hex colours, numbers in values
        names = {n for n in names if not re.fullmatch(r"[0-9a-fA-F]{3,8}", n)}
        theirs = sorted(n for n in names if not ours.match(n))
        corpus = _potato_text("templates", "static", "server_utils", "schemas")
        missing = [n for n in theirs if n not in corpus]
        assert not missing, (
            "the example's CSS targets Potato classes or ids that no longer "
            f"appear in templates, static or server code: {missing}")

    def test_every_token_the_css_reads_is_defined(self, example):
        defined = set(re.findall(
            r"(--[a-z0-9-]+)\s*:", Path(potato_repo_path(
                "potato", "static", "styles.css")).read_text(encoding="utf-8")))
        # `--ux-*` are the example's own: declared in the CSS, or set from the
        # layout's script with setProperty.
        own = set(re.findall(r"(--ux-[a-z0-9-]+)\s*:", example["css"]))
        own |= set(re.findall(r"setProperty\('(--ux-[a-z0-9-]+)'", example["html"]))
        used = set(re.findall(r"var\((--[a-z0-9-]+)", example["css"]))
        missing = sorted(used - defined - own)
        assert not missing, f"custom properties read but never defined: {missing}"

    def test_the_tokens_the_prose_recommends_flip_in_the_dark_theme(self):
        """The doc's claim is that a stylesheet of tokens gets dark for free."""
        css = Path(potato_repo_path(
            "potato", "static", "styles.css")).read_text(encoding="utf-8")
        dark = css[css.index(':root[data-theme="dark"]'):]
        dark = dark[:dark.index("\n}\n")]
        for token in ("--background", "--card", "--foreground", "--muted",
                      "--muted-foreground", "--primary", "--primary-tint",
                      "--ring", "--border", "--success-text", "--success-tint",
                      "--warning-text", "--warning-tint", "--destructive-text",
                      "--destructive-tint"):
            assert re.search(re.escape(token) + r"\s*:", dark), (
                f"{token} is not redefined for the dark theme, so a stylesheet "
                f"built on it would not follow ui.theme")

    def test_the_handlers_the_markup_calls_are_defined(self, example):
        called = set(re.findall(r'onclick="(\w+)\(this\)',
                                example["html"]))
        called |= set(re.findall(r';(\w+)\(this\)', example["html"]))
        assert called >= {"onlyOne", "registerAnnotation", "whetherNone"}
        js = _potato_text("static", suffixes=(".js",))
        for name in sorted(called):
            assert re.search(r"function\s+" + name + r"\b|window\." + name
                             + r"\s*=", js), f"{name} is not defined in Potato's JS"

    def test_the_progress_counter_the_script_reads_is_rendered(self):
        template = Path(potato_repo_path(
            "potato", "templates", "base_template_v2.html")).read_text(
                encoding="utf-8")
        assert 'id="progress-counter"' in template


class TestTheMarkupCarriesTheContract:
    def _inputs(self, html):
        return re.findall(r"<input\b(.*?)>", html, re.S)

    def test_every_input_names_its_scheme_and_label(self, example):
        for tag in self._inputs(example["html"]):
            assert "annotation-input" in tag, tag
            assert re.search(r'\bschema="\w+"', tag), tag
            assert re.search(r'\blabel_name="[^"]+"', tag), tag

    def test_every_scheme_in_the_config_has_a_matching_form(self, example):
        config = yaml.safe_load(example["config"])
        names = [s["name"] for s in config["annotation_schemes"]]
        for name in names:
            assert re.search(r'<form id="%s"[^>]*data-schema-name="%s"'
                             % (name, name), example["html"]), name

    def test_required_in_the_config_is_required_in_the_markup(self, example):
        config = yaml.safe_load(example["config"])
        for scheme in config["annotation_schemes"]:
            form = re.search(
                r'<form id="%s".*?</form>' % scheme["name"],
                example["html"], re.S).group(0)
            marked = 'validation="required"' in form
            assert marked == bool(scheme.get("required")), (
                f"{scheme['name']}: required is {scheme.get('required')} in "
                f"the config and the markup says {marked}. The server enforces "
                f"the config; only the markup shows the annotator why Next "
                f"does nothing.")

    def test_shortcut_keys_in_the_markup_match_the_config(self, example):
        config = yaml.safe_load(example["config"])
        radio = next(s for s in config["annotation_schemes"]
                     if s["name"] == "sentiment")
        declared = [l["key_value"] for l in radio["labels"]]
        in_markup = re.findall(r'name="sentiment"[^>]*data-key="(\w)"',
                               example["html"])
        assert declared == in_markup


# ---- rendered ---------------------------------------------------------------

def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _browser_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    try:
        with sync_playwright() as play:
            play.chromium.launch().close()
    except Exception:
        return False
    return True


def _kill(proc) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        proc.kill()
    proc.wait(timeout=30)


@pytest.fixture(scope="module")
def served(tmp_path_factory, example):
    if not has_potato_repo():
        pytest.skip("no Potato checkout; set POTATO_REPO")
    if not _browser_available():
        pytest.skip("no headless Chromium; run `playwright install chromium`")

    work = Path(tmp_path_factory.mktemp("custom_layout"))
    (work / "data").mkdir()
    (work / "static").mkdir()
    (work / "layouts").mkdir()
    (work / "data" / "items.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in DATA), encoding="utf-8")
    (work / "static" / "custom.css").write_text(example["css"], encoding="utf-8")
    (work / "layouts" / "custom_task_layout.html").write_text(
        example["html"], encoding="utf-8")

    config = yaml.safe_load(example["config"])
    # Identity from the query string, so the browser never meets a login page.
    config["login"] = {"type": "url_direct", "url_argument": "user"}
    config.pop("user_config", None)
    port = _free_port()
    (work / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")

    log_path = work / "server.log"
    with open(log_path, "w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "potato.flask_server", "start",
             "config.yaml", "-p", str(port)],
            cwd=str(work), stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True)
    deadline = time.time() + 180
    ready = False
    while time.time() < deadline and proc.poll() is None:
        text = log_path.read_text(encoding="utf-8", errors="replace")
        if "Running on" in text or "Serving Flask" in text:
            ready = True
            time.sleep(2)
            break
        time.sleep(1)
    if not ready:
        text = log_path.read_text(encoding="utf-8", errors="replace")
        _kill(proc)
        pytest.fail("the example never reached its readiness line:\n"
                    + "\n".join(text.splitlines()[-30:]))
    try:
        yield {"dir": work, "port": port, "log_path": log_path}
    finally:
        _kill(proc)


def _state(work: Path, user: str) -> dict:
    return json.loads((work / "output" / user / "user_state.json").read_text(
        encoding="utf-8"))["instance_id_to_label_to_value"]


@pytest.mark.slow
class TestTheExampleWorksInABrowser:
    def _page(self, play, served, user):
        browser = play.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(f"http://127.0.0.1:{served['port']}/?user={user}",
                  wait_until="networkidle", timeout=60000)
        page.wait_for_selector("#sentiment", timeout=30000)
        return browser, page

    def test_the_custom_layout_was_used(self, served):
        log = served["log_path"].read_text(encoding="utf-8", errors="replace")
        assert "Using custom task layout file" in log

    def test_keyboard_and_pointer_answers_reach_user_state(self, served):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = self._page(play, served, "kbd_user")
            try:
                page.keyboard.press("1")      # sentiment: positive
                page.keyboard.press("4")      # aspects: battery
                page.click("#confidence_4_radio + .ux-step-body")
                page.fill("#notes_text_box_text", "fine battery")
                page.wait_for_timeout(500)
                page.click("#next-btn")
                page.wait_for_timeout(1500)
            finally:
                browser.close()
        stored = {(e[0]["schema"], e[0]["name"]): e[1]
                  for e in _state(served["dir"], "kbd_user")["r1"]}
        assert stored == {
            ("sentiment", "positive"): "positive",
            ("aspects", "battery"): "battery",
            ("confidence", "4"): "4",
            ("notes", "text_box"): "fine battery",
        }

    def test_a_required_question_blocks_next(self, served):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = self._page(play, served, "req_user")
            try:
                page.click("#next-btn")
                page.wait_for_timeout(800)
                where = page.inner_text("#instance-number")
                banner = page.inner_text("#required-fields-error")
                outlined = page.evaluate(
                    "document.querySelector('#sentiment')"
                    ".classList.contains('required-unfilled')")
            finally:
                browser.close()
        assert where == "#1"
        assert "Overall sentiment" in banner
        assert "pick one" not in banner, "the hint leaked into the error banner"
        assert outlined

    def test_the_selected_chip_exposes_a_clean_accessible_name(self, served):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = self._page(play, served, "aria_user")
            try:
                page.keyboard.press("1")
                tree = page.locator("#annotation-forms").aria_snapshot()
            finally:
                browser.close()
        assert 'radio "Positive" [checked]' in tree, tree

    def test_the_answer_panel_does_not_move_between_items(self, served):
        from playwright.sync_api import sync_playwright
        probe = ("(() => { const r = document.querySelector('#annotation-forms')"
                 ".getBoundingClientRect(); return [Math.round(r.top + scrollY),"
                 " Math.round(r.height)]; })()")
        with sync_playwright() as play:
            browser, page = self._page(play, served, "stable_user")
            try:
                first = page.evaluate(probe)
                page.keyboard.press("2")
                page.wait_for_timeout(300)
                page.click("#next-btn")
                page.wait_for_timeout(1200)
                second = page.evaluate(probe)
            finally:
                browser.close()
        assert first == second

    def test_left_and_right_move_within_a_focused_radio_group(self, served):
        """visual-design.md says, from 2.16, Right moves the selection inside a
        focused radio group and leaves the item alone, and that a skip link is
        the first Tab stop."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = self._page(play, served, "arrow_user")
            try:
                page.keyboard.press("Tab")
                first_stop = page.evaluate(
                    "document.activeElement.getAttribute('href')")
                page.keyboard.press("1")          # answer the required question
                page.wait_for_timeout(300)
                page.focus("#sentiment_positive_radio")
                page.keyboard.press("ArrowRight")
                page.wait_for_timeout(900)
                where = page.inner_text("#instance-number")
                moved = page.evaluate(
                    "document.activeElement.id !== 'sentiment_positive_radio'")
            finally:
                browser.close()
        assert first_stop == "#task_layout", (
            "the first Tab stop is no longer the skip link. Potato changed; "
            "rewrite the Keyboard-only paragraph in visual-design.md.")
        assert where == "#1" and moved, (
            "ArrowRight on a focused radio changed the item or did not move the "
            "selection. Potato changed; rewrite the Keyboard-only paragraph in "
            "visual-design.md.")

    def test_a_closed_instructions_banner_stays_closed(self, served):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as play:
            browser, page = self._page(play, served, "banner_user")
            try:
                page.click(".annotation-instructions-banner summary")
                page.keyboard.press("1")
                page.click("#next-btn")
                page.wait_for_timeout(1200)
                after_next = page.evaluate(
                    "document.querySelector('.annotation-instructions-banner').open")
                page.reload(wait_until="networkidle")
                page.wait_for_timeout(800)
                after_reload = page.evaluate(
                    "document.querySelector('.annotation-instructions-banner').open")
            finally:
                browser.close()
        assert not after_next and not after_reload, (
            "a closed instructions banner reopened. Potato changed; rewrite the "
            "Instruction panels paragraph in visual-design.md.")
