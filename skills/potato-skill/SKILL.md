---
name: potato-skill
description: Design, build, run, monitor and visually check Potato annotation tasks. Use when turning a research description into an annotation task, creating or editing a Potato config.yaml, choosing an annotation_type or scale, laying out the annotation interface with instance_display, setting up consent/instructions/training/survey phases, adding attention checks or gold standards, deciding how many annotators an item needs, importing existing annotations from COCO/CVAT/Label Studio or transcripts or a ConvoKit corpus, exporting annotations to CSV/COCO/CoNLL/Parquet or any other format, checking how a running study is going or why agreement is empty, changing a task after annotators have started, resetting an annotator's login, leaving a server running for a researcher, or debugging a task that will not start, renders wrong, or silently does nothing.
---

# Potato annotation tasks

A Potato task is one YAML config plus a data file. Building one is three jobs:
deciding what to ask and how, writing it down correctly, and running it until you
have watched a person get from the login screen to the end of the study. The
second job is the one with a validator behind it, which is why it is tempting to
start and stop there. It is the least likely to be where the study breaks.

Read `AGENTS.md` in the project root if it is there — it carries project
conventions on top of this. This file is the map: each section below names the
reference that holds the detail, and the reference map at the end lists them
all. Open the reference before writing the part of the config it covers.

## If you were invoked with no task described

Someone typed `/potato-skill` and there is no brief in the conversation. Do not
start building, and do not open with "what would you like to make?" Ask for one
sentence, propose a design from it, then confirm only what you had to guess.
`references/interviewing.md` is the question bank. Ask what **modality** the
data is, every time, and do not push phases: `consent`, `training` and
`prestudy` are protocol decisions most tasks do not want.

## Installing Potato

```bash
python -c "import potato" || pip install potato-annotation
```

Do not use `potato --version` as that guard: releases up to 2.7 have no such
flag, so the `||` branch fires every time and overwrites whatever was
installed. `references/reporting-upstream.md` has how to read the version. The
browser walk needs Playwright: `pip install 'potato-annotation[preview]' &&
playwright install chromium`.

## The scripts in this skill

Nine of the procedures below are scripts rather than instructions, because they
are long enough to get wrong by hand and they are what you will run repeatedly.
They live beside this file in `scripts/`. The commands write this file's
directory as `<skill-dir>`; Claude Code shows the real path as "Base directory
for this skill" when the skill loads.

| Script | What it does |
|---|---|
| `boot_and_check.py config.yaml -p 8000` | Boots, waits for a 200, and names every feature that is configured but loaded nothing |
| `walk_task.py --url … --config … --task-dir .` | Walks the whole study as a new annotator and checks the answers reached `user_state.json`; `--grade` checks gold and attention items, `--answers` types in your own labels |
| `check_ui.py --url … --config config.yaml` | Measures every page: schemes below the fold, empty media, missing controls, keyboard conflicts; `--phase poststudy` reaches a page the walk cannot |
| `estimate_effort.py config.yaml --rate 15` | Items, annotators needed, minutes each, total hours and cost |
| `find_design.py --type span --with-instructions` | Searches 608 published task designs in the Potato Showcase |
| `handover.py config.yaml --confirm` | Removes the accounts you made while testing and writes `RUNNING.md` |
| `study_status.py --url … --task-dir .` | Progress, per-annotator pace, agreement, and what looks wrong on a **running** study |
| `model_prices.py config.yaml` | Live model prices beside what Potato would charge, before you choose an `ai_budget.cap_usd` |
| `report_issue.py bug --title …` | Assembles a bug report or feature request against Potato, secrets redacted. Files nothing without `--submit --confirm` |

Each takes `--help`. `running-a-task.md` has `walk_task.py` in detail and
`evaluating-the-ui.md` has `check_ui.py`.

## The loop

