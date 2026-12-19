# Getting the data out

"Where is my CSV" is the first question after the annotators finish, and the
answer surprises people: there isn't one until you make it. Decide the export
before handover and say so, because the researcher who finds out at the end is
the one who wanted COCO and got a directory of per-annotator JSON.

## Storage and export

Annotations live at `annotation_output/<user>/user_state.json`, one file per
annotator, and that is the only storage format. `output_annotation_format` looks
like it changes that, and never did; it is deprecated now, and the loader reads
it as `export_annotation_format`. Everything else is an export: a derived copy,
produced on a timer or on demand, that you can regenerate and can safely
delete.

Three ways to produce one:

```yaml
export_annotation_format: [csv, jsonl]   # on a timer, while the study runs
auto_export_interval: 60                 # seconds; writes to annotation_output/exports/<fmt>/
```

```bash
# on demand, against a running server
curl -H "X-API-Key: $(cat admin_api_key.txt)" -H "Content-Type: application/json" \
     -X POST -d '{"format":"coco"}' localhost:8000/admin/api/export
```

```bash
potato deploy pull config.yaml --dest ./collected    # from a hosted task
```

The admin route writes to the **server's** disk and hands back the paths — it is
not a download. On a host you cannot reach a shell on, `/admin/api/data/archive`
streams the whole task directory as a gzipped tar instead. `deploying.md` has
that path.

**One scheme keeps its answers somewhere else.** `multi_document_event` writes
the events themselves to `annotation_output/event_registry.json` — one registry
for the whole study, not one file per annotator:

```json
{"events": {"evt_f6ec517d3154": {
   "title": "Payments certificate outage",
   "slot_values": {"service": "Payments API", "cause": "expired certificate"},
   "member_doc_ids": ["r01"],
   "evidence": [{"slot_name": "scope", "doc_id": "r01", "span_start": 0,
                 "span_end": 30, "quoted_text": "Payments API returned 503s for",
                 "created_by": "s4@x.com"}],
   "created_by": "s4@x.com"}}}
```

Two consequences to decide about before you recruit. The per-annotator side is
missing entirely: on 2.8.2-11 the input holding which events a document belongs
to carries no `annotation-input` class, so `user_state.json` stays `{}` for that
scheme and the export has nothing in it. The registry file is the whole dataset.
The registry is also shared. Annotator 2 opens a document and sees annotator 1's
events already attached to it, `member_doc_ids` records no attribution, and
there is no second opinion to compute agreement from. Treat this as one
collaborative pass rather than a replicated one, and back the file up the way
you would back up `user_state.json`.

**A bad format name is silent until it matters.** `export_annotation_format` is
not checked at load, so `[csvv]` validates clean under `--strict`, boots clean,
and produces one runtime warning after the first save — by which point nobody is
reading the log. Check the name against the list below.

## Which format

82 formats are registered. `GET /admin/api/export/formats` lists them with
descriptions against the running server; `potato preview` does not.

| They want | Format |
|---|---|
| A table, one row per annotator-item | `csv`, `tsv`, `jsonl` |
| The same at corpus scale, for pandas or DuckDB | `parquet` |
| To train an NER model | `conll_2003`, `conll_u` |
| To train a detector or segmenter | `coco`, `yolo`, `pascal_voc`, `mask_png` |
| To go back to the tool they came from | `cvat`, `labelme`, `darwin`, `cityscapes`, `kitti` |
| Tracking ground truth | `mot`, `davis` |
| Phonetics or linguistic tiers | `textgrid`, `eaf` |
| Audio or video segments as rows, or RTTM for a diarization scorer | `segments` (below) |
| A ConvoKit corpus with the labels attached | `convokit` |
| Their qualitative codebook and quotes | `codebook`, `quotation_report` |
| To open it in NVivo, MAXQDA or ATLAS.ti | `qdpx` |
| Agent or coding-agent evaluation data | `agent_eval`, `coding_eval` |
| Preference pairs and SFT targets from corrections | `trajectory_correction` |
| Per-frame embodied episode labels | `episode_jsonl` |
| How the text was typed, or how the boxes were drawn | `keystrokes`, `annotation_telemetry` |
| The single resolved label per item, after adjudication | `adjudication` |
| Every rater's answer beside the final label and where it came from, for a model panel (2.16.3) | `panel_csv` (see `quality-control.md`) |
| Conditions, screen-outs and trial timings from an experiment | `csv` or `tsv`, which add `participants.csv` and `trials.csv` when the study uses them; `jspsych` for jsPsych pages (see `experiments.md`) |
| The labeling engine's labels, certificate and model-call log | `labeling_engine` (see `labeling-engine.md`) |
| A second study that reviews this one's answers | `pre_annotation` (below) |
| Valence-arousal points and traces, video points, relations between tracks, neuron skeletons | `affect_trace`, `video_points`, `scene_graph`, `swc` (below) |
| It published | `huggingface` (see `publish` in `modes-and-subsystems.md`) |
| Reliability for a methods section | `reliability` (below) |
| A deposit with metadata for a repository | `data_package`, `psych_ds` (below) |
| Annotations that open in a viewer or a field tool | the field sections below |
| Runtime, jsPsych, listening-test, LexTALE, survey-experiment or incentive-payment tables | see `experiments.md`: `runtime`, `jspsych`, `listening_test`, `lextale`, `survey_experiments`, `incentives` |

