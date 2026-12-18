# Designing a custom interface

`building-the-ui.md` covers what Potato lays out for you. This file covers what
to do when the stock page is not enough. Read the "Changing the interface" table
in `evaluating-the-ui.md` first and stop at the first row that fixes the
problem. For a page that looks better without new markup, copy the
stylesheet-only starter below and add blocks from the gallery after it. Replacing
the form markup with a hand-written `task_layout` is the last resort, and the
second half of this file is for that case.

Every claim here was run on Potato 2.15.0 with Chromium driven by Playwright,
except the ones listed under *Not verified* at the end. The keyboard and
instructions-banner passages were run again on 2.16.2, the current pin, because
both behaviours changed.
`tests/test_gallery.py` extracts the starter and every gallery block from this
file, boots them against a real server and checks them, and
`tests/test_custom_layout.py` does the same for the worked example near the
bottom, so the code in this file cannot drift from the server unnoticed.

## Where to make changes

| Seam | Reaches | Does not reach |
|---|---|---|
| `base_css` | Every page: colours, type, spacing, the page grid, the item card, the look of the stock form | The markup. A rule cannot add an element or move an input |
| `task_layout` | The form area only (`#annotation-forms`): the markup of each question | The navbar, the item, the Next button, the footer |
| `instance_display` | The item: which fields, their order, `direction`, `gap`, a label per field | Per-field width. That needs a positional `base_css` rule |
| `annotation_instructions` | A banner above the item. Markdown or HTML | Whether it stays collapsed. See below |
| `custom_footer_html` | HTML after the Next button | Anything above it |

The navbar, the Next and Previous buttons and the footer are not configurable.
`header_file` is inert. A custom design is therefore a restyled card plus a
different answer panel, inside Potato's frame.

**When a custom page is worth it.** The stock 2.15 form is already tidy: a
two-column card grid, shortcut badges, a dark theme. Go custom when the answer
controls are the interface (hundreds of items an hour and the annotator's hand
never leaves the keys), when the item is long enough that the answers scroll out
of view, when two candidates must sit side by side as twins, or when the task
needs a rubric next to the controls. A purely cosmetic wish is `base_css` and
nothing else: start from the starter below.

**What it costs.** A file named by `task_layout` is read as written. It is not
regenerated, so a label you add to `annotation_schemes` later does not appear in
it, and a scheme that gains a feature in a later Potato does not gain it here.
Edits to the layout file need a server restart: I changed a legend with the
server running and the page kept the old one. `base_css` is read at startup as
well. Restart after every edit and the loop stays short.

## The page you are styling

The handles that exist on a rendered annotation page, in document order:

```
nav.potato-navbar                         brand, status, #progress-counter, #instance-number, jump, theme toggle, user
.container-fluid
  #task_layout.shadcn-card
    #main-content                         display set to block by script once the item loads
      details.annotation-instructions-banner   only when annotation_instructions is set
      .instance-area                      the item; border-bottom 1px
        .display-field[data-field-key]    one per instance_display field; border 1px, padding 24px
          .text-display-content
      #annotation-forms                   your task_layout file lands here
        .annotation_schema
          form.annotation-form[data-schema-name]
  .potato-nav                             #prev-btn, #next-btn
  footer.potato-footer
```

**Nine things in that stylesheet will beat a naive rule.** Each cost me a render
to find.

| You write | Why nothing happens | Fix |
|---|---|---|
| `#main-content { display: grid }` | Potato's script sets `style="display: block"` inline once the item loads, and an inline style outranks a stylesheet rule | `#main-content:not([style*="none"]) { display: grid !important }`. The `:not()` keeps the loading state, `display: none`, hidden |
| `.my-wrapper { flex-direction: column; align-items: stretch }` on the file's outer div | `#annotation-forms > .annotation_schema` is a wrapping row with `align-items: flex-start`, and an id selector outranks a class. Children shrink to their content, so a textarea came out 212px wide | Repeat the id: `#annotation-forms > .my-wrapper { ... }` |
| Zero margin and padding on a chip `label` | `.annotation-form fieldset label` pads each label 4px 6px and gives it a negative left margin | Prefix with `#annotation-forms` |
| `color` on a `span`, `em`, `strong`, `b` or `i` inside a question | `.annotation-form fieldset span, ...` sets `color: var(--text-color) !important` | Build the part you want coloured from `small`, `kbd` or `div`, or accept `--text-color`, or use `!important` yourself |
| A caption field with no box | Each `.display-field` carries a border and 24px padding | `.display-field[data-field-key="source"] { border: 0; padding: 0; background: none }` |
| `gap` on `.instance-display-container` | The gap is an inline style from `instance_display.layout.gap` | Set it in the config, or write `gap: ... !important`: a stylesheet `!important` beats a plain inline style |
| `position: sticky` on the answer panel, which then scrolls away | `.shadcn-card` is `overflow: hidden` and `.shadcn-card-content` is `overflow-y: auto`; either is the scroll container sticky looks at | `.shadcn-card { overflow: clip }` and `.shadcn-card-content { overflow: visible }` |
| `position: sticky; top: 0` or `top: 16px` | The navbar is sticky and 56px high, so the element sticks underneath it | `top: calc(56px + var(--space-md))` |
| `position: sticky` on an item field | Each field's wrapper carries `style="position: relative"` | `position: sticky !important` |
| A width on a question's content, which stays as narrow as its label | `fieldset[schema]` is `width: fit-content` | `#annotation-forms .annotation-form fieldset { width: 100% }` |

## Design principles

An annotation page is used differently from a product page. The annotator sees
the same layout hundreds of times, in a row, tired. The design succeeds when
they stop noticing it. These are the rules I would apply, in the order I would
check them.

**1. The item is the largest, darkest thing on the page.** Three levels of
emphasis and no more: the item, then the question and its controls, then
everything that supports them (source, hint, shortcut badge, progress).
Supporting text goes quiet with `--muted-foreground`, not with a smaller size
alone. If a screenshot squinted at shows the control panel first, the hierarchy
is upside down.

**2. Hold the item to a reading measure.** 60 to 70 characters per line, so
`max-width: 66ch` on the text, and a line height of 1.6 or more. Potato's
`--text-lg` (1.1875rem, 19px) is the size its own stylesheet reserves for "instance text to
annotate"; keep it.

**3. Controls do not move between items.** Position is memory. The answer panel
should start at the same y-coordinate on every item and have the same height, so
the hand and the eye go to the same place. Reserve space for anything that
sometimes appears (an error line, a conditional follow-up) rather than letting
it push the form down. Check by measuring `#annotation-forms` top and height on
three different items. In the example the panel sat at y=258 and was 648px tall
on all four, while the item card beside it ranged from 164 to 195px.

**4. One accent, and colour only where the label has a polarity.** Selected
state uses the accent (`--primary-tint` fill, `--primary` edge). Colour a label
with `--success-*`, `--warning-*` or `--destructive-*` only when its meaning
really is good, middling and bad: sentiment, severity, a pass/fail. Colouring
categories that have no order (topics, entity types) invents a ranking the data
does not have and primes the annotator toward the red one. Never let colour be
the only cue; a check mark and a heavier edge do the work too.

**5. Dense, not cramped.** The pack's earlier rule stands: if the item and every
question do not fit in two screens, restructure (`building-the-ui.md`, *Form
density*). Within that, tight inside a question (8px between a legend and its
chips), loose between questions (24px). Use Potato's `--space-*` scale
(4, 8, 16, 24, 32px) so nothing lands on a one-off value.

**6. Targets you can hit without looking.** 44px high for anything clicked, 8px
between neighbours. The whole chip is the target, not the circle inside it:
wrap the input in its `label`.