```bash
potato validate config.yaml --strict               # structure and unknown keys
potato preview config.yaml                         # what the form declares, keyboard conflicts
potato preview config.yaml --screenshot out.png    # render one page, report browser errors
nohup potato start config.yaml -p 8000 > server.log 2>&1 &    # boot it and read the log
python <skill-dir>/scripts/walk_task.py --url http://localhost:8000 --config config.yaml --task-dir .
python <skill-dir>/scripts/check_ui.py --url http://localhost:8000 --config config.yaml --shots ui/
```

`potato start` never returns: background it, poll
`curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8000/` for a 200, and
read `server.log`.

| Step | Catches | Blind to |
|---|---|---|
| `validate --strict` | Missing required keys, bad types, unknown keys at 1–2 levels | Side files, phase types, anything inside a scheme entry |
| `preview` | What schemes and keybindings the config declares | Whether any of it renders |
| `preview --screenshot` | Uncaught exceptions, `console.error`, failed requests on **one** page | Everything below 900px, every conditional widget, every other phase |
| **boot + read the log** | Side-file formats, phase assembly, subsystem initialization | What it looks like |
| **`walk_task.py`** | Whether answers survive navigation and reach `user_state.json` | Whether a person can find the questions |
| **`check_ui.py`** | Folds, empty widgets, schemes that never rendered | Whether the labels make sense |

Skipping the last three is how a task ships that validates, screenshots clean,
and loses its training phase, its attention checks and a third of its items.
Boot as soon as the config parses. A healthy boot with training and attention
checks says `Loaded 3 training instances` and `Loaded 2 attention check items`;
`running-a-task.md` has the log-line table.

## Three silent failure modes

**Enabled is not running.** `attention_checks.enabled: true` with a malformed
items file logs one warning, then `Loaded 0 attention check items`, then runs the
whole study with quality control off. Check the count, not the config.

**`--strict` does not reach everything.** A clean `--strict` means only that
none of its checks fired. Blocks with undocumented sub-keys are not checked
inside at all (`config-keys-nested.md` lists them). Boot the task and look at it.

**The screenshot is the viewport, not the page.** `--screenshot` writes
1280×900, and a canvas that never loaded looks the same as one that did. Use
`check_ui.py`, or drive a browser and screenshot `full_page=True`.

## Before designing: what they already have

| Ask | Because |
|---|---|
| What format is the data in, and where is the media? | Transcripts and conversation corpora have their own converters |
| Do you already have annotations? | `potato import` reads 48 formats and writes a runnable project |
| What has to come out at the end? | 82 export formats. Check the target one **before** anyone annotates |
| Who runs it after handover, and for how long? | Decides hosting, logins and the allowlist |

`references/importing-existing-work.md` covers importing, including whether
imported annotations are **pre-annotations** a human corrects or `--seed-user`
work that marks the item done. For an underspecified brief, read
`references/asking-the-experimenter.md`: decide it yourself when being wrong is
cheap, ask when it is expensive or not yours, and never wait on an answer —
build with stated assumptions and write the questions into `QUESTIONS.md`.

## Look for the feature before you build one

The expensive mistake is not an invented type name — validation catches that.
It is hand-assembling something Potato already does.
`references/modes-and-subsystems.md` routes what a researcher said to the block
that does it: QDA and codebooks, solo mode, rooms, adjudication, review workflow,
sessions, active learning, judges, crowdsourcing, publishing. It opens with the
seven clusters (material, the answer, unit, people, trust, model help, output);
run them against the brief and raise at most two the brief never mentions. The
cluster researchers miss most is **the answer**: `soft_label`, `range_slider`,
`semantic_differential`, `constant_sum` and `confidence` rarely get reached for.

## Designing it

`references/designing-a-task.md` covers the seven decisions: the unit, the
questions, the response format, annotators per item, item order, quality
control, and the phases either side. Two that are expensive to discover late:

- **The response format decides the agreement metric.** A 1–5 rating stored as a
  `radio` is scored as unordered, so "1 vs 2" and "1 vs 5" count the same.
  `references/assignment-and-agreement.md` has the table.