**`segments`** (2.14.0) writes the segments of `audio_annotation` and
`video_annotation` schemes, which every other format leaves as one JSON string
in a column. On 2.14.0, with two segments saved on one item, it wrote
`segments.jsonl`, one line per segment:

```
{"instance_id": "audio_001", "user_id": "ann1", "schema": "audio_segmentation", "start": 1.5, "end": 4.25, "duration": 2.75, "label": "speech", "media": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"}
```

and `rttm/ann1.rttm`, one file per annotator:

```
SPEAKER SoundHelix-Song-1 1 1.500 2.750 <NA> <NA> speech <NA> <NA>
```

One file per annotator because an RTTM file is one reference, and two people's
segments in one file read as overlapping speech. The recording name is the media
file's name without its extension. `potato import -f rttm` reads the file back,
as model suggestions rather than answers (see `importing-existing-work.md`).

**An item nobody annotated is not in the export.** I ran a three-image study,
annotated two and advanced past the third, and every one of the eleven vision
formats wrote two images. The third appears in none of them, not even as an
entry with an empty annotation list. That matters for detector training, where
images with no objects are the negatives, and it matters for anyone reconciling
counts: a study of N items exports the number of items somebody actually marked,
not N. Every format says so in its warnings and names the items, so read them —
this is the one case where the count you get and the count you expected differ
for a reason that is nobody's mistake.

**Take masks from an export, not from `user_state.json`.** The stored form is
an internal one: the mask lives in a `_data` label as a JSON string whose `rle`
is row-major with `size` as `[height, width]`. COCO's RLE is column-major, so
reading the raw file with pycocotools conventions gives a transposed mask that
looks plausible and is wrong — a stroke of mine came back at [289,0,321,399]
instead of [390,180,473,200]. The `coco` exporter does the conversion, so
`annToMask` on its output is correct.

**A composite scheme's answer arrives as a JSON string, one level in.** Types
that record a structure rather than a label store the whole answer under a
single `(schema, schema)` label, so the `jsonl` export nests it as a string.
Measured on `code_review` and `text_edit`; the geometry schemes do the same
thing through a `_data` label, as the mask note below describes:

```json
{"instance_id": "t1", "user_id": "r@example.com",
 "labels": {"review": {"review": "{\"verdict\": \"request_changes\", \"comments\": [...]}"}}}
```

A consumer has to `json.loads` the inner value before it is data. Worth knowing
before you write the analysis script, and worth checking on your own schemes:
which of them land as a label and which land as a blob is decided by the type,
not by anything in your config.

The vision and linguistics formats are the reason to ask early: a researcher who
says "we'll train a detector on this" wants `coco` or `yolo`, and a task designed
without that in mind can produce geometry that does not survive the conversion.

## Formats by field

The 2.12 formats below are all run the same way. They read `user_state.json`
from disk, so the server can be stopped, and `--option key=value` carries the
options:

```bash
python -m potato.export --config config.yaml --format <name> --output ./export/ --option key=value
```

Each was driven on a small project with hand-seeded `user_state.json` files
(or a Potato example with the same), and the file names and columns quoted here
are what came out. Several only work on projects made by the matching
`potato import -f <format>`, because the importer is what creates the item
fields and scheme names the exporter looks for. Where that applies it says so.

### Reliability and deposits