**7. Type is a scale, not a mood.** Two weights (400 and 600), one family, no
all-caps labels, tabular numerals for counters (`font-variant-numeric:
tabular-nums`), monospace only for code and ids. Do not `@import` a web font in
`base_css`. Potato ships its face, Outfit, from `static/vendor/outfit/`. A
remote import sends every annotator's IP address to the font host, and on an
air-gapped host the page falls back to the system font.

**8. No motion on the item.** Nothing fades, slides or bounces when the item
changes. At 500 items a 300ms entrance is 2.5 minutes of waiting. Transitions
of 120ms on a chip's background are fine; they confirm a press.

**What to leave out.** Gradients, glass, heavy shadows, emoji standing in for
icons, centred paragraphs, a card inside a card, a modal for anything the
annotator needs to do on every item, a coloured stripe down one side of a box.
None of them helps the judgement and each is something to look at while making
it.

## Tokens

Potato 2.15 defines its theme as CSS custom properties on `:root` and flips them
under `:root[data-theme="dark"]`. A `base_css` built only from these gets the
dark theme without a second stylesheet. Under `ui.theme: auto` annotators see
both, so this is not optional.

| Use for | Tokens |
|---|---|
| Page and card | `--background`, `--card`, `--foreground`, `--muted`, `--border` |
| Reading text | `--foreground`, `--text-color`, `--heading-color` |
| Quiet text | `--muted-foreground` |
| Accent, selected, focus | `--primary`, `--primary-tint`, `--primary-foreground`, `--ring` |
| Good, middling, bad | `--success-text` / `--success-tint`, `--warning-text` / `--warning-tint`, `--destructive-text` / `--destructive-tint` |
| Type | `--text-xs` 12px, `--text-sm` 13px, `--text-dense` 14px, `--text-base` 16px, `--text-lg` 19px, `--font-sans`, `--font-mono` |
| Space and shape | `--space-xs` to `--space-xl` (4, 8, 16, 24, 32px), `--radius` |

Two of them are not what their names suggest.

**`--border` and `--input` are decoration in the light theme.** Both are
`#e4e4e7`, which is 1.27:1 against white. A control whose only edge is
`--input` has no visible boundary for someone with low vision (WCAG asks 3:1 for
the edge of a control). I used `--muted-foreground` for chip and textarea edges:
4.83:1 on white and 6.91:1 on the dark card.

**`--destructive` is a fill, not a text colour.** Red words use
`--destructive-text`, and likewise `--warning-text` and `--success-text`. Each
sits on its own `-tint` at 9.0 to 10.9:1 in both themes (measured on the chips
below).

The navbar is a fixed purple in both themes, and its text is white. Its fill is
`--navbar-bg`: overriding that in a stylesheet changed the navbar's computed
background, and the white text then needs measuring against the new colour.

## A stylesheet-only starter

Start here. This `base_css` restyles the form Potato generates and changes no
markup, so it follows the config: add a label or a question and the page picks it
up. It gives the item a reading measure, puts the answers in a sticky panel on
the right (one column below 900px), turns each radio and checkbox row into a
44px target with a selected state, and quiets the source line. Every colour is a
token, so `ui.theme: auto` works.

```css
/* Starter: restyles the form Potato generates. No markup changes, tokens only. */

/* Page: a wider column, so the item and the answer panel fit side by side. */
body:has(#annotation-forms) .container-fluid { max-width: 1180px; }

/* Potato sets style="display: block" on #main-content once the item loads, and an
   inline style beats a stylesheet rule unless the rule is !important. The :not()
   keeps the loading state (display: none) hidden. */
#main-content:not([style*="none"]) {
  display: grid !important;
  grid-template-columns: minmax(0, 1fr) 24rem;
  column-gap: var(--space-xl);
  align-items: start;
}
#main-content > * { grid-column: 1 / -1; }
#main-content > .annotation-instructions-banner { grid-row: 1; }
#main-content > .instance-area { grid-column: 1; grid-row: 2; border-bottom: 0; }
/* The card is overflow: hidden and its content wrapper overflow-y: auto. Either one
   becomes the scroll container sticky looks at, and nothing then sticks. clip still
   rounds the corners and is not a scroll container. */
.shadcn-card { overflow: clip; }
.shadcn-card-content { overflow: visible; }
/* The navbar is sticky and 56px high, so the panel sticks below it. The
   max-height keeps a tall panel reachable: it scrolls inside itself. */
#main-content > #annotation-forms {
  grid-column: 2; grid-row: 2;
  position: sticky; top: calc(56px + var(--space-md));
  max-height: calc(100vh - 56px - 2 * var(--space-md)); overflow-y: auto;
  padding: var(--space-xs) var(--space-md);
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--card);
}
@media (max-width: 900px) {
  #main-content:not([style*="none"]) { display: block !important; }
  #main-content > #annotation-forms { position: static; max-height: none; overflow: visible; margin-top: var(--space-lg); }
}

/* The item: reading width, generous leading, no box. */
.instance-display-container { gap: var(--space-sm) !important; }   /* beats the inline gap */
.display-field-resizable { resize: none; overflow: visible; min-height: 0 !important; max-height: none; }
.display-field-resizable::after { display: none; }
.instance-area .display-field { padding: 0; border: 0; background: none; margin-bottom: 0; }
.instance-area .text-display-content { font-size: var(--text-lg); line-height: 1.7; max-width: 66ch; }
/* Fields you want as a quiet caption: edit this list to name yours. */
.instance-area [data-field-key="source"] .text-display-content,
.instance-area [data-field-key="meta"] .text-display-content,
.instance-area [data-field-key="id"] .text-display-content {
  font-size: var(--text-sm); line-height: 1.4; color: var(--muted-foreground);
}

/* The panel: one box, questions separated by a hairline. */
#annotation-forms > .annotation_schema {
  display: flex; flex-direction: column; flex-wrap: nowrap; align-items: stretch; gap: 0;
}
#annotation-forms .annotation_schema > .annotation-form {
  flex: none; width: 100%; max-width: none; margin: 0; align-items: stretch;
  padding: var(--space-md) 0; border: 0; border-top: 1px solid var(--border);
  border-radius: 0; box-shadow: none;
}
#annotation-forms .annotation_schema > .annotation-form:first-child { border-top: 0; }
/* fieldset[schema] is width: fit-content, which left every option row as narrow as its label. */
#annotation-forms .annotation-form fieldset { width: 100%; max-width: none; padding: 0; min-width: 0; }
.annotation-form legend {
  padding: 0; margin-bottom: var(--space-sm);
  font-size: var(--text-base); font-weight: 600; letter-spacing: 0;
}

/* Radio and checkbox options: the whole row is the target. Potato's label
   covers only its own text, so a transparent layer over the row extends it. */
#annotation-forms .shadcn-radio-option,
#annotation-forms .shadcn-multiselect-item {
  position: relative; min-height: 2.75rem; padding: 0 0.875rem; margin: 0;
  border: 1px solid transparent; border-radius: var(--radius);
  transition: background-color .12s, border-color .12s;
}
#annotation-forms .shadcn-radio-options,
#annotation-forms .shadcn-multiselect-grid { gap: var(--space-xs); }
#annotation-forms .shadcn-radio-option:hover,
#annotation-forms .shadcn-multiselect-item:hover { background: var(--muted); }
#annotation-forms .shadcn-radio-label,
#annotation-forms .shadcn-multiselect-label {
  display: flex; align-items: center; flex: 1; margin: 0; padding: 0;
  font-weight: 400;
}
#annotation-forms .shadcn-radio-label::after,
#annotation-forms .shadcn-multiselect-label::after { content: ""; position: absolute; inset: 0; }
#annotation-forms .keybinding-badge {
  margin-left: auto; padding: 0.2rem 0.4rem;
  font-size: var(--text-xs); border: 1px solid var(--border);
}
/* Selected: fill, heavier edge and the filled dot or check Potato already draws,
   so colour is never the only cue. */
#annotation-forms .shadcn-radio-option:has(:checked),
#annotation-forms .shadcn-multiselect-item:has(:checked) {
  background: var(--primary-tint); border-color: var(--primary);
  box-shadow: inset 0 0 0 1px var(--primary);
}
#annotation-forms .shadcn-radio-option:has(:checked) .shadcn-radio-label,
#annotation-forms .shadcn-multiselect-item:has(:checked) .shadcn-multiselect-label { font-weight: 600; }
#annotation-forms .shadcn-radio-option:has(:focus-visible),
#annotation-forms .shadcn-multiselect-item:has(:focus-visible) {
  outline: 3px solid var(--ring); outline-offset: 2px;
}
#annotation-forms .shadcn-radio-input,
#annotation-forms .shadcn-multiselect-checkbox { flex: none; }

/* Likert: bigger targets, the end labels under the scale instead of beside it. */
#annotation-forms .shadcn-likert-scale {
  display: grid; grid-template-columns: 1fr 1fr; max-width: none !important; width: 100%;
}
#annotation-forms .shadcn-likert-options { grid-column: 1 / -1; grid-row: 1; padding: 0; gap: 0; }
#annotation-forms .shadcn-likert-endpoint {
  grid-row: 2; padding: 0; max-width: none; font-size: var(--text-sm);
}
#annotation-forms .shadcn-likert-endpoint:last-child { grid-column: 2; justify-content: flex-end; }
#annotation-forms .shadcn-likert-option { min-width: 2.75rem; padding: 0.5rem 0; }
#annotation-forms .shadcn-likert-button { width: 1.5rem; height: 1.5rem; border-color: var(--muted-foreground); }
#annotation-forms .shadcn-likert-button::after { content: ""; position: absolute; inset: 0; }
#annotation-forms .shadcn-likert-track { left: 1.375rem; right: 1.375rem; top: 1.25rem; }
#annotation-forms .shadcn-likert-label { font-size: var(--text-sm); }
#annotation-forms .shadcn-likert-option:has(:focus-visible) { outline: 3px solid var(--ring); border-radius: var(--radius); }

/* Text box: an edge you can see. */
#annotation-forms .shadcn-textbox-input {
  max-width: none; border-color: var(--muted-foreground); background: var(--card);
}
#annotation-forms .shadcn-textbox-input:focus-visible { outline: 3px solid var(--ring); outline-offset: 2px; box-shadow: none; }
```