- **`num_annotators_per_item` sets the target, `max_annotations_per_user` sets
  what one person actually sees.** Left unset the cap is the item count.
  `per_annotator_quota` is real and overrides it;
  `automatic_assignment.instance_per_annotator` is not read at all.

Write `DESIGN.md` (the unit and why, each response format, annotators per item,
and an explicit list of what you assumed) and `QUESTIONS.md` next to the config;
`references/recording-decisions.md` has the template. Run
`estimate_effort.py` before the instructions are written. If the task calls a
model, run `model_prices.py` before setting `ai_budget.cap_usd`: from 2.16.0 the
cap refuses a model Potato has no price for, including an OpenAI-compatible
endpoint on a lab GPU server, until `ai_budget.prices` gives it a row (`[0, 0]`
for a server you run). `references/model-assistance.md` has the table.

## Start from a published design

```bash
python <skill-dir>/scripts/find_design.py --query "stance" --with-instructions
```

The Potato Showcase is 608 annotation task designs, most built from a published
paper, with real label sets and real question wording — and **442 of them carry
written instructions**. Two have a `phases` block and none has a consent page,
so take the questions from there and the study around them from
`worked-example.md`. `references/finding-a-design.md` covers what to change
before reusing one.

`references/worked-example.md` is a complete study skeleton — consent,
instructions, a practice round, attention checks, annotation and a closing
survey — that validates under `--strict` and boots clean.
Potato also ships 273 example projects, all checked in CI:

```python
from potato.server_utils.examples_manifest import search_examples
search_examples(annotation_type="span", display_type="image")
```

## Writing the instructions

`references/writing-guidelines.md` covers where annotator-facing text lives,
label definitions that settle an argument, tie-break rules and borderline
examples. The `annotation_instructions` banner is not the codebook: it sits on
every page, so a long one pushes the questions below the fold. Label
definitions are usually the researcher's; if you draft them, mark them as drafts.

## Building the interface

`references/building-the-ui.md` covers `instance_display`, the 32 display types,
`span_target`, keyboard shortcuts, `display_logic`, required questions, "Nothing
to mark here", and the **form layout** — without a `layout` block every scheme
stacks full-width, which is how a twelve-question task becomes twelve screens.
Without `instance_display`, Potato renders `text_key` as plain text — wrong for
an image, a PDF, a dialogue or a trace. `references/evaluating-the-ui.md` covers
what to do with the rendered page; `references/visual-design.md` covers
`base_css` and `task_layout`. `references/data-and-access.md` covers data files,
`media_directory`, remote sources, output files and who can log in.

## Anything that is not text

`references/modalities.md` routes a medium to its display, its scheme and its
quirks: images, video, audio, dialogue, point clouds, medical volumes (CT and
MRI, DICOM, agreement in millimetres, `potato deid`), clinical signals, maps.
`references/agent-traces.md` covers the agent-evaluation family.

- **Every family has its own key for "where is my data".** `source_field` on
  image, video, audio and 3D schemes; `video_key`, `audio_key`, `steps_key`,
  `image_key` elsewhere. The wrong one gives an empty widget, a clean
  `--strict`, and a silent log.
- **A geometry scheme does not fetch its own media.** The canvas takes its
  bitmap from the `<img>` that `instance_display` renders.
- **A screenshot cannot verify any of this.** Boot it, draw one shape, and read
  `user_state.json`.

## Phases, experiments, quality control

`references/phases-and-pages.md`: there are six phase types (`consent`,
`instructions`, `training`, `annotation`, `poststudy`, `prestudy`), plus
`type: jspsych`; every non-annotation page needs a `file:` of schemes, and a
phase named in `order` but not defined is skipped with a warning.
`references/experiments.md`: conditions, screen-outs, page order, timed trials.

`references/quality-control.md` has the side-file formats for training,
attention checks and gold standards, which are documented nowhere else, and
adjudication. Training scores first attempts only from 2.16.0, and an
adjudicator's account has to be issued by an admin.

- training data: an **object** with `training_instances`; each needs `id`,
  `text`, `correct_answers`
- attention items: an array; each needs `id`, `expected_answer`
- gold items: an array; each needs `gold_label`