**`reliability`** writes `reliability.csv` and `reliability.md`, one row per
question:

```
schema,level,alpha,ci95_low,ci95_high,percent_agreement,units,coders,pairable_values
sentiment,nominal,0.407,-0.333,0.6,55.556,3,3,9
issues,masi,0.485,-0.25,0.485,50.0,2,3,6
severity,ordinal,0.843,-0.333,0.843,33.333,3,3,9
```

Krippendorff's alpha with a percentile bootstrap over items. The level follows
the type: `radio` and `select` nominal, `likert` ordinal, `number`, `slider` and
`vas` interval, `multiselect` and `hierarchical_multiselect` MASI. `--option
bootstrap=` and `--option seed=` change the resamples (1000 and a fixed seed).
Two traps. First, `units` counts only items that at least two coders answered with
something: `issues` shows 2 of 3 items because the third had no box ticked by
anyone. Second, a handful of items gives a useless interval. Three items gave
`[-0.333, 0.6]`, and on 2.12.1 the export's warnings count the resamples that
had no variation: "alpha was undefined (no variation) in 313 of 1000 bootstrap
resamples; the interval uses the other 687", once per question, with the same
note in `reliability.md`. (2.12.0 logged one `float division by zero` warning
per such resample instead, about 300 lines.) Report the interval only on a
study big enough for a resample to contain both labels.

**`data_package`** wraps the CSV export in a Frictionless Data Package v2:
`annotations.csv` plus `datapackage.json`, whose resource carries a Table Schema.
Types are inferred from the values: `sentiment.Negative` came out `boolean` and
`severity.4` (a `likert`) `integer`. A column takes its question's `description`
with the label in brackets. No `enum` constraint appeared on any column of the
test study, so do not count on the package to enforce the label set. **`psych_ds`** writes
`dataset_description.json` and
`data/study-ReviewStudy_table-annotations_data.csv`: the task name with
everything but letters and digits removed, which is how a Psych-DS validator
wants keyword values. Both are the CSV underneath, so the sparse
column-per-label shape and the missing item text in the next section apply to
both. Hand the data file over with the package.

### Annotation interchange

**`web_annotation`** writes one `web_annotations.jsonld`, a W3C
`AnnotationCollection`: a span is a `TextQuoteSelector` refined by a
`TextPositionSelector`, an image region a `FragmentSelector` (`xywh=pixel:`) or
`SvgSelector`, and a radio, multiselect or text answer a `TextualBody` on the
whole item. An item's target is its `url` field if it has one, otherwise
`urn:potato:<task>:<id>`; `--option base_iri=https://x.org/i/` gives
`https://x.org/i/<id>` instead. Local images are written as project-relative
paths with a warning, and `--option media_base_url=` makes them absolute. A
structured answer (tiered annotation, rubric) is left out and counted in the
warnings.

**`iiif_annotations`** is for projects made with `potato import -f iiif`. It
writes `annotations/<canvas>.json`, one `AnnotationPage` per annotated canvas,
and a `manifest.json` copy with each page referenced. A box on a 400x300 image
under an 800x600 canvas came out as `#xywh=200,300,200,120`, scaled to the
canvas. Without `--option base_url=` the page ids are relative paths, which a
viewer resolves only when the manifest is opened from that folder.

**`page_xml`** is for projects made with `potato import -f page_xml`. It
reopens the imported copy and writes it to `page_xml/<source path>` with only the
corrected lines changed. A corrected line loses its recogniser `conf` and its
`Word` elements, which no longer match the text; `--option keep_words=true`
keeps them. A line nobody annotated keeps its machine text and its `conf`, so an
unreviewed line is still marked by the confidence it came with.

**`tei`** writes `<user>/tei/potato.xml`, a folder per annotator. Each item is a
`<p xml:id="r02">`; a span is `<rs type="Claim">`, or the element itself when
the label is `persName`, `placeName`, `orgName`, `geogName`, `name`, `date` or
`time`. Spans that cross cannot nest, so the later one goes into
`<standOff>` as `#string-range(r02,5,10)` and the export warns.

### Two-stage studies: `pre_annotation`

`pre_annotation` turns one study's answers into the next study's
`pre_annotation.predictions_file`, so raters in stage 2 open each item with the
stage-1 answer filled in and review it.

```bash
potato export --config stage1/config.yaml --format pre_annotation --output stage2/data/
```