The `config.yaml` it was tested with is the review task from the worked example
below: one radio, one multiselect, one likert, one text box, no `task_layout`.
`base_css` is the only line that differs from the stock page.

**What I measured.** The same input on a stock page and a starter page (`2`,
`4`, a likert point, a note, Next) wrote identical entries to `user_state.json`.
A required radio left blank still blocked Next, outlined the question and printed
the banner. Tab then Shift+Tab put a 3px ring on the focused row, Space ticked a
focused checkbox, and the ring went away when focus moved on, so a selected row
and a focused row look different. At 1280px the item text was 19px at a line
height of 1.7, capped at 66ch, and the panel was 384px wide. After scrolling
900px into a long item the panel sat at y=72 (navbar 56px plus 16px). In a 560px
window the panel was 470px high with 762px of content and scrolled inside
itself. At 390px the page was one column with no sideways scroll. Text on the
card measured 19.9 and 17.0 (item, questions), 10.31 and 11.99 (options), 4.83
and 6.91 (caption, hint-level text), and every control edge (radio, checkbox,
likert circle, text box) 4.83 to 7.76 against the card. `tests/test_gallery.py`
boots a stock page and a starter page on the same config and compares what they
save.

**The whole-row target.** Potato's radio and checkbox labels cover only their own
text. The stylesheet stretches each label's `::after` over the whole option row,
so a click anywhere on the row lands on the label and checks its input; the
likert circle does the same over its column. A click 6px from the right end of
the Mixed row selected it, and a click on the number under a likert circle
selected that point. No script is involved.

**Three things the starter had to undo**, each found by looking at a rule that
had no effect:

- The card is `overflow: hidden` and its content wrapper is `overflow-y: auto`.
  Either makes that element the scroll container that `position: sticky` looks
  at, so the panel scrolled away with the page. `overflow: clip` keeps the rounded
  corners and is not a scroll container.
- `fieldset[schema]` is `width: fit-content`. Option rows were as wide as their
  labels and the selected fill stopped short of the panel edge.
- The navbar is sticky and 56px high. A panel with `top: 16px` sticks under it
  and loses its first 40px.

**What to change for your task.** The caption list (`source`, `meta`, `id`)
names the `instance_display` fields that should read as a quiet line instead of
a heading-sized one; replace it with yours. Everything else follows the config.
A task whose items are always short can drop the `@media` and sticky lines and
keep one column.

**What it does not cover.** I ran it on `radio`, `multiselect`, `likert` and
`text`. Types that draw their own widget (`slider`, `span`'s label picker,
`image_annotation`, `pairwise`, `ranking`) fall back to Potato's styling inside
the panel and I did not restyle them; the span label picker is shown in the
gallery below.

## Gallery

Each of these is one block to append to the starter, so they stack: a page can
carry the starter, the banner and the required cue at once. None needs a
`task_layout`. Where one needs a line of config, the block says so. Each was
rendered in light and dark at 1280px, and at 390px where the layout changes.

### Required cue and error state

A required question shows the word "required" after its legend until it is
answered. If Next is refused, Potato puts `required-unfilled` on the question
and the stylesheet tints it and adds "Answer required" in `--destructive-text`.
The error banner above Next takes the same tokens.

```css
/* Required questions: a quiet cue while unanswered, a clear state after a refused Next. */
#annotation-forms .annotation-form:has([validation="required"]):not(:has(:checked)) legend::after {
  content: "required"; margin-left: var(--space-sm);
  font-size: var(--text-xs); font-weight: 400; color: var(--muted-foreground);
}
/* Potato adds .required-unfilled to each unanswered required form when Next is refused.
   Negative margin plus equal padding grows the box without moving the content. */
#annotation-forms .annotation_schema > .annotation-form.required-unfilled {
  width: calc(100% + 2 * var(--space-md)); margin: 0 calc(-1 * var(--space-md)); padding: var(--space-md);
  border: 1px solid var(--destructive-text); border-radius: var(--radius);
  background: var(--destructive-tint);
}
#annotation-forms .annotation-form.required-unfilled:has([validation="required"]) legend::after {
  content: "Answer required"; margin-left: var(--space-sm);
  font-size: var(--text-sm); font-weight: 600; color: var(--destructive-text);
}
.required-fields-error {
  display: none; align-items: center; gap: var(--space-sm);
  margin: var(--space-md) 0 0; padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--destructive-text); border-radius: var(--radius);
  background: var(--destructive-tint); color: var(--destructive-text);
  font-size: var(--text-dense);
}
.required-fields-error[style*="block"] { display: flex !important; }
```

The cue is generated content, so Chromium includes it in the group's accessible
name ("Overall sentiment required"). It hides once an option is checked, which
means a required text box, where `:checked` never matches, shows it permanently.
It is a cue, not a validator: the server still refuses Next on the config's
`required`. Measured: the cue is 4.83 and 6.91 on the card (light and dark);
"Answer required" and the banner text are 6.87 and 8.47 on `--destructive-tint`.

### Instructions banner

The banner starts open, at 108px of height. This version is a slim line with
no grey header. Measured with the review config: 108px open before, 75px open
and 40px closed after. Since 2.16 a closed banner stays closed on later items
(see Instruction panels below).

```css
/* Instructions banner: one slim line when closed, text in the reading colour when open. */
.annotation-instructions-banner { margin-bottom: var(--space-md); background: none; }
.annotation-instructions-banner summary {
  padding: var(--space-sm) var(--space-md); background: none; color: var(--foreground);
  font-size: var(--text-dense);
}
.annotation-instructions-banner summary:hover { background: var(--muted); }
.annotation-instructions-banner summary:focus-visible { outline: 3px solid var(--ring); outline-offset: -3px; }
.annotation-instructions-content { padding: 0 var(--space-md) var(--space-sm); font-size: var(--text-dense); }
.annotation-instructions-content p { margin: 0 0 var(--space-xs); }
```