## Picking an annotation type and keys

There are 86. `references/annotation-types.md` has all of them with fields and a
worked example. Never invent a type name: `sentiment`, `classification` and
`qa` are not types.

`references/config-keys.md` lists the 199 documented **top-level** keys.
`references/config-keys-nested.md` lists the 1800 documented **sub-keys** — the
level where features are actually configured. It also
lists the 24 blocks whose sub-keys `--strict` does not check at all, where a
typo is silent. `references/interrogating-potato.md` has how to recover an undocumented block's
keys from the validator and the boot log.

## Models, agents and MCP

`references/model-assistance.md` covers `ai_support` against a self-hosted LLM
and the spend cap; `references/labeling-engine.md` covers models labelling with
people certifying a sample. `references/mcp.md` covers `potato mcp`: the
authoring server, a running study's tools at `/mcp`, and tokens. An agent
records annotations only as a declared machine annotator
(`machine_annotators.annotators`, a token issued with `--machine-id`). A panel
of models can also answer from a `predictions_file` read at boot, beside people
in adjudication; `references/quality-control.md` has that.

## Leaving it running

```bash
pkill -f "potato start config.yaml -p 8000"        # wipe with it stopped
python <skill-dir>/scripts/handover.py config.yaml \
    --url http://your-host:8000 --port 8000 --confirm
```

`handover.py` removes the accounts you created while checking — they are real
annotators, and their answers count toward agreement — and writes `RUNNING.md`.
Run it with the server **stopped**. Set
`authentication.user_config_path: user_config.json` on anything an annotator
will come back to: the default auth backend is in-memory, so accounts are lost
on restart while annotations stay on disk.

## Watching a live study

```bash
python <skill-dir>/scripts/study_status.py --url http://localhost:8000 --task-dir .
curl -H "X-API-Key: $(cat admin_api_key.txt)" localhost:8000/admin/iaa
```

Every admin JSON API returns `403 {"error":"Admin access required"}` without the
key, and `admin_api_key.txt` is written the first time an admin route is
requested, not at boot. `references/after-annotators-start.md` maps each
question a researcher asks to the route that answers it.

**Editing `annotation_schemes` after annotators start is not safe, and nothing
errors.** An added question collects nothing from anyone who finished an item;
a renamed one makes the old answers invisible to every report. The boot log is
the only place this surfaces (`Saved annotations name N scheme(s) that
annotation_schemes no longer defines`). Adding items, editing prose and adding
annotators are safe.

## Getting the data out

There is one storage format — `annotation_output/<user>/user_state.json` — and
82 export formats. `output_annotation_format` is deprecated: the loader
reads it as `export_annotation_format` and warns. Write the live key.

```bash
python -m potato.export -c config.yaml -f coco -o ./export/
```

`references/getting-the-data-out.md` routes a downstream use to its format. Ask
which one they need **before** the annotating starts. A misspelled
`export_annotation_format` validates clean and only warns after the first save.

## Deploying it

```bash
potato share config.yaml                                # temporary public HTTPS URL
potato deploy up    config.yaml --provider aws --dry-run  # the plan and the monthly cost
potato deploy pull  config.yaml --dest ./collected      # get the annotations back
```

`references/deploying.md` covers the fifteen targets, credentials, backups and
the preflight. Run `--dry-run` before any deploy that costs money. Some hosts
wipe their disk (`heroku`, free `render`, `huggingface`, `aws-ecs`) and need
`--backup`; `user_config.allow_all_users` defaults to true, so set an allowlist
before exposing anything; and pull before you destroy.

## Things that go wrong

`references/troubleshooting.md` is the full table.

| Symptom | Cause |
|---|---|
| A command never returns | `potato start` blocks. Background it |
| A feature does nothing, config is right | Typo'd key in a block `--strict` does not check |
| A phase never appears | Named in `order`, never defined; or invalid `type:` |
| `Loaded 0 <anything>` | Side file is missing a required field |
| A scheme is missing from the screenshot | Behind `display_logic`; the initial render does not satisfy it |
| The item shows a file path, not an image | No `instance_display` |
| Both top-level and phase-level schemes | Phase-level schemes *replace* the top-level list |