`python -m potato.export` takes the same flags. The export wrote `predictions.json` and a `README.txt` that holds the block to
add to stage 2's config:

```yaml
pre_annotation:
  enabled: true
  predictions_file: data/predictions.json
  allow_modification: true
```

The file is `{item_id: {scheme: value}}`. With three annotators on a `span`
scheme, two giving a claim the stance `for` and one `against`, all ticking
`hedged`, it held

```json
{"1": {"evidence": [{"attributes": {"hedged": true, "stance": "for"}, "end": 34, "name": "claim", "start": 0}]}}
```

so span attributes travel when the annotators agree on them. `--option
source=majority` is the default and the only source I ran. The exporter's
docstring lists `consensus` (answers that reach `agreement_threshold`) and
`annotator:<user id>` (one person's answers), `--option ties=first` (take the
first of tied answers; `skip` leaves them out) and `--option schemas=a,b`. The schemes in stage 2 need
the same names and labels. A type the format cannot write is left out with a
warning: `mqm (error_span)` was, and the stage-2 file for an `error_span` review
is written by hand (`building-the-ui.md`). Stage 2, started with that file as its `predictions_file`, returned the span
from `/api/spans/1` with `"attributes": {"hedged": true, "stance": "for"}` and
`"prelabel": true`. The labeling engine's
`static` source reads the same file (`labeling-engine.md`); I did not run that.

### Linguistics

`flextext`, `toolbox` and `igt` need an `interlinear_gloss` scheme. They write
one file per annotator, `<user>.flextext` and `<user>.txt`, and `igt.txt` plus
`igt.tex` (gb4e `\gll`, `\glt`, categories in `\textsc`). Toolbox lines:

```
\ref latin_1
\tx    Puella        rosam        amat.
\mb    puell -a      ros  -am     ama  -t
\ge    girl  -NOM.SG rose -ACC.SG love -3SG
\ps    n             n            v
\ft The girl loves the rose.
```

A word whose segmentation and gloss do not line up is written as stored and
counted in a warning. The words are stored under `word`, `morphemes` and `gloss`;
a hand-built state that uses another key for the surface form exports an empty
`\tx` line without complaint.

### Camera traps and sound

The camera-trap exports find the boxes in the first `image_annotation` scheme,
the triage in a `radio` with an `empty` label, and the species in a `multiselect`
named `species`: what `potato import -f megadetector` builds. Other names go in
`--option box_scheme=`, `triage_scheme=` and `species_scheme=`.

- `megadetector` writes `megadetector_reviewed.json` (format 1.4), one entry per
  reviewed image, for one annotator (the first by user id unless `annotator=` names one).
- `camtrap_dp` writes `deployments.csv`, `media.csv`, `observations.csv` and
  `datapackage.json`. `media.csv` lists every image (8 in the test) while
  `observations.csv` has rows only for the reviewed ones (3). Coordinates, a
  contributor, a sampling design and a capture method are not things Potato
  knows, and the export lists each as a warning; `--option contributor=`,
  `sampling_design=`, `capture_method=`, `timezone=+HH:MM`, `title=` and
  `license=` fill what they can.
- `darwin_core` writes `occurrence.csv`, one row per animal with a scientific
  name. `basisOfRecord` is `MachineObservation` for a model's identification the
  reviewer left alone and `HumanObservation` otherwise.

All three warn on an image triaged `empty` that still has a box, and keep the
box. Deleting it is the reviewer's decision.

`raven` and `audacity_labels` need a `spectrogram_annotation` scheme and write
one file per reviewed recording, `site_a_0600.selections.txt` and
`site_a_0600.labels.txt`. A recording nobody reviewed gets none. A box with a
time range and no frequencies goes into Raven as 0 Hz to the Nyquist frequency
(`Low Freq (Hz)` 0, `High Freq (Hz)` 11025 for a 22050 Hz item), so the box
claims the whole band; set `sample_rate` on the item or `max_freq` on the scheme
or the export warns that High Freq is empty.

### Maps, 3D and tracking

- `geojson` writes `geojson/<item>.geojson`, a FeatureCollection in EPSG:4326
  with `item_id`, `user_id` and `schema` added to each feature's properties.
  `--option layout=single` gives one `geo_annotations.geojson`.