### Metadata strip

Fields such as an id, a category and a date are context, not the item. This turns
them into small tags above the text, with the field label inside the tag. It
needs a `label` on each metadata field in `instance_display` and a
`layout.direction` of `vertical`; the CSS then lays the container out as a
wrapping row, so the tags sit on one line and the item keeps the full width.

```yaml
instance_display:
  layout: {direction: vertical, gap: "8px"}
  fields:
    - {key: id, type: text, label: ID}
    - {key: source, type: text, label: Category}
    - {key: date, type: text, label: Posted}
    - {key: text, type: text}
```

```css
/* Metadata strip: id, category, date as small tags above the item. Name your own
   fields in the first list; everything else keeps the full width. */
#main-content .instance-display-container {
  flex-direction: row; flex-wrap: wrap; align-items: center; column-gap: var(--space-sm) !important;
}
#main-content .instance-display-container > .display-field-resizable { flex: 1 0 100%; order: 1; }
#main-content .instance-display-container > .display-field-resizable:has(
  [data-field-key="id"], [data-field-key="source"], [data-field-key="date"], [data-field-key="rating"]) {
  flex: 0 0 auto; order: 0;
}
.instance-area .display-field:is([data-field-key="id"], [data-field-key="source"], [data-field-key="date"], [data-field-key="rating"]) {
  display: flex; align-items: baseline; gap: var(--space-xs);
  padding: 0.125rem 0.625rem; border: 1px solid var(--border); border-radius: 999px;
}
.instance-area .display-field:is([data-field-key="id"], [data-field-key="source"], [data-field-key="date"], [data-field-key="rating"]) .display-field-label { margin: 0; font-size: var(--text-sm); }
.instance-area .display-field:is([data-field-key="id"], [data-field-key="source"], [data-field-key="date"], [data-field-key="rating"]) .text-display-content {
  font-size: var(--text-sm); line-height: 1.4; font-weight: 600; color: var(--text-color);
}
```

At 390px the tags wrap to a second line and the item stays below them. The
value is `--text-color` (10.31 and 11.99 on the card) and the label
`--muted-foreground` (4.83 and 6.91). The tag edge is `--border`, 1.27 and 1.7,
which is fine for decoration and would not be for a control.

### Span highlights

Potato draws a span as an overlay with its own label chip and a delete button,
colouring each from the label's colour. The stock chip is black with white text
and a red button. This keeps the label's own colour as a tint and makes the chip
and button readable in both themes, and gives the text enough line height that a
chip does not sit on the line above.

```css
/* Span highlights: roomier lines so the label above a highlight does not sit on the
   previous line, and a label chip tinted from the label's own colour. */
.span-target-text { line-height: 2.2 !important; padding-top: var(--space-md) !important; }
.span-overlay-pure .span-label {
  background: color-mix(in srgb, var(--span-colour) 16%, var(--card)) !important;
  color: var(--foreground) !important;
  border: 1px solid var(--span-colour);
  font-size: var(--text-xs) !important;
}
.span-overlay-pure .span-delete-btn { background: var(--muted) !important; color: var(--foreground) !important; border: 1px solid var(--muted-foreground) !important; }
```

`--span-colour` is set by Potato on each chip, from the label's colour. The
fill and edge on the text are inline styles written by `span-core.js` (a 20%
tint and an 80% edge), so I left them alone: the page text under the three fills
Potato gave my three labels measured 15.1 to 15.5 in the light theme and 13.6 to
14.1 in the dark. The chip text is 16.72 and 15.2, the delete button's × 18.1 and
14.27. The test makes a span with the mouse, reads the chip's computed style and
confirms the span reaches `user_state.json`.

### Dialogue as chat turns

For an `instance_display` field of `type: dialogue`: the first speaker on the
left in a grey bubble, the second on the right in the accent tint, the name above
each turn. Speakers beyond the second share the first speaker's side; tell them
apart by name. Only styling changes, so the text in the DOM, which span offsets
are measured against, is as before.

```css
/* Dialogue as chat turns: the first speaker on the left, the second on the right,
   the name above each turn. Only styling; the text in the DOM is unchanged, so
   span offsets are not affected. */
#main-content .display-type-dialogue .dialogue-display-content {
  display: flex; flex-direction: column; gap: var(--space-sm); max-width: 66ch;
}
#main-content .display-type-dialogue .dialogue-turn {
  max-width: 85%; margin: 0; padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--border); border-radius: var(--radius) var(--radius) var(--radius) 2px;
  background: var(--muted); font-size: var(--text-md); line-height: 1.6;
}
#main-content .display-type-dialogue .dialogue-turn[data-speaker-index="1"] {
  align-self: flex-end; border-radius: var(--radius) var(--radius) 2px var(--radius);
  background: var(--primary-tint);
}
#main-content .display-type-dialogue .dialogue-speaker {
  display: block; margin: 0 0 var(--space-xs);
  font-size: var(--text-sm); font-weight: 600; color: var(--text-color);
}
```

Name and text on the grey bubble measure 9.38 and 10.08, on the tinted one 8.86
and 10.02. Potato's own dark-theme rules for a turn
(`:root[data-theme="dark"] .dialogue-turn.turn-even`) outrank a plain class
selector, so these rules start at `#main-content` to beat them.

### Long documents

When the item is several screens long, the answer panel already stays in view.
This adds a sticky title under the navbar, so the reader knows which document
they are in, and a little more leading. It needs a field with the key `title`.

```css
/* Long document: the title stays under the navbar while the body scrolls. */
#main-content .instance-display-container > .display-field-resizable:has([data-field-key="title"]) {
  position: sticky !important; top: 56px; z-index: 2;
  padding: var(--space-sm) 0; background: var(--card); border-bottom: 1px solid var(--border);
}
.instance-area [data-field-key="title"] .text-display-content {
  font-size: var(--text-base); font-weight: 600; line-height: 1.4; color: var(--foreground);
}
.instance-area [data-field-key="text"] .text-display-content { line-height: 1.75; text-wrap: pretty; }
```

`!important` on `position` is needed because the wrapper carries
`style="position: relative"`. After scrolling 900px into a long item the title
sat at y=56 and the panel at y=72. I did not add a reading
progress bar; the scroll-driven animation that would draw one is not in every
browser.

### Image items

The stock image is 812px wide and about 540px tall on the 1280px page, and pushes
the answers below the fold. With the starter the picture sits beside the panel;
this block caps its height to the window and sets it on a neutral mat. The
`<img>` carries an inline `max-width`, hence `!important`.

```css
/* Image items: the whole picture fits the window beside the answer panel, on a
   neutral mat. The inline max-width on the <img> needs !important to override. */
.instance-area .image-zoom-container {
  display: flex; justify-content: center; padding: var(--space-sm);
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--muted);
}
.instance-area .display-image {
  max-width: 100% !important; max-height: calc(100vh - 56px - 6rem); width: auto; height: auto;
  border-radius: calc(var(--radius) - 2px);
}
```

I ran it on `type: image` with `zoomable: true`. The zoom buttons are Potato's
and sit inside the mat. `image_annotation`, which draws on the picture, is a
different widget and is not covered.

### A "Saved" confirmation

Potato dispatches a `potato:annotations-saved` event on `document` after
`/updateinstance` accepts a save. The autosave fires it 500ms after a click or
keypress and 800ms after typing stops. A short script in `custom_footer_html`
turns it into a pill in the bottom corner. The pill appears when the server
accepted the save, not at the key press. A refused save, which Potato reports in its own banner, does not fire it.