A config mistake, a bug and a missing feature look the same from a chair.
`references/reporting-upstream.md` sorts them, and `report_issue.py` assembles a
report. Show it to whoever owns the study before filing: filing is public.

## Reference map

| File | For |
|---|---|
| `worked-example.md` | A complete study skeleton that validates and boots |
| `asking-the-experimenter.md` | What to confirm, what to assume, how to ask |
| `importing-existing-work.md` | Existing annotations, transcripts, conversation corpora, questionnaires (Qualtrics, REDCap, XLSForm and four more), Ibex, IIIF, camera-trap and bioacoustics files |
| `designing-a-task.md` | The seven decisions |
| `finding-a-design.md` | The Potato Showcase, and what to change before reusing a design |
| `writing-guidelines.md` | Label definitions, tie-break rules, the codebook an annotator reads |
| `recording-decisions.md` | `DESIGN.md`, `QUESTIONS.md`, and estimating effort |
| `annotation-types.md` | All 86 types with worked examples *(generated)* |
| `building-the-ui.md` | `instance_display`, display types, spans, shortcuts, `display_logic`, required questions |
| `modalities.md` | Images, video, audio, dialogue, 3D, medical volumes, clinical signals, listening tests, spectrograms, maps, protein structures, genome loci, glossing, ego networks — display, scheme and quirks |
| `agent-traces.md` | Trace displays, the agent-evaluation schemes, world-model rollouts, live agents |
| `evaluating-the-ui.md` | What to look at in a render, when to stop, and `check_ui.py` |
| `visual-design.md` | A stylesheet-only starter and gallery for `base_css`, custom form markup, design and accessibility rules for annotation screens, a worked example, a polish checklist |
| `interviewing.md` | The multiple-choice question bank, for when the skill is invoked with no brief |
| `phases-and-pages.md` | Consent, instructions, training, surveys, page files |
| `experiments.md` | Conditions, screen-outs, page and question order, timed trials, self-paced reading, jsPsych, headphone checks, external tasks, cloze, LexTALE, list experiments, incentivized elicitation and bonus payment |
| `quality-control.md` | Training, attention checks, gold standards, adjudication, model rater panels, side-file formats |
| `assignment-and-agreement.md` | Quotas, ordering, and which metric each schema kind gets |
| `modes-and-subsystems.md` | The rest of Potato, routed from what the researcher said |
| `qualitative-coding.md` | QDA once coding has started: coded segments, auto-coding, word counts, agreement per code, QDPX to and from NVivo, ATLAS.ti and MAXQDA |
| `model-assistance.md` | `ai_support` against a self-hosted LLM, the spend cap and prices, training a model on the annotations |
| `labeling-engine.md` | Models label, people label a blind sample, contracts decide what is accepted (2.11) |
| `mcp.md` | `potato mcp`: the authoring tools, a running study's tools, tokens, machine annotators |
| `interrogating-potato.md` | Recovering an undocumented block from the validator and the boot log |
| `data-and-access.md` | Where items come from, output files, login, serving, media access |
| `getting-the-data-out.md` | The 82 export formats, what the CSV holds, phase data |
| `after-annotators-start.md` | Monitoring a live study, what is safe to change, fixing things |
| `config-keys.md` | 199 top-level keys *(generated)* |
| `config-keys-nested.md` | 1800 sub-keys, plus what is undocumented and what is unvalidated |
| `running-a-task.md` | Backgrounding, logs, browser driving, `walk_task.py`, handover |
| `deploying.md` | Sharing, choosing a host, credentials, backups, the preflight, bundles, deploy buttons, SAML and Hugging Face sign-in, offline hosts, pulling data back |
| `troubleshooting.md` | Symptom → cause → fix |
| `reporting-upstream.md` | Telling a config mistake from a bug from a gap, and filing the last two |