- `geo_overlap` writes `geo_overlap_summary.csv`, `geo_names.csv`,
  `geo_name_counts.csv` and a GeoJSON and PNG heat map per label. `cells=`,
  `cell_size=`, `extent=min_lon,min_lat,max_lon,max_lat`, `group_by=label|text`
  and `schema=` shape it. Typed names are lower-cased before they are counted:
  "the Burr" and "The burr" were one name used by 2 participants.
- `kitti_3d` writes `label_2/<scan>.txt` per cloud and, for a sequence,
  `label_02/<item>.txt`. Only cuboids are written; a `point_3d` is dropped with a
  warning. The 3D fields are in the camera frame, so each item needs its
  calibration, and the 2D box is clipped to the image only when the image size
  is known: pass `--option image_width=1242 --option image_height=375`.
- `video_points` writes `video_points.json` and `video_points.csv`, one row per
  mark from `point_marks` and per keyframe of a point track, with `x` and `y` as
  fractions of the picture. Per its docstring, `--option interpolate=true` adds
  a row for every frame between a track's keyframes; I ran the plain export. A study with no points fails with `No video
  points to export` rather than writing empty files.
- `scene_graph` writes `scene_graphs.json` and `relations.csv` for the relations
  between `video_annotation` tracks, and `scene_graph_frames.jsonl` with
  `--option per_frame=true`.
- `affect_trace` writes `affect_points.csv` and, when a trace was recorded,
  `affect_trace.csv`; see `modalities.md`.
- `mot` writes `<item>/gt/gt.txt` and `<item>/seqinfo.ini` for image sequences
  and for `video_annotation` tracks. Two keyframes at frames 0 and 30 gave 31
  rows, interpolated, 1-indexed. Rows need the video's pixel size, and a remote
  video URL has none. On 2.12.1 the export then fails with "Nothing was
  written." and the reason; pass `--option width=1280 --option height=720
  --option fps=30`. (2.12.0 reported success with no files and one warning.)

### Networks and cultural domains

`ego_network` writes `egos.csv`, `alters.csv`, `edges.csv` and
`graphml/<user>__<item>.graphml`. Alter names are left out and the files carry
`a1`, `a2`; `--option export_names=true` adds a `name` column. `egos.csv` has a
`complete` column and an `incomplete_reason` such as `Ties between them: 0 of 3
pairs answered`, while `density` is still computed, treating pairs never asked
about as no tie. Filter on `complete` before you report density.

`cultural_domain` reads `free_list`, `triad_test` and `card_sort` answers, from
items and from phase pages, and writes `freelist_items.csv`, `salience.csv`
(`smith_s`, `sutrop_csi`), `pilesort_cooccurrence_<scheme>_<item>.csv`,
`pilesort_informants_<scheme>_<item>.csv` and `pilesort_pairs.csv`. Items are
lower-cased and trimmed by default, so "Apple", "apple" and "Banana " merge;
`--option normalize=false` and `--option synonyms=<csv of variant,canonical>`
change that. Consensus needs `--option consensus_schemes=<names>`.

### Volumes

`swc` writes each skeleton traced with the `volume_annotation` `skeleton` tool as
an SWC file. `--list-formats` describes it that way; I did not trace a skeleton,
so the file layout and the units are unchecked here.

`volume_nifti` and `dicom_seg` need `pip install "potato-annotation[volumes]"`
(`dicom_seg` also highdicom). Without it the export fails with `Cannot export:
needs pip install 'potato-annotation[volumes]'`. `dicom_seg` copies the patient
and study modules from the source series, so the file carries the series'
identifying data.

### Spectra, structures, microscopy and signals

`peak_table` (`peak_picking`), `chemistry` (`chemical_structure`, and
`viewer_selection` on a `molecule`), `microscopy`, and `interval_label`,
`bids_events` and `edf_annotations` (`interval_label`) were each run on 2.16.3
against one annotator's answers. `modalities.md`, under "Spectra, molecules, sky
cutouts, microscopy and signals", gives the files and columns each wrote. Two
need extras at export time: `chemistry` grades `answer_field` and fills InChIKeys
only with `[chemistry]`, and `microscopy` writes its OME-Zarr label images only
with `[microscopy]`.

## The CSV columns

Columns are derived from what was **stored** rather than from what the config
declares. One row per annotator per item, with a column per scheme-and-*label*:

```
instance_id,user_id,sentiment.Negative,sentiment.Positive,severity.Moderate,issues.Price
r03,alice@x.com,Negative,,Moderate,Price
r02,alice@x.com,,Positive,,
```

That is one column per label an annotator actually chose, not one column per
scheme. A three-label `radio` becomes three sparse columns and there is no
`sentiment` column anywhere in the file, so the first thing anyone does with a
Potato CSV is coalesce them. Warn whoever receives it: a researcher who opens
it expecting one column per question reads the file as broken. Driven on
six schemes and three annotators, 23 rows came out as 17 columns.

Three consequences:

- A scheme nobody answered has no column, so an empty export is evidence about
  the annotations rather than about the exporter.
- A label nobody chose has no column either, so the column set is not stable
  across two runs of the same study.
- After a scheme is renamed mid-study, the columns carry the **old** name, and
  keep carrying it. See `after-annotators-start.md`.

Spans arrive as one `<scheme>._spans` column holding a JSON array of
`{schema, name, title, start, end, id, target_field, text}` objects — the
offsets and the words they cover, sliced server-side, so the two cannot
disagree:

```
[{"schema": "evidence", "name": "Evidence", "start": 23, "end": 39,
  "target_field": "body", "text": "price I expected"}]