```yaml
custom_footer_html: |
  <div class="ux-saved" role="status" aria-live="polite"></div>
  <script>
    (function () {
      var el = document.querySelector('.ux-saved'), timer;
      document.addEventListener('potato:annotations-saved', function () {
        el.textContent = 'Saved';
        clearTimeout(timer);
        timer = setTimeout(function () { el.textContent = ''; }, 2000);
      });
    })();
  </script>
```

```css
/* Saved: a small confirmation, written by the footer script when Potato reports a
   save. Empty it is visually hidden but stays in the page, so a screen reader that
   already knows the live region announces the text when it arrives. */
.ux-saved {
  position: fixed; left: var(--space-md); bottom: var(--space-md); z-index: 1040;
  padding: var(--space-xs) var(--space-md); border: 1px solid var(--border); border-radius: 999px;
  background: var(--card); color: var(--foreground); font-size: var(--text-sm);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
}
.ux-saved::before { content: "\2713\00a0"; content: "\2713\00a0" / ""; }
.ux-saved:empty {
  position: absolute; width: 1px; height: 1px; padding: 0; border: 0; overflow: hidden; clip: rect(0 0 0 0);
}
.ux-saved:empty::before { content: none; }
```

Pressing Next reloads the page, so the pill from the last autosave is gone by
then; it confirms the answers saved while the annotator is still on the item.
In the run, one press of `1` produced one event, the pill read "Saved" at 1.5s
and was empty again at 4s. Its text is 19.9 and 16.97 on the card. I did not
listen to the live region with a screen reader.

### Left out

**A shortcut cheat sheet.** Every option already carries its key as a badge, and a
separate list would repeat them. A page that builds the list from the
`data-key` attributes could not go stale, but it would need a script inside a
panel Potato rewrites, and I did not run one.

**Per-label colours on categories.** See principle 4 above.

## Wiring custom markup so the answers save

Do not write the markup from scratch. Boot the task once with the stock page,
copy `layouts/task_layout.html` (inside `task_dir`) to a new name, point
`task_layout` at the copy, and edit the copy. Two reasons for the copy: the
generated file is rewritten when the config hash changes, and the generator's
output is the only reliable list of the attributes the page's JavaScript reads.

What the page reads, from `annotation.js` and from the generated markup:

| Where | Attribute | Why |
|---|---|---|
| each question | `<form class="annotation-form ..." data-schema-name="NAME" id="NAME" data-annotation-id="N" data-annotation-type="TYPE">` | Required-field checks, the error highlight and the lookup of which scheme an input belongs to all start from `.annotation-form` |
| each input | `class="NAME annotation-input"` | Every generated input carries both classes; keep them |
| each input | `schema="NAME"` and `label_name="LABEL"` | The change handler reads these two attributes to decide the key the answer is stored under |
| a radio or likert input | `name="NAME"`, `selection_constraint="single"`, `onclick="onlyOne(this);registerAnnotation(this);"` | |
| a checkbox | `name="NAME:::LABEL"`, `onclick="whetherNone(this);registerAnnotation(this)"` | |
| a textarea | `name="NAME:::text_box"`, `label_name="text_box"`, no handler | Saved on input |
| a required question | `validation="required"` on every input of it | The client check reads this attribute |
| a shortcut | `data-key="1"` on the input | Shortcuts match this attribute on any radio or checkbox on the page |
| the question's name in errors | the text of its `legend` | The red banner prints it, so keep hints out of the legend |

**What I ran.** The same keystrokes (`1`, `4`, `8`, click a likert point, type a
note, press Next) on the stock page and on the custom one produced identical
entries in `user_state.json` for the item, five of them, down to the
`{"schema", "name"}` keys. Going back to the item restored every control. The
required check on the custom page blocked Next, outlined the question, and
printed "Please answer the required question: Overall sentiment".

