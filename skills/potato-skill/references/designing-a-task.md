# Designing an annotation task

A config is the last step. Before writing one, seven things have to be decided,
and a researcher's description usually settles three or four of them. The rest
you either infer from context or ask about — see `asking-the-experimenter.md`
for which is which.

1. What one annotator sees at a time (the unit)
2. What they are being asked (the questions)
3. How they answer (the response format)
4. How many people answer each item
5. What order items arrive in
6. How you find out whether the answers are any good
7. What happens before and after the annotation itself

## 1. The unit

Whatever you put in one row of the data file is what one annotator judges at
once, and it is the hardest thing to change later. A comment, a sentence, a
whole thread, a document, an image, one agent trace.

Pick the smallest unit that still carries enough context to answer the
question. "Is this reply rude?" needs the message it replies to; if the unit
is a bare reply, annotators invent the missing context and disagree about
inventions rather than about rudeness.

Where the judgment is about a *part* of the unit, do not split the unit — use a
span scheme and let annotators mark the part. Splitting a paragraph into
sentences to ask "which sentence is the claim" throws away the reason a reader
could tell.

## 2. The questions

One scheme per judgment. Two judgments in one question ("is it rude and is it
sarcastic?") produce answers you cannot separate afterwards.

Order them the way a person would think: the gating question first, details
after. Use `display_logic` so follow-ups appear only when they apply — an
annotator who said "no anecdote" should not be looking at "highlight the
anecdote". See `building-the-ui.md`.

Keep the count low. Every extra question is paid for on every item.

## 3. The response format

This is the decision that most often gets made badly, because the natural
phrasing of a request rarely names a format.

| What they asked for | Type | Notes |
|---|---|---|
| yes/no, or pick one from a list | `radio` | Add `key_value` per label; it is the difference between 8 seconds an item and 3 |
| pick any that apply | `multiselect` | If they meant "pick one", it is `radio` — do not make them choose from checkboxes |
| rate 1–5, agree/disagree | `likert` | Give every point a label, not just the ends |
| how sure are they | `confidence` | Set `target_schema` to the scheme it qualifies, so the rating is attached to a specific judgment rather than floating |
| mark the part of the text that… | `span` | Works as-is on `text_key`. Only needs `span_target` once you define `instance_display`, to say which field is the anchor |
| which of these two is better | `pairwise` or `bws` | `pairwise` compares two things **on one item**, from the field named by `items_key`. `bws` does not — see below |
| put these in order | `ranking` | Expensive above ~7 items |
| free text, a reason, a correction | `text` / `text_edit` | `text_edit` when they are correcting something that already exists. **`text` is a one-line `<input>` by default** — set `multiline: true` for anything phrased "in a sentence". No agreement metric applies to either; plan to read them |
| a number, a proportion | `slider` / `number` / `constant_sum` | `constant_sum` when the parts must total something |
| link two marked spans to each other | `span_link` | `coreference` if the links are equivalence classes rather than directed relations |

**Both relational schemes hang off a `span` scheme**, named in `span_schema`, and
neither works until spans exist on the page. Mark the mentions first; the widgets
find them by click, so an item with no spans drawn gives you a panel whose buttons
are all disabled and nothing to say why.

`coreference` builds equivalence classes. Click a highlighted span, press *New
Chain*, then click further spans and *Add to Chain*; the chains round-trip
through the same `/api/links` endpoints `span_link` uses, so they survive
navigation. `span_link` builds directed pairs instead: a list of `link_types`,
each optionally narrowed by `allowed_source_labels` and `allowed_target_labels`,
and picking a type first puts the widget into link mode, which then prompts
"click a PERSON span / click a BODY span".

Pick by what the relation is. Coreference is symmetric and transitive, so chains
are the right primitive and `span_link` would make you record every pair.
"speaks for", "employed by" and the rest are neither, so `span_link` is right and
a chain would merge things that are not the same. If you do want chains out of
`span_link`, a symmetric `{name: SAME_AS, directed: false}` type gets the pairs
and the chains are their transitive closure, computed at export.

Verified against Potato 2.8.2 (`v2.8.2-9-g19ce0041`). Both were unwired until
then: the selection event the coreference manager waited for was never
dispatched, and chains never reached the server. On anything earlier, check that
clicking a span enables *New Chain* before you plan around it.

### Selection caps, partial rankings and per-item options

`multiselect` takes `max_selections: N`. On the page a tick past N is undone with
a message. Over `/updateinstance`, three labels against `max_selections: 2`
returned 400 with `Nothing was stored: 'topics' allows at most 2 selections, and
this save has 3.`, and two returned 200. `hierarchical_multiselect` takes the
same key and has the same server check from 2.15.0; I did not run that one.

`ranking` takes `top_k: N`, so the annotator orders only their top N and the
answer names only those N. `allow_ties: true` makes `=` a tie, written into the
order (`C,A=E`). The server checks every ranking save, with or without `top_k`,
and answers 400 and stores nothing for an unknown label, a repeated label, an
empty place, or more than `top_k` items:

| Saved order | Result |
|---|---|
| `Z,Y,X` | 400, `'pick' has no option 'Z', 'Y', 'X'` |
| `A,A` | 400, `the order for 'pick' ranks 'A' more than once` |
| `C,,A` | 400, `the order for 'pick' has an empty place in it` |
| `A,B,C,D` with `top_k: 3` | 400, `'pick' ranks your top 3, and this order ranks 4` |
| `C,A=E` with `top_k: 3` and `allow_ties: true` | 200, stored as `{"rank_order": "C,A=E"}` |

A partial order such as `C` is stored, because the page saves as the annotator
builds it. A script that posts ranking orders to `/submit_annotation` without a
label (`{"pick": "C,A,B"}`) now has the value filed under the label the page
saves a ranking under, and the stored answer read back as `{'pick':
{'rank_order': 'C,A,B'}}`. The 2.15.0 changelog says it was filed under the
free-text label before, where the ranking widget and the exporters did not read
it. The same bare order with an unknown label returned
400.

`bws` over a different set of options per item skips `bws_config`. Put the
options on the item and name the field with `options_field`; the item stays on
the page while the annotator picks the best and worst of its options.

```yaml
- annotation_type: bws
  name: quality
  description: Pick the best and the worst translation
  options_field: translations
  tuple_size: 4
```

Each row carries `"translations": [{"id": "sysA", "text": "..."}, ...]`, from 2
to `tuple_size` options. The page's options come back with those ids. With two
annotators and two paragraphs, options sharing an `id` were scored as one across
items: `POST /admin/api/bws_scoring/generate` returned `sysA` 1.0, `sysB` 0.0 and
`sysC` -1.0, one row per system. Saving the same option as best and worst
returned 400 (`the best and the worst option cannot be the same`), and so did a
best that is not one of the item's options (`best must be one of the item's
options (A, B, C), not 'D'`). `option_type: image` validates for image options;
I did not render it. `triad_test` items can likewise carry an image: a domain
item written `{name: dog, image: pic.png}` came back from `/api/instance_data`
with `image` as `/media/pic.png`, resolved through `media_directory`, and
`show_names: false` on the scheme hides the caption under each picture. The name
stays the identity the answer stores.

`slider`, `vas`, `confidence` and `soft_label` used to store nothing until the
handle was dragged, so an annotator who agreed with the starting value had to
drag away and back. From 2.15.0 clicking the handle in place, or pressing Enter
or Space on it, answers with the starting value. This is browser behaviour and I
did not run it.

### If it has to work on a phone

`pocket` puts a touch surface at `/pocket`, and with `pocket.auto_redirect` left
at its default it sends phones and tablets there when they open `/annotate`. It
constrains this decision rather than following it. Seven of Potato's 61
annotation types are touch-capable — `radio`, `multiselect`, `likert`, `slider`,
`number`, `text` and `pure_display` — and the check is all-or-nothing: one scheme
outside that list takes the whole task off the phone. The surface then serves a
page naming the offender, "This task isn't phone-sized. The scheme *cue* needs a
desktop. Open the regular interface at `/annotate`", rather than dropping the
scheme or degrading it onto touch. So a study that has to run on phones is
designed inside those seven from the first decision; a `span` scheme added in
month two costs the phone surface for everybody.

`pocket.batch_size` is how many items are fetched at once, which makes it the
depth of the offline queue: an annotator who loses their connection can work
through that many and no further. It defaults to 25 and is clamped to 1–200.
Unsent answers wait in the phone's own storage and go up when the connection
returns, through the same `/updateinstance` the desktop page posts to.

That storage is the reason to **set `secret_key` before you put a study on
phones.** Without it a server restart ends every session, and an annotator whose
session ended part-way through a batch is holding answers your server has never
seen. On a desktop that costs a re-login; on a phone it puts the only copy of
somebody's work behind one.

### Eleven types the table skips

The table above covers the common asks. Reach past it when the researcher
describes one of these, because each has a purpose-built type and the
hand-assembled version is worse in a way that shows up in the data:

| What they said | Type | Instead of |
|---|---|---|
| "rate every one of these on the same scale" | `multirate` | Ten separate `likert` schemes, which is ten headings and ten scales an annotator reads separately |
| "pick from our taxonomy" (dozens of codes, nested) | `hierarchical_multiselect` | A flat `multiselect` of 200 checkboxes. It renders collapsed with a search box, so the tree stays one screen |
| "a long list, one answer" | `select` | A `radio` with forty options down the page |
| "it isn't one label — it's mostly A, a bit B" | `soft_label` | A forced choice that throws the ambiguity away. Constrained sliders summing to a total, with a live distribution bar |
| "an acceptable range, not a point" | `range_slider` | Two number boxes that can cross |
| "warm/cold, weak/strong, active/passive" | `semantic_differential` | One `likert` per adjective pair. Takes `pairs`, renders the bipolar grid |
| "which package would they choose" | `conjoint` | Hand-built profile comparisons. Give it `attributes`, each with the values it can take, and it generates the profiles |
| "group these however makes sense to you" | `card_sort` | A `multiselect` per item, which loses the grouping. Mouse-only: the cards are `draggable` divs with no tabindex, no roles and no move buttons, so a keyboard or screen-reader annotator cannot do the task, and neither can a phone |
| "find the answer in the passage" | `extractive_qa` | A `span` plus a separate question field; this takes `question_field` and `passage_field` and handles unanswerable. It renders its own copy of the passage, so leave that field out of `instance_display` unless you want it twice |
| "the same event reported across articles" | `multi_document_event` | Per-document annotation you then have to align. Takes template `slots` |
| "review this diff like a pull request" | `code_review` | A textbox. Inline comments, categories, per-file ratings, a verdict |

These are the eleven types a config reference lists and nothing routes you to.
All eleven have a working example under `examples/`, all render cleanly, and
`search_examples(annotation_type=...)` finds each one.

There are 86 types. `references/annotation-types.md` lists all of them with a
worked example lifted from a config that really runs. Never invent a type name:
`sentiment`, `classification` and `qa` are not types.

**`bws` is a subsystem, not just a scheme.** It draws its four candidates from
the whole dataset, not from a field on the row, so the tuples have to be
generated for it by a top-level `bws_config` (or `ibws_config` for the adaptive
version). From 2.8.2-10 `validate --strict` refuses the combination and names the
missing block. Before that the scheme rendered anyway -- four buttons labelled A,
B, C and D with nothing in them -- and validation passed, the boot log was clean,
and the annotator was asked to choose between blanks; `check_ui` now catches that
shape wherever it comes from.

```yaml
bws_config:
  tuple_size: 4
  num_tuples: null            # auto from min_item_appearances
  seed: 7
  min_item_appearances: 4     # each item appears in >= N tuples
  scoring: {method: counting} # counting | bradley_terry | plackett_luce
```

One row per candidate, `text_key` pointing at the candidate text; Potato replaces
your instances with generated tuples, so the ids in the output are
`bws_tuple_0001` and the export is scored rather than per-row. Plan the data as a
pool, not as pre-built comparison sets.

**Three more that need a second thing before they do anything.** Each renders at
a glance-correct default and collects nothing, and `validate --strict` passes on
all three.

`region_caption` and `grounding_eval` need an `image_annotation` scheme beside
them. Neither draws: one owns the description attached to a region, the other
the phrase-to-region binding. Alone, `region_caption` shows "Draw a region on
the image, then describe it" over a list that can never fill, and
`grounding_eval` offers *Not present in the image* as the only answer an
annotator can give — a grounding study where every phrase is absent.
`modalities.md` has the config.

`multi_document_event` needs a top-level `event_template:` block with
`enabled: true`. The `slots:` on the scheme itself are not enough: without the
block the widget draws "No events yet. Create one to begin", and *+ New event*
404s against `/corpus/api/event` for the rest of the session with nothing on
screen to say so. Also check where its answers go before you build on it — they
are not in `user_state.json`; see `getting-the-data-out.md`.

`spatial_annotation` needs its cloud path rendered on the page, in a display
field with no `label:`, or as the item's `text_key`. `source_field` alone gives
you an empty viewer and a message pointing at `item_properties`.
`modalities.md` has the three cases side by side.

**`conjoint`, `event_annotation` and `tree_annotation`: fixed in 2.8.2-11.**
They were the three that needed a second thing in the previous release, and all
three now work as the reference describes: `conjoint` builds its attribute rows
from the profiles' own keys with no `attributes:` declared, `tree_annotation`
stores both node ratings and the selected path (`thread:::node_annotations` came
back as `{"a1":{"thread_node":"4"}}`) and renders any annotation type inside a
node, and `event_annotation` draws its arcs in a container that is 80px tall
under `instance_display` rather than 0. On an older checkout, assume all three
are broken and read the note in `building-the-ui.md`.

**When the label set is meant to be incomplete**, this table is the wrong tool.
A researcher doing thematic analysis, grounded theory or any open coding starts
with a few codes and adds more while reading, and a fixed `labels:` list fights
that the whole way. Potato has a mode for it — `qda_mode`, with a live project
codebook (`codebook: true` on a span scheme), memos on passages, and in-vivo
coding that mints a code from the participant's own words. Reach for that rather
than a `multiselect` you plan to keep editing. The anti-patterns at the end of
this file assume a fixed scheme and do not apply: in open coding, overlapping
codes are the normal case and memos are deliberately uncountable prose.

`qda_mode: {enabled: true}` is the whole switch. It turns on the memo sidebar and
the codebook together, and with `codebook: {mode: open}` an annotator can add a
code from the sidebar without a restart: the chip appears in the live span scheme
straight away, a banner says how many codes have arrived since they labelled the
item they are on, and a Review list offers the items they finished before the
code existed. That last part is the reason to use the mode rather than a
`multiselect` — in open coding the code you invent on item 40 is a question about
items 1 to 39, and nothing else in Potato asks it.

`/codebook` holds the code definitions, and in edit mode a whole document around
them: preamble, general instructions, background, how codes are used downstream,
each block with its own history and a revision counter. That is where the
definitions that make a code reproducible belong. They are not in the config, so
`potato codebook config.yaml` does not round-trip them, and once coding has
started the project database is the source of truth.

Offer `cases` and `sessions` in the same breath. `cases` makes the unit of
analysis a participant rather than an excerpt (`key: participant_id`, with
`attributes:` lifted onto the case for crosstabs), and the boot log says how many
it detected. `sessions` groups the excerpts of one interview and puts a
`session_level: true` scheme on `/sessions`: one answer per interview, which is
where "how good was this interview" belongs instead of repeated on every
passage.

Agreement across two open-coded passes is not a κ. The codebooks differ, so
compare coverage and code co-occurrence, and expect to reconcile the codebooks
before any number means anything.

`qualitative-coding.md` covers the tools for once coding is under way: the
coded segments page, auto-coding, word counts, agreement per code on a shared
codebook, and QDPX to and from NVivo, ATLAS.ti and MAXQDA.

**Scale points.** 5 or 7 for a Likert. Even numbers force a side, which is a
design choice and not a default. If the researcher says "1 to 5", give all five
points a written label — bare numbers mean different things to different
annotators and inflate disagreement that has nothing to do with the construct.

Doing that logs `Complex labels detected for <scheme>, using radio layout` and
renders radio buttons rather than a scale widget. That is cosmetic: agreement
keys off `annotation_type`, so a labelled `likert` is still scored as ordinal
(`/admin/iaa` reports `kind: ordinal`). Do not "fix" it by switching the scheme
to `radio`, which is the change that would actually break the metric.

**The schema kind decides the agreement metric**, and you do not get to pick it
separately. Potato classifies each scheme and computes what fits:

| Kind | What it computes |
|---|---|
| nominal (`radio`, `multiselect` capped at 1) | percent agreement, Cohen's κ, Fleiss' κ, α |
| ordinal (`likert`, ordered scales) | linear and quadratic weighted κ, Spearman ρ, ordinal α |
| continuous (`slider`, numbers) | Pearson r, MAE, RMSE, interval α, ICC(2,k) |
| multilabel (`multiselect`) | mean Jaccard, MASI α |
| ranking | Kendall's τ, Spearman footrule |
| span | token-level κ, exact and partial span F1, Krippendorff's αU, γ |
| geometry (boxes, polygons) | matched IoU, detection F1, and chance-corrected σ, ks, detection α |
| free text | nothing |

So a 1–5 rating stored as a `radio` gets scored with a nominal metric, which
treats "1 vs 2" and "1 vs 5" as equally wrong and understates agreement badly.
Storing an ordered judgment in an unordered type is a measurement error, not a
cosmetic one.

## 4. How many annotators

`num_annotators_per_item` decides it: an item stops being served once that
many people have annotated it.

| Key | Meaning |
|---|---|
| `num_annotators_per_item` | Annotators per item. Set this one; unset or `0` means no limit |
| `min_annotators_per_instance` | A deprecated spelling of the same setting. Since 2.11 it is read as the cap, with a warning |
| `max_annotations_per_item` | An older spelling of the same setting; `-1` for unlimited |
| `max_annotations_per_user` | How many dataset items **one annotator** is served. Defaults to all of them |

The first three are one setting. Different numbers in two of them fail
validation; the same number is harmless but says you were unsure.

`max_annotations_per_user` sets how much one person is asked to do, unless
`per_annotator_quota` is also set -- it caps annotators individually and takes
precedence, including over the global. Attention checks and gold items are
injected on top of whichever applies rather than inside it, so enabling them
does not shorten anyone's corpus. See `assignment-and-agreement.md`.

Defaults worth arguing from: **1** when the labels are near-mechanical or the
data is being used to prototype, and nobody is going to report agreement. **3**
when there is any judgment involved and an agreement number will be reported —
it is the smallest number that lets a majority break a tie. **5+** for genuinely
subjective constructs, or when per-annotator reliability is itself the object of
study.

More annotators on fewer items beats fewer annotators on more items whenever
you do not yet know the labels are learnable. Find that out on 100 items before
spending the budget on 10,000.

## 5. Order

`assignment_strategy` takes: `random`, `fixed_order`, `active_learning`,
`llm_confidence`, `max_diversity`, `least_annotated`, `category_based`,
`diversity_clustering`, `batch`, `priority`, `model_review`, `psychometric`.

`random` is right unless there is a reason. Reasons: `fixed_order` when items
are a narrative and order carries meaning; `least_annotated` when you care most
about finishing every item; `active_learning` when a model is in the loop and
the point is to spend annotator time where it changes something.

`llm_confidence` serves the items a model is least sure of first, from the
prelabels in `pre_annotation`: items with an acquisition score (highest first),
then confidence from lowest to highest, then prelabels with no confidence, then
items with no prelabel, in file order. Up to 2.13.1 it assigned at random. See
`assignment-and-agreement.md` for the data shape.

Set `random_seed` if the ordering ever needs to be reproduced.

## 6. Quality control

Add these in order. Each costs annotator time, so stop when the risk is covered.

1. **`require_fully_annotated: true`** — no skipping questions. Nearly always
   right, and free.
2. **Agreement** — comes automatically once `num_annotators_per_item` is above
   1 and items overlap. Nothing to configure; read it on the admin pages.
3. **`gold_standards`** — items with known answers mixed in, with an accuracy
   floor. Use when annotators are paid strangers. Needs an items file and
   somebody to have written the correct answers.
4. **`attention_checks`** — items with an obvious answer, plus
   `attention_checks.min_response_time`. Catches clicking-through, which gold standards catch
   too, but attention checks are cheaper to author.
5. **`training`** — a qualification phase before real items. Use when the label
   scheme takes explaining. It is the only one of these that improves the
   annotations rather than just measuring them.
6. **`adjudication`** — a queue where a third party resolves disagreements. Use
   when you need one final label per item rather than a distribution.

The failure this list is built against: discovering after 10,000 items that one
annotator misread a label definition throughout.

The file formats for training, attention checks and gold standards are in
`quality-control.md`. All three can be enabled, validate clean and load zero
items, so check the count in the startup log rather than the config.

## 7. Before and after

`phases` orders what an annotator walks through: consent, instructions,
training, annotation, and post-study. Those five plus `prestudy` are the only
valid phase types, each non-annotation phase needs a page file, and none of it is
validated — `phases-and-pages.md` has the format. `surveyflow` is the older way
to hang survey pages either side.

**A consent page is not a default.** If the work involves human subjects, the
researcher's institution has wording, and inventing it is not your job. Ask.
When they give you the substance without wording, write plainly what they said,
covering what the study is, how long it takes, and that stopping is allowed
without penalty. Say that it is a draft to be replaced.

Instructions belong in `annotation_instructions`, which takes the text itself,
inline. A filename there renders as that filename. Label definitions live in it,
not only in the `description` of each scheme — the description is a reminder for
someone who has already read the definition.

## Three keys that change the answers

None of these is about appearance, and all three are one line on a `radio`,
`multiselect` or `select` scheme.

```yaml
- annotation_type: radio
  name: stance
  description: What stance does this take?
  labels: [Supports, Opposes, Neither]
  option_randomization: true      # per annotator, to spread order effects
  has_free_response: true         # adds "other, please specify"
```

**`option_randomization`** shuffles the choice order. Whichever option sits
first is picked slightly more often than it should be, and with one fixed order
that bias lands on the same label every time and is indistinguishable from a
real finding.

The shuffle is **seeded from the username and fixed for the whole study**. Alice
sees `Alpha Charlie Delta Echo Bravo` on every item of hers; bob sees a
different order, and the same one on every item of his. That spreads order
effects *across* annotators
rather than within one, which has two consequences: it does nothing at all on a
single-annotator task, and within one person's labels the bias still stands. It
cancels only across the pool.

It applies to `radio`, `multiselect`, `select` and `multirate`. Do not use it
where order carries meaning: a Likert scale reads low-to-high, and shuffling it
is nonsense.

**`has_free_response`** is the actual fix for the "no 'none of these'"
anti-pattern below. It adds a text box labelled "Other (please specify)" — pass
a dict with `instruction` to reword it — so an annotator who thinks none of the
labels fit says what they would have said instead. Read those answers after the
pilot. They are the label set the researcher has not written yet.

**`dynamic_options`** narrows the choices per item. The full label set still
lives in the config; a field on the item — `visible_labels` unless
`dynamic_options_field` names another — lists which of them stay, and the rest
are removed from the page. An item with no such field is not filtered, so the
default is "show everything" rather than "show nothing".

It is the answer to "the options depend on the item", which otherwise gets built
as one enormous label list with instructions telling annotators which parts to
ignore. Note the direction: you cannot introduce an option this way that the
config does not already declare. `radio`, `multiselect` and `select` only.

## Prefilled answers

`pre_annotation` seeds answers into the form; `ai_support` offers a model's
suggestion; `icl_labeling` labels the corpus as the study runs.
`modes-and-subsystems.md` routes to all three as features. The design question they raise is separate:
**an annotator shown a suggestion agrees with it more often than one who is
not.** The labeling engine serves its calibration requests blind for that reason
(`labeling-engine.md`).

Prefilling is still worth doing — it is what makes correction passes cheap, and
cheap is often the point. It does change what the numbers mean:

- Agreement between annotators who saw the same suggestion measures agreement
  with the model, not with each other. Say so wherever the number is reported.
- A prefilled answer left untouched is not evidence the annotator considered it.
  If that distinction matters, `annotation_telemetry` records whether they
  interacted at all, and `export_include_annotation_changes` puts the revision
  trail into the export: every answer they moved off, with timestamps.
- Where the point is measuring the model, do not prefill the items you are
  measuring it on. Hold out an unprefilled slice.

Tell the researcher which of these applies before the run, not when they ask why
agreement is 0.95.

## Piloting

Before the full run: three annotators, 50–100 items, then look at the
disagreements. Almost every serious problem shows up there, and almost none of
them show up in a config review. Budget for the label definitions changing
after the pilot, because they usually do.

## Anti-patterns

These assume a fixed label set decided in advance. For open coding, see the note
under "The response format".

- **A single free-text box for a judgment you intend to count.** If it is going
  to become a number, make it a scale.
- **Labels that overlap.** If two labels can both be true, it is a
  `multiselect`, or the labels need rewriting.
- **No "none of these" and no "unclear".** Without them, annotators put
  genuinely unclear items somewhere arbitrary, and that noise is invisible
  afterwards.
- **A scale with unlabelled middle points.** See above.
- **Asking for confidence on everything.** It doubles the questions. Use it
  where you plan to filter on it.
- **Optional questions everywhere.** An optional question is one whose absence
  you cannot interpret.