```

**The item is not in the export.** csv, tsv and jsonl carry `instance_id`,
`user_id` and the answers, and nothing else: not the annotated text, not the
image URL, not the fields you never displayed. Verified on a study whose items
carried `body`, `photo`, `sku` and `batch`. None of the four appears in any of
the three. Whoever gets the CSV has labels keyed by `instance_id` and has to
join back to the data file to find out what was labelled, so hand over the data
file with it. `parquet` is the exception.

### The parquet export

`parquet` writes **several** files rather than one, and reshapes the
annotations:

| | `csv` / `tsv` / `jsonl` | `parquet` |
|---|---|---|
| Files | `annotations.<ext>` | `annotations.parquet`, `items.parquet`, `spans.parquet` |
| The items | absent | `items.parquet`, every field, displayed or not |
| A `radio` scheme | one sparse column per label used | one column holding the chosen label |
| A `multiselect` | one column per label used | one list column |
| Spans | JSON blob in `<scheme>._spans` | `spans.parquet`, one row per span |

Both families add a `phase_responses` file when `export_include_phase_data` is
on, so a parquet handover is four files against csv's two.

So the "keep a condition label out of the annotator's view without losing it"
trick works, but only through `parquet` or by joining the data file back on
`instance_id`.

**Open the file before you hand it over.** A composite widget is one scheme
holding several answers, and the column it produces depends on how the widget
stored them. Both families agree, and the shape is worth knowing before the
analyst asks:

| Scheme | Stored as | Columns |
|---|---|---|
| `multirate`, `constant_sum`, `soft_label` | one entry per row or option | `reasons.Population`, `reasons.Intervention`, … |
| `hierarchical_multiselect` | one entry, comma-joined | `topics.selected_labels` holding `Annotation,People,Experts` |
| `ranking` | one entry, comma-joined in rank order | `priority.rank_order` holding `Cost,Agreement,Accuracy` |
| `image_annotation` and the other geometry types | one entry, a JSON blob | `uibox._data` |

The joined ones need splitting before anything can be counted. The hierarchical
list also carries every ancestor of each leaf an annotator ticked, so a count of
`Annotation` includes everyone who chose something inside it.

```python
import pandas as pd
print(pd.read_parquet("annotations.parquet").head())
```

`head()` on the file you are about to send is the check. It costs a minute and
it is the last point at which a column carrying the wrong thing is still cheap
to fix.

## Consent and survey answers

```yaml
export_include_phase_data: false        # the default
export_include_annotation_changes: false
```

Phase responses — consent, pre-study, post-study surveys — are excluded from
exports unless you turn them on, and they are usually where the demographics and
the free-text sit. That default is doing real work. Turning it on is a decision
to move identifiable answers into a file people will pass around, so make it
deliberately and say so in the handover.

**They arrive as a second file, not as extra columns.** Turning the key on adds
`phase_responses.csv` (or `.jsonl`) beside `annotations.csv`, long-format, one
row per answer:

```
user_id,phase,page,sequence,schema,label_name,value
alice@x.com,consent,consent,0,consent_agree,I agree,I agree
alice@x.com,poststudy,poststudy,0,task_clarity,4,4
alice@x.com,poststudy,poststudy,1,comments,text_box,alice poststudy comment
```

"Here is the CSV" is two files once this is on, and the second one is the one
carrying the demographics. Name that file explicitly when you hand the study
over; a filename nobody was told about is one that gets left behind.

The admin API's response tells you which way it went: `num_phase_responses` and
`num_phase_responses_excluded` are both in `stats`, and one of them is always
zero.

From 2.13.1 a survey-only study does not boot. `validate` refuses a config
with no annotation scheme, and a `phases.order` with no annotation phase. Give
the study one item and a radio with a single label, such as `Finish`, and list
`annotation` last in `phases.order`. Do not use `pure_display` for that item:
it saves nothing, so the item never completes and Next returns the same page.
On 2.13.1, with `export_include_phase_data: true`, `csv` wrote
`phase_responses.csv`, with the prestudy answer as
`U1,prestudy,prestudy,0,age,number,33`, and `annotations.csv`, with the item as
`i0,U1,Finish`. `jsonl` wrote the same pair. Without the key, `csv` wrote only
`annotations.csv` and warned `1 phase/survey responses were found but NOT
exported. Set 'export_include_phase_data: true'`.

On 2.12.1 the same study needed no item. With the key set, csv, tsv and jsonl
wrote `phase_responses` alone. Without it the export wrote nothing, and its
error named the key.

`export_include_annotation_changes` adds the revision trail: every answer an
annotator moved off, with timestamps. Useful for studying how people decide,
much larger, and not what anyone means by "the data".

## Agreement

The export holds answers. Agreement is computed on request, from the admin
API:

```bash
curl -H "X-API-Key: $(cat admin_api_key.txt)" localhost:8000/admin/iaa
```

Per scheme it reports the `kind` it inferred and the metrics that follow from
it. The `kind` is inferred from the schema type, so a rating stored as a `radio`
is scored as unordered — `assignment-and-agreement.md` has the table, and it is
worth checking before quoting a number at anyone.

## What has and has not been checked

Against Potato 2.12.0 (`5b1ec643`; the tree these runs used matched the release
in every file under `potato/`). On 2.12.1 (`49c1be61`) the three changed
behaviours above were re-run: `reliability` and `mot` through their exporter
classes, the survey-only export with and without `export_include_phase_data`.
On 2.13.1 (`ab18c251`) the survey-only study was re-run in a browser with its
`Finish` item, then exported with `csv` and `jsonl` with and without the key;
`tsv` was not re-run. Both `validate` and `potato start` refused the config
with no annotation scheme.
Run on 2.12.0, with the files read back:
`web_annotation`, `data_package`, `psych_ds`, `reliability`, `tei` (inline and
`standOff`), `iiif_annotations` (from an imported one-canvas manifest),
`page_xml` (from the `htr-line-correction` example), `flextext`, `toolbox`,
`igt`, `megadetector`, `camtrap_dp`, `darwin_core` (from `camera-trap-review`),
`raven`, `audacity_labels` (from `bioacoustics-boxes`), `geojson`, `geo_overlap`
(from `dialect-map`), `kitti_3d` (from `kitti-cuboids`, single cloud), `mot`
(video tracks), `ego_network`, `cultural_domain` (free list and pile sort), and
`csv` and `tsv` on a phase-only study. All stored answers were seeded by hand
into `user_state.json` in the shape the exporter reads, not produced by
annotating in a browser.

Not run: `volume_nifti` and `dicom_seg` past the missing-extra error (the test
environment had no nibabel), `kitti_3d` on a point-cloud sequence, `mot` on an
image sequence, `triad_test` and consensus output of `cultural_domain`,
`geo_overlap` on a `classify_region` scheme (`geo_regions.csv`), the multi-annotator
file names of `raven` and `audacity_labels`, `psych_ds` and `data_package` with
phase answers on, `parquet` (pyarrow was not installed), and the six formats
`experiments.md` covers.

Option names taken from the exporters' docstrings and not passed: `annotator=`
(megadetector, tei, raven, audacity_labels), `layout=single`, `extent=`,
`group_by=`, `schema=`, `cell_size=`, `consensus_schemes=`, `consensus_choices=`,
`synonyms=`, `normalize=`, `title=`, `license=`, `contributor=`,
`sampling_design=`, `capture_method=` and `timezone=`. The `label_02` sequence
folder of `kitti_3d` is from the same source.