**A missing piece fails quietly.** I removed `validation="required"` from the
inputs of a required question with the server running. Next still did nothing,
because the server refuses it (the log says "Blocking navigation: Required
annotation(s) not completed"), but the page showed no banner and no outline. The
annotator sees a dead button. A missing `data-key` leaves that shortcut dead
with no message, which I read in the source and did not run.

**Keep the config in step with the file.** The file wins on the page, but
`key_value`, `sequential_key_binding` and `required` still drive `potato
preview`, the startup key-conflict warning and the server-side check. Change one
and change the other.

**Hand-write only the four simple types.** I verified `radio`, `likert`,
`multiselect` and `text`. Types that build a widget in JavaScript (`slider`,
`span`, `image_annotation`, `pairwise`, and the rest) read many more
attributes than these, and I have not hand-written any of them. For those, keep
the generated markup and restyle with `base_css`.

**Hide the real input, do not remove it.** The chips in the example use a
visually hidden input (`position: absolute; width: 1px; clip: rect(0 0 0 0)`)
with the styled box as its next sibling. `display: none` or `hidden` would take
the input out of the Tab order and out of the accessibility tree, and the
shortcuts and screen readers would lose it with the mouse-only look.

## Motifs for a hand-written layout

Each of these is in the worked example below, with the exact CSS and markup. They
need a `task_layout`; the starter and gallery above cover the same ground without one
where Potato's own markup allows it.

**The item card.** One bordered box holding the item at reading measure, with
the source or id as a muted caption above it rather than a second box. Declare
the caption as an `instance_display` field and strip its border in `base_css`.

**The answer panel.** For anything longer than about twelve lines, put the item
on the left and the answers in a 24rem column on the right, `position: sticky`
so they stay in view while a long item scrolls. For short items keep one column.
Below 900px the grid drops to one column; at 390px wide the page did not scroll
sideways (`scrollWidth` 390).

**Label chips with keyboard badges.** A chip is a `label` wrapping a hidden
input and a visible box. The badge is a `kbd` showing the key, marked
`aria-hidden` so the accessible name stays "Positive" and not "Positive 1", with
`aria-keyshortcuts` on the input telling assistive technology the key
instead. Selected state is a tint, a heavier edge and a check mark. The check is
generated content with an empty text alternative, `content: "\2713" / ""`, which
kept it out of the accessible name in Chromium. A 44px-high chip is wide enough
for the label and the badge; in a 24rem panel three chips fit a row.

**A short scale.** Likert points as 44px squares, numbers inside, the end labels
in the hint line ("1 guessing, 5 certain") instead of floating either side.
Scales are one of the places a dot-and-track look takes more room than it earns.

**Progress.** The navbar already shows "Progress 2/4". A thin bar repeating it
inside the form costs 4px and gives the annotator a sense of pace without
looking up. It reads `#progress-counter` and has to survive navigation: a
script inside the layout file ran correctly after Next and Previous, and the
bar moved from 0 to 25 to 50 percent as items were finished.

**Instruction panels.** `annotation_instructions` accepts markdown (a block of
`**bold**` renders) or HTML. The banner it makes starts open. In 2.16.2, once
closed it stays closed: I closed it, answered and pressed Next, and it was
still closed, including after a reload. Potato keeps the choice in the
tab's `sessionStorage` under `potato.instructionsClosed.<id>`, and a fresh
browser opened it again. Use it for two lines (what the annotator is judging,
what to do with a key), and put anything longer in a `details` element inside
the layout file, closed by default.

**Guide and rubric drawers.** A `details` with a `dl` of label, rule and one
example per label, closed, at the foot of the answer panel. Keep it where the
hand already is. Examples belong beside the rule they illustrate, not in a
separate page: `writing-guidelines.md` covers what goes in them.

**A comparison layout.** Two candidates as twin cards, a letter on each, the
choice directly under them. This needs no `task_layout` at all:

```yaml
instance_display:
  resizable: false
  layout: {direction: horizontal, gap: "16px"}
  fields:
    - {key: a, type: text, label: "Summary A"}
    - {key: b, type: text, label: "Summary B"}
annotation_schemes:
  - annotation_type: radio
    name: better
    description: Which summary is the better one-sentence summary of the review?
    labels:
      - {name: A, key_value: "a"}
      - {name: B, key_value: "b"}
      - {name: Tie, key_value: "t"}
    horizontal: true
```

```css
/* base_css: equal columns, same type in both cards */
.display-field-resizable { flex: 1 1 0; min-width: 0; }
.instance-area .display-field .text-display-content {
  font-size: var(--text-lg); line-height: 1.6; max-width: 60ch;
}
```

On a 1280px window this gave two 423px cards, and with one summary three times
the length of the other both cards still came out 423x200: the shorter card
stretches to match. Pressing `b` selected B. Letters as keys, matching the
letters on the cards, mean there is nothing to translate between what the
annotator reads and what they press. Randomise which candidate is A in the data,
not in the interface.

## The worked example

A review-sentiment task. Four files in one directory: the config, the data, the
stylesheet and the layout. The data file needs `id`, `text` and `source` on each
line.

```yaml
# yaml-language-server: $schema=https://potatoannotator.readthedocs.io/en/latest/schemas/potato-config.schema.json
annotation_task_name: Review sentiment
task_dir: .
site_dir: default
base_css: static/custom.css
task_layout: layouts/custom_task_layout.html
output_annotation_dir: output/
export_annotation_format: jsonl
data_files: [data/items.jsonl]
item_properties: {id_key: id, text_key: text}
user_config: {allow_all_users: true, users: []}
annotation_instructions: |
  Label how the **writer** feels about the product, not how you feel about the review.
  Press a number to answer, Right arrow for the next item.
instance_display:
  resizable: false
  layout: {direction: vertical, gap: "8px"}
  fields:
    - {key: source, type: text}
    - {key: text, type: text}
annotation_schemes:
  - annotation_type: radio
    name: sentiment
    description: Overall sentiment of the review
    required: true
    labels:
      - {name: positive, key_value: "1"}
      - {name: mixed, key_value: "2"}
      - {name: negative, key_value: "3"}
  - annotation_type: multiselect
    name: aspects
    description: Which aspects does it mention?
    labels: [battery, screen, shipping]
    sequential_key_binding: true
  - annotation_type: likert
    name: confidence
    description: How confident are you?
    size: 5
    min_label: Guessing
    max_label: Certain
  - annotation_type: text
    name: notes
    description: Notes (optional)
    textarea: {"on": true, rows: 3}
    required: false
```

`static/custom.css`, which is `base_css`:

```css
/* base_css: one stylesheet, every colour a Potato token, so light and dark both work. */

/* Item card: reading width, generous leading, source as a quiet caption. */
.instance-area .text-display-content {
  font-size: var(--text-lg);
  line-height: 1.65;
  max-width: 66ch;
}
.instance-area .display-field[data-field-key="source"] { border: 0; padding: 0; background: none; }
.instance-area [data-field-key="source"] .text-display-content {
  font-size: var(--text-sm);
  line-height: 1.4;
  color: var(--muted-foreground);
}

/* Item on the left, answer panel on the right and sticky, so a long item
   scrolls while the answer buttons stay in view. */
body:has(#annotation-forms) .container-fluid { max-width: 1180px; }
/* Potato's script sets style="display: block" on #main-content once the item
   loads, and an inline style beats a stylesheet rule unless the rule is !important.
   The :not() keeps the loading state, which is display: none, hidden. */
#main-content:not([style*="none"]) {
  display: grid !important;
  grid-template-columns: minmax(0, 1fr) 24rem;
  column-gap: var(--space-xl);
  align-items: start;
}
#main-content > * { grid-column: 1 / -1; }
#main-content > .annotation-instructions-banner { grid-row: 1; }
#main-content > .instance-area { grid-column: 1; grid-row: 2; border-bottom: 0; }
/* sticky needs a scroll container that does not scroll: see the starter above. */
.shadcn-card { overflow: clip; }
.shadcn-card-content { overflow: visible; }
#main-content > #annotation-forms {
  grid-column: 2; grid-row: 2;
  position: sticky; top: calc(56px + var(--space-md));
}
@media (max-width: 900px) {
  #main-content:not([style*="none"]) { display: block !important; }
  #main-content > #annotation-forms { position: static; }
}

/* Answer panel */
/* Potato styles `#annotation-forms > .annotation_schema` as a wrapping row aligned
   to flex-start; an id selector beats a class, so repeat the id to take it back. */
#annotation-forms > .ux-form {
  display: flex; flex-direction: column; flex-wrap: nowrap; align-items: stretch;
  gap: var(--space-lg); width: 100%;
}
.ux-form .annotation-form { margin: 0; }
.ux-form fieldset { border: 0; padding: 0; margin: 0; min-width: 0; }
.ux-form legend {
  float: none; width: auto; padding: 0;
  margin-bottom: var(--space-sm);
  font-size: var(--text-dense); font-weight: 600; color: var(--foreground);
}
#annotation-forms small.ux-hint { display: block; margin: calc(-1 * var(--space-xs)) 0 var(--space-sm); font-size: var(--text-sm); color: var(--muted-foreground); }

/* Visually hidden, still focusable and still checked by the arrow keys. */
.ux-input {
  position: absolute; width: 1px; height: 1px; margin: -1px;
  overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap;
}
.ux-chips { display: flex; flex-wrap: wrap; gap: var(--space-sm); }
/* Potato pads labels and gives them a negative left margin inside
   `.annotation-form fieldset`; the id in the selector is what outranks it. */
#annotation-forms .ux-chip, #annotation-forms .ux-step {
  position: relative; display: block; cursor: pointer; margin: 0; padding: 0;
}
.ux-chip-body, .ux-step-body {
  display: inline-flex; align-items: center; gap: var(--space-sm);
  min-height: 2.75rem; padding: 0 0.875rem;
  border: 1px solid var(--muted-foreground); border-radius: var(--radius);
  background: var(--card);
  font-size: var(--text-base);
  transition: background-color .12s, border-color .12s;
}
.ux-chip:hover .ux-chip-body, .ux-step:hover .ux-step-body { background: var(--muted); }
.ux-chip-body kbd {
  font: var(--text-xs)/1 var(--font-mono);
  padding: 0.2rem 0.35rem; border: 1px solid var(--border); border-radius: 0.25rem;
  color: var(--text-color); background: var(--muted);
}

/* Selected: fill, heavier edge and a check mark, so colour is never the only cue. */
.ux-input:checked + .ux-chip-body,
.ux-input:checked + .ux-step-body {
  background: var(--primary-tint); border-color: var(--primary);
  box-shadow: inset 0 0 0 1px var(--primary); font-weight: 600;
}
/* The second content value is the text alternative: empty, so a screen reader does not read the check mark. */
.ux-input:checked + .ux-chip-body .ux-chip-text::before { content: "\2713\00a0"; content: "\2713\00a0" / ""; }
.tone-pos .ux-input:checked + .ux-chip-body { background: var(--success-tint); border-color: var(--success-text); box-shadow: inset 0 0 0 1px var(--success-text); }
.tone-mix .ux-input:checked + .ux-chip-body { background: var(--warning-tint); border-color: var(--warning-text); box-shadow: inset 0 0 0 1px var(--warning-text); }
.tone-neg .ux-input:checked + .ux-chip-body { background: var(--destructive-tint); border-color: var(--destructive-text); box-shadow: inset 0 0 0 1px var(--destructive-text); }

.ux-input:focus-visible + .ux-chip-body,
.ux-input:focus-visible + .ux-step-body,
.ux-text:focus-visible,
.ux-guide summary:focus-visible { outline: 3px solid var(--ring); outline-offset: 2px; }

.ux-scale { display: flex; gap: var(--space-xs); }
.ux-step-body { justify-content: center; min-width: 2.75rem; padding: 0; }

.ux-text {
  width: 100%; padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--muted-foreground); border-radius: var(--radius);
  background: var(--card); color: var(--foreground); font: inherit; resize: vertical;
}

.ux-guide { border-top: 1px solid var(--border); padding-top: var(--space-md); font-size: var(--text-dense); }
.ux-guide summary { cursor: pointer; font-weight: 600; border-radius: 0.25rem; }
.ux-guide dt { font-weight: 600; margin-top: var(--space-sm); }
.ux-guide dd { margin: 0; color: var(--muted-foreground); }


/* Progress: a thin bar fed from the navbar's own counter by the script in the layout file. */
.ux-progress { height: 4px; border-radius: 2px; background: var(--muted); overflow: hidden; }
.ux-progress > span { display: block; height: 100%; width: var(--ux-done, 0%); background: var(--primary); transition: width .12s; }
```

`layouts/custom_task_layout.html`, which is `task_layout`. It repeats one
pattern per label; to add a label, copy a `label` block, change `id`, `value`,
`label_name` and `data-key`, and update the config to match:

```html
<div class="annotation_schema ux-form">

  <div class="ux-progress" role="progressbar" aria-label="Items finished" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>

  <form id="sentiment" class="annotation-form radio" action="javascript:void(0)"
        data-annotation-id="0" data-annotation-type="radio" data-schema-name="sentiment">
    <fieldset schema="sentiment">
      <legend>Overall sentiment</legend>
      <small class="ux-hint">pick one</small>
      <div class="ux-chips">
        <label class="ux-chip tone-pos">
          <input class="sentiment annotation-input ux-input" type="radio"
                 id="sentiment_positive_radio" name="sentiment" value="positive"
                 selection_constraint="single" schema="sentiment" label_name="positive"
                 onclick="onlyOne(this);registerAnnotation(this);" validation="required" data-key="1" aria-keyshortcuts="1">
          <span class="ux-chip-body"><span class="ux-chip-text">Positive</span><kbd aria-hidden="true">1</kbd></span>
        </label>
        <label class="ux-chip tone-mix">
          <input class="sentiment annotation-input ux-input" type="radio"
                 id="sentiment_mixed_radio" name="sentiment" value="mixed"
                 selection_constraint="single" schema="sentiment" label_name="mixed"
                 onclick="onlyOne(this);registerAnnotation(this);" validation="required" data-key="2" aria-keyshortcuts="2">
          <span class="ux-chip-body"><span class="ux-chip-text">Mixed</span><kbd aria-hidden="true">2</kbd></span>
        </label>
        <label class="ux-chip tone-neg">
          <input class="sentiment annotation-input ux-input" type="radio"
                 id="sentiment_negative_radio" name="sentiment" value="negative"
                 selection_constraint="single" schema="sentiment" label_name="negative"
                 onclick="onlyOne(this);registerAnnotation(this);" validation="required" data-key="3" aria-keyshortcuts="3">
          <span class="ux-chip-body"><span class="ux-chip-text">Negative</span><kbd aria-hidden="true">3</kbd></span>
        </label>
      </div>
    </fieldset>
  </form>

  <form id="aspects" class="annotation-form multiselect" action="javascript:void(0)"
        data-annotation-id="1" data-annotation-type="multiselect" data-schema-name="aspects">
    <fieldset schema="aspects">
      <legend>Aspects mentioned</legend>
      <small class="ux-hint">any that apply</small>
      <div class="ux-chips">
        <label class="ux-chip">
          <input class="aspects annotation-input ux-input" type="checkbox"
                 id="aspects_battery_checkbox" name="aspects:::battery" value="battery"
                 label_name="battery" schema="aspects"
                 onclick="whetherNone(this);registerAnnotation(this)" validation="" data-key="4" aria-keyshortcuts="4">
          <span class="ux-chip-body"><span class="ux-chip-text">Battery</span><kbd aria-hidden="true">4</kbd></span>
        </label>
        <label class="ux-chip">
          <input class="aspects annotation-input ux-input" type="checkbox"
                 id="aspects_screen_checkbox" name="aspects:::screen" value="screen"
                 label_name="screen" schema="aspects"
                 onclick="whetherNone(this);registerAnnotation(this)" validation="" data-key="5" aria-keyshortcuts="5">
          <span class="ux-chip-body"><span class="ux-chip-text">Screen</span><kbd aria-hidden="true">5</kbd></span>
        </label>
        <label class="ux-chip">
          <input class="aspects annotation-input ux-input" type="checkbox"
                 id="aspects_shipping_checkbox" name="aspects:::shipping" value="shipping"
                 label_name="shipping" schema="aspects"
                 onclick="whetherNone(this);registerAnnotation(this)" validation="" data-key="6" aria-keyshortcuts="6">
          <span class="ux-chip-body"><span class="ux-chip-text">Shipping</span><kbd aria-hidden="true">6</kbd></span>
        </label>
      </div>
    </fieldset>
  </form>

  <form id="confidence" class="annotation-form likert" action="javascript:void(0)"
        data-annotation-id="2" data-annotation-type="likert" data-schema-name="confidence">
    <fieldset schema="confidence">
      <legend>Confidence</legend>
      <small class="ux-hint">1 guessing, 5 certain</small>
      <div class="ux-scale">
        <label class="ux-step"><input class="confidence annotation-input ux-input" type="radio"
               id="confidence_1_radio" name="confidence" value="1" schema="confidence" label_name="1"
               selection_constraint="single" validation=""
               onclick="onlyOne(this);registerAnnotation(this);"><span class="ux-step-body">1</span></label>
        <label class="ux-step"><input class="confidence annotation-input ux-input" type="radio"
               id="confidence_2_radio" name="confidence" value="2" schema="confidence" label_name="2"
               selection_constraint="single" validation=""
               onclick="onlyOne(this);registerAnnotation(this);"><span class="ux-step-body">2</span></label>
        <label class="ux-step"><input class="confidence annotation-input ux-input" type="radio"
               id="confidence_3_radio" name="confidence" value="3" schema="confidence" label_name="3"
               selection_constraint="single" validation=""
               onclick="onlyOne(this);registerAnnotation(this);"><span class="ux-step-body">3</span></label>
        <label class="ux-step"><input class="confidence annotation-input ux-input" type="radio"
               id="confidence_4_radio" name="confidence" value="4" schema="confidence" label_name="4"
               selection_constraint="single" validation=""
               onclick="onlyOne(this);registerAnnotation(this);"><span class="ux-step-body">4</span></label>
        <label class="ux-step"><input class="confidence annotation-input ux-input" type="radio"
               id="confidence_5_radio" name="confidence" value="5" schema="confidence" label_name="5"
               selection_constraint="single" validation=""
               onclick="onlyOne(this);registerAnnotation(this);"><span class="ux-step-body">5</span></label>
      </div>
    </fieldset>
  </form>

  <form id="notes" class="annotation-form textbox" action="javascript:void(0)"
        data-annotation-id="3" data-annotation-type="text" data-schema-name="notes">
    <fieldset schema_name="notes">
      <legend>Notes</legend>
      <small class="ux-hint">optional</small>
      <textarea class="notes annotation-input ux-text" id="notes_text_box_text"
                name="notes:::text_box" validation="" schema="notes" label_name="text_box"
                rows="3" aria-label="Notes (optional)"></textarea>
    </fieldset>
  </form>

  <details class="ux-guide">
    <summary>Guide: what the labels mean</summary>
    <dl>
      <dt>Positive</dt><dd>The writer would recommend it. <em>"Setup took five minutes."</em></dd>
      <dt>Mixed</dt><dd>Praise and a complaint of similar weight. <em>"Great screen, awful battery."</em></dd>
      <dt>Negative</dt><dd>The writer would not recommend it. <em>"Nobody answered my emails."</em></dd>
    </dl>
  </details>
</div>
<script>
  /* The navbar writes "finished/total" into #progress-counter; mirror it as a bar. */
  (function () {
    var counter = document.getElementById('progress-counter');
    var bar = document.querySelector('.ux-progress');
    if (!counter || !bar) return;
    function paint() {
      var m = counter.textContent.match(/(\d+)\s*\/\s*(\d+)/);
      if (!m || +m[2] === 0) return;
      var pct = Math.round(100 * m[1] / m[2]);
      bar.style.setProperty('--ux-done', pct + '%');
      bar.setAttribute('aria-valuenow', pct);
    }
    paint();
    new MutationObserver(paint).observe(counter, {childList: true, characterData: true, subtree: true});
  })();
</script>
```

The aspects chips have `data-key` 4 to 6 because `sequential_key_binding`
numbers them after the three explicit keys; I copied those values out of the
generated file rather than choosing them.

## Accessibility

What I measured on the example, with the method in the next section.

**Contrast, light and dark.** Item text 19.9 and 17.0. Quiet text on the card
(source caption, hint, guide definitions) 4.83 and 6.91. Chip text 10.3 and
12.0. The `kbd` badge 9.4 and 14.3 once its colour was `--text-color`; with
`--muted-foreground` on `--muted` it was 4.4, under the 4.5 line, and I only
found that by measuring. Selected tones 9.0 to 10.9. Focus ring (`--ring`)
against the card 5.39 and 4.86, thicker than the 3:1 WCAG asks. Two of those
were wrong on my first pass (the light-theme chip edge, the badge), so measure
yours.

**Focus.** `:focus-visible` on the hidden input styles its sibling box with a
3px outline in `--ring`, offset 2px, and it showed in the screenshot taken after
Tab and Shift+Tab. Do not remove the outline on the stock controls and do not
rely on the selected style to double as the focus style: a focused chip that is
not selected and a selected chip that is not focused must look different.

**Keyboard-only.** Number keys select from anywhere on the page, without
focus, because Potato matches `data-key` on keyup. They are ignored while a
text field has focus: I typed `123` into the notes box and no sentiment
was selected, and after clicking out, `2` selected Mixed. Tab order on the stock and the custom page was the same:
six navbar stops (jump back, jump forward, the item number box, Go, the theme
toggle, Logout) and then the form, one stop per radio group and one per
checkbox. In 2.16.2 the first Tab stop is a "Skip to task" link to
`#task_layout`; Enter on it and then Tab landed on the instructions banner's
summary, past the navbar. Inside a radio group, Up and Down move the selection,
and so do Left and Right: with a radio focused, Right moved the selection to
the next option and the item stayed at #1. With nothing focused, Right still
goes to the next item. Space toggles a focused checkbox. If your annotators
use the keyboard without number keys, say so in the instructions.

**Reduced motion.** Potato's stylesheet carries a `prefers-reduced-motion`
rule that sets every transition and animation to 0.01ms with `!important`.
Under emulated reduce, the chip transition computed to `1e-05s`. Your
`transition` declarations are covered without a rule of your own. JavaScript
animation and `scroll-behavior` are not.

**Names a screen reader gets.** From Playwright's accessibility tree: each
question is a `group` named by its legend, each chip a `radio` or `checkbox`
named "Positive", "Battery" and so on, the textarea a `textbox` named "Notes
(optional)", the bar a `progressbar` named "Items finished". Before I hid the
badge and the check mark the names read "✓ Positive 1". This is the tree, not
speech from a screen reader.

**Zoom and width.** At 390px the grid falls to one column and nothing scrolls
sideways. Sizes are `rem`, so browser text scaling carries through.

## Polish checklist

Run it on the rendered page, once per theme.

1. The item is the first thing the eye lands on. Squint at the screenshot.
2. Item text is at most about 66 characters wide, 19px, line height 1.6 or more.
3. The answer panel starts at the same y on three different items and does not
   change height between them.
4. The item and every question fit in two screens at 1280x900.
5. Every control is 44px high with 8px between neighbours, and the whole box is
   the target.
6. Every control's edge is 3:1 against its background, text is 4.5:1 (7:1 for
   anything read all day), measured, in light and dark.
7. Tab through the page. Every stop shows a focus ring that is not the selected
   style.
8. Press every number key. Each fires once and does what its badge says.
9. Required questions block Next, show an outline, and name the question
   without a hint tacked on.
10. Colour is never the only cue: turn the page to greyscale and read it.
11. No animation runs on item change; transitions are 150ms or less.
12. The page at 390px wide has no sideways scroll.
13. Go back to a finished item. Every control shows what was saved.
14. Read `user_state.json` after answering. The keys match the stock page's.
15. `check_ui.py` reports nothing, and the walk in `walk_task.py` still saves.

## Checking it

```bash
python <skill-dir>/scripts/check_ui.py --url http://localhost:8000 \
    --config config.yaml --shots ui/
```

It sees the custom page as it does any other: it found the four schemes by their
`.annotation-form` wrappers and reported nothing on the example. A page it cannot
detect a scheme on has lost `data-schema-name`.

To look at the dark theme without the toggle, in Playwright:

```python
page.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
```

To measure a text contrast ratio, composite the element's colour over its
effective background and compare luminance. This is the function I used:

```js
// page.evaluate(JS, "selector") -> ratio, or null if nothing matches
(sel) => {
  const parse = c => { const m = c.match(/[\d.]+/g).map(Number);
    return {r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1}; };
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
  const el = document.querySelector(sel); if (!el) return null;
  const bg = bgOf(el), fg = over(parse(getComputedStyle(el).color), bg);
  const [hi, lo] = [lum(fg), lum(bg)].sort((x, y) => y - x);
  return +(((hi + 0.05) / (lo + 0.05)).toFixed(2));
}
```

Measure the element that holds the text, not its wrapper, and put the control
in the state you care about first (press the key that selects it). For a
selected chip that means `.ux-chip-text`, not `.ux-chip`.

The accessibility tree for a region:

```python
print(page.locator("#annotation-forms").aria_snapshot())
```

## Not verified

- **Other browsers.** Everything ran in Chromium. `:has()` (used to widen the
  container), `clip`, `content: ... / ""` and `:focus-visible` are supported in
  current Firefox and Safari, and I did not run either. The check mark's empty
  text alternative is the one I would test first: a browser that ignores the
  second value reads the glyph aloud.
- **A real screen reader.** I read the accessibility tree, not VoiceOver or NVDA
  output.
- **Forced colours mode.** Selected state is a fill and an inset ring; both
  vanish under `forced-colors: active`. I did not add or test a fallback.
- **Touch.** Target sizes are right on paper; nothing was driven by touch.
- **The starter beside other features.** The grid places the banner, the item
  and the panel by row. Pages that add their own blocks inside `#main-content`
  (AI help, a triage flag, prior answers, a second item area) were not run with
  it, and auto-placed blocks may land in an odd row.
- **The starter on other schema types.** I ran `radio`, `multiselect`, `likert`
  and `text`, and the span label picker. `slider`, `ranking`, `pairwise`,
  `multirate` and the rest take the panel's width and Potato's own styling.
- **`color-mix()`, `:is()`, `:has()` with a selector list, `overflow: clip` and
  `text-wrap: pretty`** in Firefox and Safari. The first four are in current
  versions of both; I did not run them. Without `overflow: clip` the panel does
  not stick and the page is otherwise intact.
- **Dialogue with more than two speakers, or with `indent_replies`.** The chat
  turns key on `data-speaker-index="1"`; a threaded display keeps its own
  indentation and I did not look at how the two combine.
- **The saved pill beside a slow server.** I ran it against a local one. A save
  that takes seconds would show the pill late, which is the truth, but I did not
  see it.
- **Types other than radio, likert, multiselect and text** hand-written into a
  layout file.
- **`custom_footer_html`** beyond reading where the template places it.
- **More than one annotator.** One user per run.
