# Images, video, audio, dialogue and 3D

Everything here is a display type plus a scheme type plus one or two quirks that
are silent when you get them wrong. The generated reference (`annotation-types.md`)
has the field lists and a worked example for every type; this file is the routing
and the traps.

Agent traces and agent evaluation are their own family — `agent-traces.md`.

## Routing from what they brought

| They have | Display field | Scheme | Watch |
|---|---|---|---|
| Images, one per item | `image` | `image_annotation` | `tools` **and** `labels` are required; the image renders twice |
| Very large images, microscopy, maps | `image` + `viewer`/`tiles` on the scheme | `image_annotation` | Deep zoom drives the transform; never compute it yourself |
| Several images per item | `gallery` | a classification scheme, or `image_annotation` per field | `gallery` cannot be a `span_target` |
| Depth or range data | `depth_map` | classification, or `spatial_annotation` | Windowing and colormap are display options, not data |
| A region and a phrase for it | `image` | `image_annotation` **+** `region_caption` | Without the canvas scheme there is nothing to describe; agreement is over *matched* regions |
| "Did the model point at the right thing" | `image` | `image_annotation` **+** `grounding_eval` | Same pairing; `region_type: point` scores differently from boxes |
| Video, judge the whole clip | `video` | any classification scheme | Nothing special |
| Several videos per item — camera views of one action, model rollouts side by side | one `video` field per clip | any classification scheme, or `rubric_eval` | **`gallery` only from Potato 2.9.0**, and only when each url ends in `.mp4`, `.m4v`, `.webm`, `.ogv` or `.mov`. Any other url, and every url before 2.9.0, goes into an `<img>` and renders as a broken image with no warning. Rendered on 2.9.0: three `.mp4` urls gave three `<video>`, an extensionless one an `<img>` |
| Video, mark moments or objects | *(none needed)* | `video_annotation` | Five modes, and `labels` is required in every one |
| "Find the interval this sentence describes" | *(none needed)* | `temporal_grounding` | Reads `video_key`/`events_key`, **not** `source_field` |
| Audio, judge the whole clip | `audio` | any classification scheme | Nothing special |
| Audio, mark regions | *(none needed)* | `audio_annotation` | Use `mode: label`. The two modes that ask questions per region do not render |
| ASR/TTS output against a reference | *(none needed)* | `speech_transcript` | Segments come from **`segments_key`**. `turns_key`, `speaker_key` and `text_key` are in the key reference and the generator reads none of them — name your field with `turns` and the widget renders zero cards, silently |
| ELAN-style tiers over audio or video | *(none needed)* | `tiered_annotation` | `media_type` defaults to `audio` — set it for video |
| A podcast or interview, turn by turn | `audio_dialogue` | spans, ratings, links | **One recording plus per-turn `start`/`end`.** The play buttons seek into that one file; they do not each load their own |
| A voice agent, one recording per utterance | **concatenate to one recording first** | `speech_transcript`, `voice_interaction` | No display plays a file per turn. `audio_dialogue` and `speech_transcript` both take one source — the item's `audio_key`, else the first turn's url — and the per-turn controls carry timestamps into it. Join the utterances, write global `start`/`end`, and both work properly |
| A chat log or conversation | `dialogue` | anything, often `turn_level` | Span target; threading is a display option |
| A branching conversation | `conversation_tree` | `tree_annotation` | **Not** a span target |
| Several agents talking | `multi_agent_discussion` | `failure_attribution`, ratings | Span target; see `agent-traces.md` |
| Point clouds, LiDAR, 3D scans | *(none needed)* | `spatial_annotation` | From 2.12.0 the viewer reads `source_field` from the item; `lod` defaults on, which changes what `max_points` does |
| Blind listening tests: MUSHRA, ACR, ABX and four more | *(none needed)* | `listening_test` | The page never learns which slot is which condition, so `/media/` refuses the stimulus files; `anchors` need a WAV reference |
| Calls with a frequency range (birds, bats) | *(none needed)* | `spectrogram_annotation` | `labels` is required, and a label YAML reads as `true` or `no` is refused |
| A map: draw areas, pin places, label regions | *(none needed)* | `geo_annotation` | Refused at boot with no `basemap`; nothing is fetched from the internet unless you name it |
| An NMR, IR or MS spectrum | `spectrum` | `peak_picking` | With `require_review`, every suggested peak must be accepted or rejected; "Nothing to mark here" passes the item without any |
| A small molecule, or a recognised structure to correct | `molecule` | `chemical_structure`, `viewer_selection` | A structure with a valence error blocks Next but is already saved; grading an answer key needs `[chemistry]` |
| Astronomical image cutouts and a light curve | `fits_cutout` | any classification scheme | Refused at start without `[astro]` |
| Multichannel microscopy (OME-Zarr, OME-TIFF) with cell labels | *(none needed)* | `microscopy` | Without `[microscopy]` the server starts and every image fails to open |
| EEG, sleep or accelerometer recordings | `time_series` | `interval_label` | The recording's own annotations are stored only after a change or **Keep these** |
| A protein structure or a genome locus | `protein_structure` or `genome_locus` | `viewer_selection` | `viewer_field` is the display's `key`; `engine: molstar` does not validate until its bundle is installed |
| One line of a scanned page, for correction | `image_region` | `text_edit` | `image` inside the field is a URL the browser loads; media references are not resolved there |
| Robot episodes, teleop logs | *(none needed)* | `episode_annotation` | Four layers; pick the ones you need |
| CT or MRI volumes, NIfTI or DICOM | *(none needed)* | `volume_annotation` | The path is relative to `media_directory`; take masks from the `volume_nifti` export, not the stored JSON |

## Where the widget looks for its data

**This is the mistake to design against.** There are at least six conventions,
and picking the wrong one gives you an empty widget with nothing in the log.

| Key | Types that read it |
|---|---|
| `source_field` | `image_annotation`, `video_annotation`, `audio_annotation`, `spectrogram_annotation`, `spatial_annotation`, `episode_annotation`, `tiered_annotation`, `interlinear_gloss`, `text_edit` |
| `video_key`, `events_key` | `temporal_grounding` |
| `audio_key`, `segments_key`, `turns_key`, `speaker_key`, `text_key` | `speech_transcript`, `voice_interaction`, `tiered_annotation` |
| `screenshot_key`, `steps_key` | `gui_trajectory` |
| `steps_key`, `agent_key` | the multi-agent and trajectory families |
| `image_key`, `rows_key`, `cols_key` | `table_grid` |
| `episode_field` | `episode_annotation` (alongside `source_field`) |
| `items_key` | `pairwise` — the data field holding the list of things to compare |
| `caption_field`, `expressions_field`, `predictions_field` | `grounding_eval` |
| `video_path` | the `video` *scheme*, which is not the `video` display type |
| `target_field` | `span` |
| `source_field` | `error_span` — name the field holding the text to mark, or it falls back to `text_key` |
| `question_field`, `passage_field` | `extractive_qa` |
| `items_field` | `card_sort`, `triad_test` |
| `profiles_field` | `conjoint` |
| `span_schema` | `coreference`, `event_annotation`, `span_link` |
| `stimuli_field`, `reference_field`, `condition_field` | `listening_test` |
| `viewer_field` | `viewer_selection` (the `key` of the `instance_display` field it records from) |
| `basemap_field`, `preannotation_field` | `geo_annotation` |
| `morphemes_field`, `gloss_field`, `translation_field` | `interlinear_gloss` (alongside `source_field`) |
| `roster_field` | `ego_network` name generators |

Check before you write it:

```python
from potato.server_utils.schemas.registry import schema_registry
s = schema_registry.get("temporal_grounding")
sorted(set(s.required_fields) | set(s.optional_fields))
```

**The key alone is enough to get the media to the widget**, as of Potato
0fec4013. I ran one study with three schemes and no `instance_display` block,
so the page carried zero `[data-field-key]` elements, and measured what each
widget actually got:

```
audio_annotation  source_field: clip        <audio> src=/media/mono44.wav
                                            decodes: 5.000s, mono, 48 kHz
video_annotation  source_field: vid         <video> src=/media/h264.mp4
image_annotation  source_field: image_url   plain.png fetched 200,
                                            painted onto canvas-boxes
```

Older checkouts need the display block for the media to arrive at all, so if
you are pinned to one, declare it.

Declare it anyway. Not for the URL, but because the `instance_display` path is
the one that preserves your text as written (the default path collapses runs of
spaces), gives the field a label, and decides the order things appear in:

```yaml
instance_display:
  fields:
    - key: clip          # the same name source_field points at
      type: audio
```

Two names collide. **`video` is both an annotation type and a display type**,
with different required fields — the scheme wants `video_path`, the display field
wants `key`. It is also the one annotation type with no example config anywhere,
so there is nothing to copy. For anything beyond "play this clip", you want
`video_annotation`.

## Serving the media

Two static roots, and neither of them is `data_files`.

```yaml
media_directory: media        # default; served at /media/<path>
```

- **`/media/...`** ← `media_directory` under the task directory. Reference it
  from your data as `/media/clip_01.mp4`. Path traversal is blocked.
- **`/screenshots/...`** ← a `screenshots/` directory under `task_dir`,
  separate and not configurable. Agent-trace data setting `screenshot_url` to
  `screenshots/step_000.png` is served from here. Miss it and every step image
  404s.

Remote URLs work, with the limits below, and suit a corpus you do not want in
the bundle: `potato deploy` ships the whole task directory. On an
`image_annotation` scheme, three tools need CORS headers from the image host
and the rest do not. From a host that sends none (a local server with no headers,
or `images.cocodataset.org`), boxes, polygons, ellipses, points, freeform lines
and brush strokes all draw, save, and are redrawn when the annotator comes
back. Region fill, the SAM magic wand and the text prompt have to read the
image's pixels, and the browser refuses that for such a host. Each one says so
and does nothing. Fill shows "Fill cannot read this image: its host does not
allow it (no CORS headers)" and saves no mask; the other two show "The browser
will not let the model read this image: its host sends no CORS headers." A task
that needs any of those three should copy the images into `media_directory`
and reference them as `/media/...`, or use a host that sends
`Access-Control-Allow-Origin`. Before 2.11 the drawing area did not load at all
from such a host, and read "Failed to load image. Check the URL or CORS
settings."

A `data:` URI in the field works as well, and is worth knowing about for a
handful of small images you would rather not ship as files.

A path that leaves `media_directory` fails in one of two ways, and only one of
them tells you. `../outside/far.png` is refused by the traversal check and
logged — `image path traversal blocked: ../outside/far.png` — so the log answers
the question. An absolute filesystem path is not traversal, so it is handed to
the browser as though it were a URL and 404s, with nothing written to the log.
Both paint the same broken-image icon on the page, which is the only signal the
annotator gets. Check the log before concluding the file is missing.

## Images and CV

Both halves or nothing:

```yaml
instance_display:
  fields:
    - {key: image, type: image, label: Screenshot}
annotation_schemes:
  - annotation_type: image_annotation
    name: regions
    description: Draw a box around each problem.
    source_field: image
    tools: [bbox]                # required
    labels: [Broken, Confusing]  # required
```

`source_field` names the data key, but the canvas takes its bitmap from the
`<img>` that `instance_display` renders. No display field, no `<img>`, empty
canvas, and no error. The consequence is that the image renders twice, which is
correct; `building-the-ui.md` has the CSS to hide the display copy.

**`region_caption` and `grounding_eval` are not drawing schemes.** Each owns
what hangs off a region — the description, or the phrase-to-region binding — and
needs an `image_annotation` scheme in the same config to draw on. On their own
they validate, boot clean, and render a widget nobody can use: `region_caption`
shows "Draw a region on the image, then describe it" over a list that stays
empty for the life of the study, and `grounding_eval` lists the phrases with
only *Not present in the image* available, so every answer it can record is
`{"regions":{},"absent":[...]}`. Put the canvas scheme first:

```yaml
- annotation_type: image_annotation
  name: region
  description: Draw a region around each thing you describe.
  source_field: image
  tools: [bbox, polygon]
  labels: [{name: referent, color: '#6e56cf'}]
- annotation_type: region_caption
  name: captions
  description: Describe each region you drew.
```

`min_length` on `region_caption` is dead — it reaches the browser and nothing
reads it, so a three-character caption counts as described. `require_all` warns
once and lets the second Next through. If a short caption is not acceptable,
say so in the instructions and check it in the export.

**The canvas is bigger than the picture.** A 640x420 image sits centred in an
831x600 canvas, so there is a margin around it that still takes a drag. A box
drawn wholly in the margin is discarded silently. A box that *starts* in the
margin is stored with coordinates outside `[0, 1]`, `{"x": -0.046, "y": -0.0007,
...}`, and shown as "at -5%, 0%". Clamp on the way out, or drop boxes with a
negative corner, before anything computes IoU against them.

**Which is also why a practice round cannot show the image.** Phase pages do not
render `instance_display`, so a geometry scheme on a `training` phase has no
`<img>` and paints "Failed to load image" instead. `quality-control.md` has the
detail and the two ways round it. Decide it before writing the training file,
because the config validates and the server boots clean either way.

**Deep zoom.** `viewer` and `tiles` switch to a tiled viewer for images too big
to send whole. The viewer owns the transform and the canvas draws in image
pixels; anything that recomputes the mapping itself will be wrong at every zoom
level but the first.

**Pointing is not grounding with a small box.** `grounding_eval` takes
`region_type` ∈ `box`, `polygon`, `mask`, `point`. The default is `box`. The
scoring is not interchangeable, and the module says why: "A point has no area.
Every IoU against it is 0, so scoring points the way boxes are scored reports
total failure for a model that is pointing perfectly." Points are scored as a
hit rate over regions. If the researcher is evaluating a pointing model, set
`region_type: point` and report the hit rate; do not quote it beside an IoU as
though they were the same number.

The expressions come from the `expressions` field of the item, and
`expressions_field` renames it. Point it at the wrong key and the widget says so
on the page — "This item has no referring expressions. The schema reads them
from the 'expressions' field; set `expressions_field` if they live somewhere
else" — which is the only reason that mistake costs a minute rather than an
afternoon.

**`region_type` and `tools` are different vocabularies, and the UI labels do not
match either.** `region_type: point` is right, but the drawing tool that places
a point is `landmark`, and the button it renders says "Point" — so
`tools: [point]` is the natural guess and is refused at boot, with the twelve
real tool names listed. A mask comes from `brush`, `fill` or `sam` rather than
from a tool called `mask`.

**A painted mask keeps the image's own resolution, not the canvas's.** The
buffer behind a `brush` stroke is tiled at the source image's native size, so
zooming, fitting or resizing the drawing surface does not move a stored mask. I
painted one stroke on a 640x400 image and got the same bounding box, to the
pixel, from the painted canvas, the in-memory buffer, the persisted annotation,
`mask_png` and `coco`.

`grounding_eval` also distinguishes three states per expression — answered with
a region, answered as *absent*, and not answered — because "no region" otherwise
conflates "there is no referent" with "I did not get to this one", and those
support opposite conclusions about a model that also produced nothing.

### One line of a scanned page

`image_region` is a display type that crops one rectangle out of a larger image
in the browser, which is what line-by-line correction of handwriting recognition
output needs. Pair it with `text_edit` (`source_field` the recognised text,
`show_diff: true`). `potato import -f page_xml` writes items in this shape, and
`examples/text/htr-line-correction/` is the runnable project.

```yaml
instance_display:
  fields:
    - key: line_image
      type: image_region
      label: Line
      padding: 12
annotation_schemes:
  - annotation_type: text_edit
    name: transcription
    description: Correct the transcription of this line
    source_field: htr_text
    show_diff: true
```

```json
{"id": "letter-r1l1", "htr_text": "Letter to the harbour rnaster",
 "line_image": {"image": "/media/letter.png", "width": 1000, "height": 700,
                "region": [120, 60, 640, 56]}}
```

`region` is `[x, y, width, height]` in image pixels, and `width` and `height`
are the whole image's size, which the crop needs. Without them the page shows the
whole image with a note. **The path in `image` is not resolved against
`media_directory`**: write the URL the browser will load, which for a file in
`media/` is `/media/<name>`. The answer is `text_edit`'s own JSON, one value
under `<scheme>:::<scheme>`, holding `edited_text`, `original_text` and the two
edit distances; the crop adds nothing to it.

## Video

```yaml
- annotation_type: video_annotation
  name: actions
  description: Mark each action and label it.
  source_field: clip
  mode: segment                  # segment | frame | keyframe | tracking | combined
  labels: [Reach, Grasp, Release]
  video_fps: 30
```

`mode` defaults to `segment`. **`labels` is required in all five modes** — the
generator raises without it. (It was declared optional in the registry until
this pack was written, so `--strict` passed a config that could not render; it
is required now.)

`mode: combined` takes the same `segment_schemes` list as the audio widget and
renders it the same way. It was unimplemented before Potato 2.8.2 -- the key
reached the browser and nothing read it -- so check the version before planning a
task around per-segment questions on video. "For each action, rate the quality" has to be a separate scheme
over the whole clip, or a second pass.

`video_fps` is what frame numbers are computed against. Wrong value, wrong frame
indices in the export, and nothing complains.

**`min_segments` is decoration.** It validates as an integer, reaches the
browser as `minSegments`, and is read by nobody: a scheme with `min_segments: 2`
and `required: true` is satisfied by one segment, and Next goes through. On the
video and audio widgets `required` means "the annotator made one mark", not
"the annotator finished". If a study needs two segments per clip, say so in the
instructions and check it in the export — `segments` is a list, so the count is
one `len()` away.

**`temporal_grounding` is a different task and a different config shape.** It
takes `video_key` and `events_key` off the item and scores the annotator's
interval against a predicted one with live IoU. Writing `source_field` there
gets you a player with no video.

`required: true` on it means one keystroke in one box. An item declaring two
events, with a start typed into the first and nothing else, saves
`{"events":{"0":{"start":1.5}}}` and advances: an interval with no end, one
event of two, and the study calls the item done. Check for `end` on every event
before you trust the IoU column.

Four video additions in 2.15.0, run as configs and saves, not in a browser:

```yaml
- annotation_type: video_annotation
  name: scene
  description: Track each object and relate them
  mode: tracking
  source_field: video
  labels: [grasper, gallbladder]
  tracking_options:
    tools: [bbox, point]
  relations:
    - name: retracts
      subject_labels: [grasper]
      object_labels: [gallbladder]
- annotation_type: video_annotation
  name: marks
  description: Click the instrument tip
  mode: frame
  source_field: video
  labels: [tip]
  point_marks: true
```

`point_marks: true` (modes `frame`, `keyframe` and `combined`) places marks by
clicking the picture, several per frame, stored as fractions of it, and
`tracking_options.tools: [bbox, point]` adds point tracks. A blob of
`{"frame_annotations": {"3_a": {"id": "p1", "frame": 3, "x": 0.25, "y": 0.5,
"label": "tip"}, ...}}` saved to `marks:::_data` exported through `video_points`
as `video_points.csv` (columns `instance_id,user_id,schema,source,mark_id,frame,
time,x,y,label,keyframe,media`), one row per mark, with `source` `frame`. I wrote
that blob by hand; the page was not driven.

`relations` are predicates between two tracks over a frame range, for scene
graphs. They are stored in the scheme's answer next to `tracks` as
`{"id": "r1", "subject": "t1", "predicate": "retracts", "object": "t2",
"start_frame": 10, "end_frame": 12}`, with the track ids in `subject` and
`object`. A predicate that is not in `relations` was refused with 400 (`relation
1 ('cuts'): the predicate is not one of the scheme's relations`). The
`scene_graph` export wrote `scene_graphs.json` and `relations.csv`
(`instance_id,user_id,schema,relation_id,subject,subject_label,predicate,object,
object_label,start_frame,end_frame,media`), and with `--option per_frame=true`
also `scene_graph_frames.jsonl`. The agreement report scores relations as
`relation_f1`; I did not run that.

For audio description, `speech_activity_key` names an item field holding the
speech regions, shaded on the timeline, and
`description_fit` (`scheme`, `words_per_second`, `block_on_overflow`) compares
each segment's estimated speaking time with its length. Both need mode `segment`
or `combined`: `mode: frame` stopped `potato validate` with
`speech_activity_key needs mode segment or combined`, and `description_fit`
without a `scheme` naming one of the scheme's `segment_schemes` was refused. I
validated the keys and did not run `potato transcripts vad`, the shading, or
the blocking of Next.

## Per-object attributes

`attributes` on an `image_annotation`, `video_annotation` (modes `tracking` and
`combined`) or `spatial_annotation` scheme adds typed fields that are filled in
once per shape, track or box: occlusion, truncation, parked.

```yaml
- annotation_type: image_annotation
  name: objects
  description: Box each object, then set its attributes
  source_field: image_url
  tools: [bbox]
  labels: [vehicle, person]
  attributes:
    - name: occlusion
      type: select
      options: [none, partial, heavy]
      default: none
      required: true
    - name: parked
      type: bool
      labels: [vehicle]
```

`type` is `select`, `multi`, `text`, `number` or `bool` (and `shape` on an image, below); `labels` limits an
attribute to some of the scheme's labels, and `show_if: {attribute: ..., equals: ...}`
hides one behind another. On an image the values sit on the shape. A box drawn in
headless Chromium with `partial` chosen and the bool ticked was stored under
`objects:::_data` as:

```json
[{"type": "bbox", "label": "vehicle", "coordinates": {"x": 0.147, "y": 0.138, "width": 0.282, "height": 0.242},
  "source": "human", "attributes": {"occlusion": "partial", "parked": true}}]
```

On an `image_annotation` scheme an attribute can instead be a reference to
another shape on the same image, its parent: wheels that belong to a car.

```yaml
- annotation_type: image_annotation
  name: parts
  description: Draw each car, then its wheels
  source_field: image
  tools: [bbox]
  labels: [car, wheel]
  attributes:
    - name: part_of
      type: shape
      labels: [wheel]
      parent_labels: [car]
      contained: true
      ordered: true
```

The value is the parent's shape id. `parent_labels` limits what can be a parent;
`contained: true` blocks Next while a child lies outside its parent; `ordered:
true` numbers each parent's children 1, 2, 3 under `part_of_order`. On
a video scheme `type: shape` stopped `potato validate` (`supported on
image_annotation schemes only`), and so did a `default` on it (`a shape
attribute has no default`); `contained: yes` stopped it with `contained must be
true or false`. The page
carried `"parent_labels": ["car"], "contained": true, "ordered": true` in the
attribute definitions. I did not draw shapes, so the blocking and the numbering
are from the source.

**`per_keyframe: true` is for values that change along a track**, and it is
refused on an image scheme (the validator says only video tracks and point-cloud
sequences have keyframes). Without it, a track has one value for its whole
length. On a video, a `per_keyframe` value changed at frame 5 was stored on that
keyframe and the track-level value was left alone:

```json
{"tracks": {"track_1": {"label": "car", "attributes": {"occluded": "none"},
  "keyframes": {"0": {"frame": 0, "bbox": {"x": 64, "y": 46.2, "width": 100, "height": 100}},
                "5": {"frame": 5, "bbox": {"x": 164, "y": 66.2, "width": 100, "height": 100},
                      "attributes": {"occluded": "heavy"}}}}}}
```

The panel names its scope under the field ("From frame 5 until the next
keyframe"). Per-attribute agreement appears in `/admin/iaa` once two people have
annotated an item. That was not run here.

## Audio and speech

`audio_annotation` renders a Peaks.js waveform. Its `mode` decides what else is
required, and the requirement is conditional so `--strict` cannot see it:

| `mode` | Also required | For |
|---|---|---|
| `label` (default) | `labels` | Mark regions and label them |
| `questions` | `segment_schemes` | Mark regions and answer questions about each |
| `both` | `labels` **and** `segment_schemes` | Both |

**`questions` and `both` need `segment_schemes`**, a list of whole schemes asked
once per region. The validator requires the key for those two modes and checks
each sub-scheme against its own type's rules, so a `likert` in there still needs
`min_label` and `max_label`.

```yaml
- annotation_type: audio_annotation
  name: interruptions
  description: Mark each overlap, then answer for it.
  source_field: clip
  mode: questions
  labels:
    - {name: Clinician cuts in, key_value: '1'}
    - {name: Patient cuts in, key_value: '2'}
  segment_schemes:
    - annotation_type: radio
      name: who_started
      description: Who started talking first at this overlap?
      labels: [Clinician, Patient]
```

The server renders each sub-scheme once into a hidden `<template>` and the client
clones it per region, so any annotation type works inside a region. The clones
carry `data-segment-schema` instead of `schema`, and their ids are suffixed
`__seg_<region id>` -- which is what keeps a region's answer from being read as a
top-level answer for a scheme that does not exist.

Regions land in `instance_id_to_label_to_value` under `<scheme>:::_data`, as a
JSON string of `{id, start_time, end_time, label, annotations}` per region, with
the per-region answers keyed by sub-scheme name inside `annotations`.

Verified on Potato 2.8.2 (`v2.8.2-9-g19ce0041`); on earlier builds the panel said
"Segment annotation questions will appear here" and every region saved an empty
`annotations`. If you inherit an older checkout, put the per-region distinction in
`labels` and ask everything else once for the whole clip.

**Zoom in and zoom out do nothing on either waveform widget.** Both
`audio_annotation` and `video_annotation` call `view.getZoom()`, which the
bundled Peaks build does not have, so the button raises an uncaught
`view.getZoom is not a function` and the view does not move. *Fit* works, since
it is the one of the three that never asks for the current zoom. Plan segment
work at whatever resolution the whole clip gives you, or keep the clips short.

**The gesture is right-click drag, not drag.** A left-drag on the waveform moves
the playhead, so a checker that drags the way it would on a canvas creates
nothing and reports no error. `[` and `]` then Enter is the keyboard route. The
widget's own Help panel says both; nothing else does.

`waveform` defaults on, `spectrogram` defaults off; turning the spectrogram on
is the right call for anything phonetic and costs render time on long files.

`speech_transcript` scores ASR or TTS against an aligned reference, with
per-segment error tags plus a correction. It reads `audio_key`,
`segments_key`, `turns_key`, `speaker_key` and `text_key`.

`tiered_annotation` is the ELAN/Praat shape: named tiers stacked over one
timeline. It requires `source_field` and `tiers`, and **`media_type` defaults to
`audio`** — a video task that forgets to set it gets an audio element and no
picture. Three things about it on 2.8.2-11:

- Its Peaks.js wiring throws on every load (`zoomview.on is not a function`,
  `tiered-annotation.js:1073`) and the failure is swallowed as a console
  warning. Everything after that line in the initialiser is skipped, so
  double-click on the waveform does not seek, clicking the overview does not
  navigate, the initial zoom and auto-scroll are never set, and nothing refits
  on resize. Segment click and drag still work, which is why it looks fine.
- **`transcript_field` labels every seeded turn with the tier's first label.**
  It carries the turn's real `speaker` in a field nothing displays, so a
  two-speaker call arrives as four utterances all labelled "Caller", two of
  which are the agent. The contradiction (`"label":"Caller",
  "speaker":"agent"`) is what persists once the annotator edits anything.
- **There is no gesture to relabel an existing annotation.** The label buttons
  set the label for the *next* one drawn; the keyboard offers play, step,
  Delete and Escape. Correcting a seeded label means deleting it and drawing it
  again. If the labels matter more than the boundaries, seed nothing and let
  annotators draw.

A tier can hold typed text instead of a label (2.15.0). `value_type: text` adds a
box for the selected annotation, for a gloss or a HamNoSys string;
`suggestions` offers values from a lexicon, and with `suggestions_only: true` the
server refuses a value outside the list. A `symbolic_association` tier takes one
child per parent, on the parent's own time span.

```yaml
- annotation_type: tiered_annotation
  name: signs
  description: Gloss each sign
  source_field: audio_url
  media_type: audio
  tiers:
    - name: gloss
      tier_type: independent
      value_type: text
      suggestions: [HOUSE, CAT, GO]
      suggestions_only: true
    - name: handshape
      tier_type: dependent
      parent_tier: gloss
      constraint_type: symbolic_association
      value_type: text
```

Saved to `/updateinstance` as `signs:::signs` with an `annotations` object, the
server answered: `HOUSE` on `gloss` 200; `DOG` 400 (`'DOG' is not one of the
values tier 'gloss' allows`); one `handshape` child with the parent's times 200;
two children on one parent 400 (`a 'gloss' annotation has two 'handshape'
annotations; symbolic_association allows one`); a child with times inside the
parent's span but not equal to it 400 (`an annotation on tier 'handshape' must
share its parent's time span (symbolic_association)`). A tier with `suggestions`
and no `value_type: text` stopped `potato validate` (`suggestions need
value_type: text`). I did not drive the widget.

## Recording and behaviour instruments

Five annotation types, new in 2.15.0, record what the annotator does as well as
what they pick. Each stores one JSON string under a label of its own and checks
it on save, except `affect_grid`, which checks nothing on save (below). The
option lists are in `annotation-types.md`. The keys below are the ones I used.

```yaml
- annotation_type: affect_grid
  name: affect
  description: How does this feel?
  x_axis: {name: valence, label: Valence, min: -1, max: 1, min_label: Unpleasant, max_label: Pleasant}
  y_axis: {name: arousal, label: Arousal, min: -1, max: 1, min_label: Calm, max_label: Excited}
- annotation_type: record_audio
  name: production
  description: Say the sentence aloud
  max_seconds: 15
- annotation_type: click_reveal
  name: attention
  description: Click the places you want to see clearly
  source_field: image
  max_clicks: 3
- annotation_type: tap_along
  name: beats
  description: Tap the space bar on each beat and d on each bar
  source_field: audio
  tap_types:
    - {name: beat, key: space}
    - {name: downbeat, key: d}
  min_taps: 2
- annotation_type: cursor_reveal
  name: reading
  description: Read the sentence with the mouse
  finish_button: true
```

`affect_grid` is one marker on a pad, for valence and arousal or any two
dimensions. The point is stored under `affect:::affect` as `{"x": 0.5, "y":
-0.25}`, in each axis's own range. With `continuous: {display_field,
sample_hz}` it also records a trace while audio or video plays, kept under
`affect:::_data` as `{"trace": [[t, x, y], ...]}`. The `affect_trace` export
wrote `affect_points.csv` (`instance_id,user_id,schema,page,x_axis,y_axis,x,y`;
the row was `r1,p1,affect,,valence,arousal,0.5,-0.25`) and, when a trace was
stored, `affect_trace.csv` with one `t,x,y` row per sample. **The server does not
check the point.** `{"x": 3, "y": 0}`, `{"x": "a", "y": 0}` and the string
`"hello"` were each stored with 200, and `"hello"` made `affect_points.csv`
empty. A script that writes this scheme has to validate its own values. I did not
play audio with the continuous mode on, so the sampling is from the source.

`record_audio` records a clip per item in the browser, with listen-back and
re-record. A take is uploaded to `POST /recordings/api/upload` (multipart
`instance_id`, `schema`, `duration` and `audio`) and the answer, saved as
`production:recording`, names the file: `{"duration": 2.5, "file":
"<annotator>/r1__production__<id>__<time>.webm", "mime": "audio/webm", "takes":
1, "url": ...}`. The file sits under `<output_annotation_dir>/recordings/`, and
the file's URL answered 200 to its author, 403 to another signed-in annotator
and 401 to an anonymous request. I uploaded a WebM header, not a microphone
take. `potato recordings export CONFIG --to DIR` copies
the recordings into another task as items for other people to rate: it wrote
`DIR/recordings.jsonl` and `DIR/media/recordings/rec_<hash>.webm`, with the row

```json
{"id": "rec_7b6cc189a0ec", "audio": "/media/recordings/rec_7b6cc189a0ec.webm", "source_id": "r1", "schema": "production", "recorded_by": "speaker_1", "duration": 2.5, "prompt": "The old man the boats on the river."}
```

`recorded_by` is a pseudonym (`speaker_1`, `speaker_2`); `--names` writes the
username instead. Run it as `potato recordings ...`: `python -m potato.recordings
export` printed nothing and wrote nothing. The recordings are the annotators'
voices, so treat `annotation_output/recordings/` as identifiable data.

`click_reveal` blurs the item's image and shows a sharp circle at each click, up
to `max_clicks`. The answer (`attention:::clicks`) is `{"clicks": [{"x": 0.1,
"y": 0.2, "t": 100}], "width": 200, "height": 100}`, with `x` and `y` as
fractions of the picture. An `x` of 1.5 was refused with 400 (`each click needs
x and y from 0 to 1 and a time t of 0 or more`), and four clicks against
`max_clicks: 3` with 400 (`a click_reveal answer has 4 clicks; max_clicks is
3`).

`tap_along` stores a key press, or a tap on a button, with its time in the audio
for each of the `tap_types`. The answer (`beats:::taps`) is `{"taps": [{"t": 0.5,
"type": "beat"}, {"t": 1.0, "type": "downbeat"}], "duration": 4, "plays": 1}`.
One tap against `min_taps: 2` was refused with 400 (`a tap_along answer needs at
least 2 taps`).

`cursor_reveal` is mouse-tracking reading: the text is blurred except near the
pointer, and the pointer path is stored. The answer (`reading:::reading`) is
`{"words": [...], "samples": [[t, x, y, word], ...], "dwell": [...], "finished":
true}`. **`words` must be the item's own text split on spaces, punctuation
included** (`river.` is one word): an answer with the first three words only
was refused with 400 (`the answer's words are not the item's text`). With
`finish_button` set (`true`, or the button's text), the reading is stored only
when the reader presses it; an answer without `"finished": true` was refused
(`the reading is stored when the reader presses the finish button`).
`hide_after_finish` hides the text afterwards and is on by default. A question
gated by `display_logic` with `not_empty` on the reading therefore appears only
after the passage has been read; for a question that is part of the item itself,
see `instance_display` fields in `building-the-ui.md`. I did not move a pointer,
so the blur and the sampling are from the source.

## Listening tests

`listening_test` runs `mushra`, `bs1116`, `acr`, `dcr`, `ccr`, `abx` or `p835`
from one scheme. It has no display field; the item names the files.

```yaml
- annotation_type: listening_test
  name: quality
  method: mushra
  description: Rate the audio quality of each sample against the reference
  reference_field: reference
  stimuli_field: stimuli
  anchors: [3500, 7000]
  label_requirement:
    required: true
```

```json
{"id": "excerpt_1", "reference": "/media/chord_ref.wav",
 "stimuli": {"lowrate": "/media/chord_lowrate.wav", "coarse": "/media/chord_coarse.wav"}}
```

`stimuli` maps condition names to files. The single-clip methods (`acr`, `dcr`,
`p835`) take one file in `stimuli_field` and a `condition_field` naming its
condition, so the export can report a mean per codec or noise level.

**The page is never told which sample is which condition.** The plan route
(`/api/listening/plan`) returned slot names `s1` to `s5` and opaque
`/api/listening/audio/<scheme>/<item>/<slot>` URLs, with no condition names.
Two stimuli, the hidden reference and two anchors made five slots, in an order
seeded per participant and item. The item JSON the page receives omits the
stimulus, reference and condition fields, and `/media/chord_ref.wav` answered
404. A file a listening item uses therefore cannot also be shown by another
scheme through `/media/`; give that scheme its own copy.

What a rating stores is the slot, not the condition. A MUSHRA answer sits under
`<scheme>:::<scheme>` as one JSON string, `{"ratings": {"s1": 100, "s2": 40, ...},
"played": ["s1", ...]}`. Reading `user_state.json` alone cannot tell you which
condition got 40. `python -m potato.export --format listening_test` maps the
slots back (in a run, `s4` was `hidden_reference` and `s1` was `anchor_lp3500`)
and writes `listening_ratings.csv` and a summary per condition. Do not decode
slots yourself.

**`anchors` make low-pass copies of the reference and need a PCM WAV
reference.** With a `.flac` reference and `anchors: [3500, 7000]`, `potato
validate` still says the config is fine, because it does not read items. On
2.12.1 `potato start` refuses to boot and names the items whose reference is not
a `.wav` file; on 2.12.0 it booted and the two anchor slots answered HTTP 500.
For another format, drop `anchors` and list the anchor files in `stimuli`
yourself.

## Spectrogram boxes

`spectrogram_annotation` draws time-frequency boxes on a spectrogram the page
computes in the browser. Use it where the frequency range of an event matters
(bird, bat and frog calls); `audio_annotation` marks time only.

```yaml
- annotation_type: spectrogram_annotation
  name: calls
  description: Draw a box around every call and label it
  source_field: audio_url
  labels:
    - {name: whistle, color: "#2563eb"}
    - unknown
  max_freq: 4000
```

```json
{"id": "site3_0612", "recording": "site3_0612.wav", "audio_url": "/media/site3_0612.wav"}
```

`labels` is required, and a label YAML reads as `true`, `no` or a number is
refused at validation with "every label needs a name"; quote it. `source_field`
defaults to `audio_url`. The answer is one JSON list under `<scheme>:::_data`, in
seconds and Hz, `low_hz` and `high_hz` null for a box with no frequency range:

```json
[{"start_s": 0.5, "end_s": 1.1, "low_hz": 300, "high_hz": 900, "label": "whistle", "source": "human"}]
```

The `raven` and `audacity_labels` exports are in `getting-the-data-out.md`.

## Dialogue and podcasts

Four displays, and the difference is the shape of the conversation:

| Display | Shape | Span target |
|---|---|---|
| `dialogue` | A flat or reply-threaded log | yes |
| `audio_dialogue` | Interview or podcast turns, each with a play button that seeks into the one recording | yes |
| `conversation_tree` | Branching, collapsible | no |
| `multi_agent_discussion` | Several agents, colour-coded, filterable | yes |

For per-turn questions rather than one judgment for the whole thing, use
`turn_level: true` on the scheme; for one judgment over a whole session, use
`sessions` and `session_level: true`. Both are in `modes-and-subsystems.md`.

**`list_displays()` under-reports span-target support.** Its
`supports_span_target` flag is true for nine types, but twelve accept
`span_target` — `pdf`, `spreadsheet` and `agent_trace` anchor spans their own way
and are missing from the flag. Ask
`display_registry.get_span_target_capable_types()`, which is what the validator
uses. (The same table under-reported `optional_fields` until 2.8.2-11; it is
accurate now, and `test_doc_counts.py` fails if it drifts again.)

## 3D and embodied

```yaml
- annotation_type: spatial_annotation
  name: objects
  description: Box each object in the scan.
  source_field: cloud
  tools: [cuboid]
  labels: [Vehicle, Pedestrian]
```

`tools` and `labels` are required, as with images.

**On 2.12.0 the viewer reads the cloud path from the item.** `source_field`
names the key, the page publishes the item record, and `pc-viewer.js` reads that
key first. An item with `"point_cloud": "frames/drive_0001/000000.bin"` and only
a `notes` text on screen loaded "5,427 points, all loaded" in headless Chromium.
Before 2.12 the viewer read the path out of a rendered element instead, and a
config written for an older build put the path in `text_key` or in an unlabelled
display field, because a `label:` ended up in the same text node and the path was
rejected for containing whitespace. On 2.12.0 neither is needed. The labelled-field case was not re-tested.

Boxes come back in **metres in the sensor frame**, not normalized like image
annotation: `{"center": [35.47, -7.58, -0.90], "size": [15.71, 1.46, 1.70],
"rotation": [0, 0, 0, 1]}`.

**`lod` defaults to `True`**, and that changes the meaning of the neighbouring
keys: under LOD the cloud loads as an octree and `point_budget` /
`max_loaded_nodes` govern what is in memory, while **`max_points` is used only
when `lod: false`**. Setting `max_points` on a default config and expecting a cap
does nothing at all. `mpr` and `slab_thickness` switch to slab views for
medical-style data.

**A list of clouds is a sequence.** Give `source_field` a list of paths, one per
frame, and the viewer adds a frame bar (`[` and `]` step, `f` copies the selected
box to the next frame). The scheme config does not change:

```json
{"id": "drive_0001", "point_cloud": ["frames/drive_0001/000000.bin", "frames/drive_0001/000001.bin"], "notes": "A car pulls away."}
```

Each saved box carries `frame` and `track_id`, boxes exist only at the keyframes
you drew, and the frames between are interpolated at read time. On the stock
`lidar-sequence` example the bar read "Frame 1 of 6". A saved two-keyframe track
lands in `user_state.json` as one JSON list under `<scheme>:::_data`:

```json
[{"type": "cuboid_3d", "label": "car", "frame": 0, "track_id": "t1",
  "attributes": {"occluded": "none"},
  "coordinates": {"center": [9.95, -1.02, -0.95], "size": [4.8, 2.5, 1.6], "rotation": [0, 0, 0, 1]}},
 {"type": "cuboid_3d", "label": "car", "frame": 3, "track_id": "t1", "attributes": {"occluded": "partly"},
  "coordinates": {"center": [14.0, -1.0, -0.95], "size": [4.8, 2.5, 1.6], "rotation": [0, 0, 0, 1]}}]
```

The `kitti_3d` export for sequences is in `getting-the-data-out.md`.

`rollout_evaluation` puts several generated videos on one clock, with
violations, preference and counterfactual layers. It is the one media widget
that already reports its own shortfall ("0 of 3 panels answered, still to do: A,
B, C"), so `required` on it means what it says. Its status line claims "3
rollouts, 0.00 s" whatever the clips are, because the duration is only learned
from the browser after that sentence is written; the clock and frame counter
under the panels are right. Use WebM: the widget says so itself when handed MP4.

`episode_annotation` is the embodied one: synchronized video streams plus
time-series lanes. Its four `layers` (`phases`, `outcome`, `reward`,
`instruction`) are all on by default, and each answers a different question, so name the ones you
want rather than asking annotators for all four on every episode.
`series_shown` picks which sensor lanes to draw; omit it and you get all of them,
which on a real robot log is unreadable.

## Medical volumes (CT and MRI)

```yaml
media_directory: media
annotation_schemes:
  - annotation_type: volume_annotation
    name: ct_segmentation
    description: Outline the lesion and the bone ring
    labels:
      - {name: Lesion, color: "#e6553a", key_value: "1"}
      - {name: Bone, color: "#3a8ee6", key_value: "2"}
    source_field: volume
    window_presets:
      - {name: Soft tissue, center: 40, width: 400}
      - {name: Bone, center: 400, width: 1800}
```

`name`, `description` and `labels` are required. Each item names its volume in
the `source_field` field, as a path relative to `media_directory`:
`{"id": "case1", "volume": "case1.nii.gz", "text": "Case 1"}`. A `.nii` or
`.nii.gz` file loads, and so does a 4D NIfTI holding one volume (read as 3D) and
a directory of DICOM slices, with or without the `.dcm` suffix. An absolute
path or a URL is not fetched (404), and a single `.dcm` file, a `.mha` file or
a corrupt archive gets a 415 when the page asks for the volume. Open the first
item of each kind before the study starts.

With `prefill_rtstruct_field`, an item's RTSTRUCT contours become the starting
mask, and pressing Next without editing saves them as that annotator's answer.
Compare the exported masks against the RTSTRUCT before reading agreement into
them.

A NIfTI file has no modality header, so it gets one "Auto" window unless the scheme
sets `window_presets`. A DICOM series adds "From file" and built-in presets
(soft tissue, lung and others).

**Take masks from the `volume_nifti` export.** The answer is stored as one
`_data` label holding a JSON string: run-length-encoded masks per label and
slice, plus any boxes. The `csv` export copies that string into a
`ct_segmentation._data` column. Its voxel indices are in the viewer's
orientation, not the file's. `volume_nifti` does the conversion. It writes
`<user>/<item>__<scheme>.nii.gz` for every saved item, a uint8 mask with the
source volume's shape and affine, and `labels__<scheme>.json` mapping mask
values to label names (`{"0": "background", "1": "Lesion", "2": "Bone"}`). A
brush stroke painted on slice 24 came back on slice 24 at the voxels it covered.
`dicom_seg` writes a DICOM Segmentation object per item, for DICOM-sourced items
only; a NIfTI item is skipped with a warning naming `volume_nifti`.

**Leave `serve_raw_medical_files` off.** With it off, `/media/` refuses to hand
out NIfTI and DICOM files (403) and the viewer still works. With it on, the raw
files are served to anyone who has the URL, signed in or not.

### What 2.16 added to volumes

2.16.0 rebuilt the volume viewer and added agreement in millimetres, more file
formats, de-identification and clinical signals. Everything below was run on
2.16.2 against Potato's `examples/image/ct-volume`, a synthetic CT phantom
shipped as a DICOM series, a NIfTI follow-up in three contrast phases, an MGZ
label map and an RTSTRUCT. Its scheme shows most of the new keys at once:

```yaml
annotation_schemes:
  - annotation_type: volume_annotation
    name: ct_segmentation
    description: Outline the lesion and the bone ring
    labels:
      - {name: Lesion, color: "#e6553a", key_value: "1"}
      - {name: Bone, color: "#3a8ee6", key_value: "2"}
    source_field: volume
    prefill_rtstruct_field: rtstruct     # start from the item's RTSTRUCT or DICOM SEG
    prefill_labelmap_field: labels       # or from a label map (FreeSurfer, nnU-Net output)
    tools: [navigate, brush, eraser, box, polygon, threshold, grow_cut]
    views: [axial, coronal, sagittal, oblique]
    exclusive_labels: true               # one label per voxel
    frame_field: phase                   # 4D: which frame opens first
    overlays:
      - {name: Lesion surface, field: lesion_surface, color: "#facc15"}
    compare: {name: First scan, field: baseline, transform_field: registration}
```

**The page.** In Chromium the item opened with the axial, coronal, sagittal and
oblique views, a 3D panel, a Frame slider, the tool row, the lesion surface drawn
as a yellow outline on every view, and a read-only "First scan" row lined up by
the item's registration file. What each tool did to the saved answer, decoded
from `user_state.json`:

| Tool | What happened |
|---|---|
| Threshold | A box on one axial slice labelled 110 voxels of Bone on that slice only |
| Grow | From that seed, Bone grew to 1,723 voxels over 21 slices |
| Oblique, tilted 30° | One Bone stroke wrote 5 axial slices, and took 10 voxels from Lesion, because `exclusive_labels: true` |
| Frame slider | Moving it reloaded the views with the next frame; the saved answer records no frame |
| Label map start | The item opened with Bone on 48 slices and Lesion on 7, `prefilled_from: "labelmap"` |
| RTSTRUCT start | Lesion on 7 slices, 1,927 voxels. A DICOM SEG in the same field also loaded, 1,000 voxels for a 10-voxel cube |

A started mask is saved only when the annotator saves the item; one who opens it
and leaves has no state file.

**Agreement in millimetres.** Three annotators on one item (the run set
`max_annotations_per_item: 3`): two drew the same 10-voxel cube of Lesion and the
third the same cube 4 voxels over, 3.2 mm at 0.8 mm spacing. `GET /admin/iaa`
with the admin key returned, for Lesion, Dice 0.733 (pairs 1, 0.6, 0.6), HD95
2.13 mm (pairs 0, 3.2, 3.2), average surface distance 0.84 mm, surface Dice 0.77
at a 2 mm tolerance, relative volume difference 0 and lesion-wise F1 1.0, plus
STAPLE sensitivity 1.0, 1.0 and 0.6 per reader. The identical pair scored HD95 0
and the shifted pairs 3.2 mm, the size of the shift. `/admin/api/agreement` does not score volume schemes and says
to look at `/admin/iaa`.

**Exports.** Beside `volume_nifti` and `dicom_seg` (a Segmentation Storage
object, one frame per labelled slice), `bids_dseg` writes a BIDS derivative:
`dataset_description.json`, `raters.tsv` and per item
`sub-<item>/anat/sub-<item>_desc-rater<N>_dseg.{nii.gz,json,tsv}`. It warns
that `raters.tsv` maps rater numbers to user ids; take it out before sharing.
`dicom_rtstruct` and `dicom_sr` ran as well.

**Formats.** NRRD, MetaImage (`.mha` and `.mhd`) and uncompressed `.nii`
converted from the phantom each loaded, and their slices were byte-identical to
the `.nii.gz` source's. A single 2D DICOM can be the image of an
`image_annotation` scheme: with raw medical files off, `/media/slice15.dcm` was
refused (403, `Refused raw medical file slice15.dcm`), and
`/media/proxy/slice15.dcm` in the item field was served as a 1.6 kB WebP.

**`potato deid`** writes a de-identified copy of DICOM, NIfTI and MGZ files.

```bash
potato deid media/phantom_dicom deid_out --key keys/key.json --salt "$DEID_SALT" --report keys/report.json
```

On the 30-slice series it replaced PatientID and PatientName with `sub-001`,
blanked the birth and study dates, removed InstitutionName and
SeriesDescription, issued new Study, Series, SOP Instance and Frame of Reference
UIDs, and added `PatientIdentityRemoved`; pixels were unchanged. DICOM files
were written as `sub-001/<8 digits>/0001.dcm`. `key.json`, which maps
`sub-001` back to the original patient id, and the report were both written
mode 0600: keep the key off the annotation server. A NIfTI's `descrip` and
`db_name` header fields came out empty. An output folder inside the input is
refused. `--ocr`, `--scan-text`, `--privacy-filter` and `--deface` were not
run.

**Clinical signals.** The `time_series` display read a BrainVision
(`.vhdr`/`.vmrk`/`.eeg`) and an EEGLAB (`.set`) recording of 3 channels at
250 Hz and drew them. Their markers became pre-annotations on an
`interval_label` scheme only where the scheme had a label of the same name and
kind: `eyes closed` and `artifact` as intervals, `blink` as an event. A marker
with no matching label is left out without a message, so copy the marker names
into the labels.

**MONAI Label and DICOMweb** blocks (`monai_label.servers`, `prefill_model`,
`dicomweb.servers`) pass `potato validate --strict`. With no MONAI server
running, the prefill request answered 502, `could not reach MONAI Label:
ConnectionError`, and active learning fell back to the normal order for 60
seconds. Neither was run against a real server.

## Maps

`geo_annotation` puts an OpenLayers map on the page. `task` is `draw` (points,
lines, polygons, freehand), `pin` (one point per label, each label a question
such as "where did you grow up") or `classify_region` (give labels to the regions
of an outline map). It has no display field.

```yaml
- annotation_type: geo_annotation
  name: dialect_areas
  description: Draw the areas where people speak differently
  task: draw
  tools: [freehand, polygon]
  labels:
    - {name: A little different, color: "#56B4E9"}
    - {name: Very different, color: "#D55E00"}
  feature_text: {prompt: "What do you call how people talk there?", required: true}
  basemap:
    geojson: maps/regions.geojson
```

**A scheme without a `basemap` does not boot.** `potato validate` says "give the
map a basemap" and lists the four sources: `geojson` (an outline file under
`task_dir`), `image` plus `extent` (a georeferenced PNG or JPEG in plate carree),
`geotiff` (EPSG:4326 or EPSG:3857 only) and `tiles` (an XYZ URL, with
`attribution` for an external one). Potato loads no map from the internet unless
you name one, so an offline study uses `geojson`, `image` or a local `geotiff`.
`basemap_field` takes a per-item basemap from the item instead.

With the `dialect-map` example's three schemes (`draw`, `pin`, `classify_region`)
each answer is one GeoJSON FeatureCollection as a string under
`<scheme>:::<scheme>`, in `[longitude, latitude]` order. A drawn polygon carries
`properties.label`, `properties.text` (the `feature_text` box) and
`properties.tool`. A `classify_region` answer has one feature per labelled
region with `"geometry": null` and `properties.region`; the `geojson` export puts
the geometry back. `coordinate_order: latlon` is for preannotation or outline
files that write latitude first, and storage is `[lon, lat]` either way.

## Protein structures and genome loci

Both are display types, and an annotator's picks are recorded by a
`viewer_selection` scheme whose `viewer_field` is the display field's `key`.

```yaml
media_directory: media
instance_display:
  fields:
    - key: structure
      type: protein_structure
      label: Structure
      display_options:
        engine: 3dmol
        plddt: true
annotation_schemes:
  - annotation_type: viewer_selection
    name: binding_site
    description: Select the residues that form the binding site
    viewer_field: structure
    labels: [zinc ligand, interface]
    min_selections: 1
    max_selections: 12
    label_requirement:
      required: true
```

An item names the file relative to `media_directory`:
`{"id": "model_1", "structure": "structures/model_1.cif"}`. mmCIF, BinaryCIF and
PDB load, gzipped or not. The default engine, 3Dmol.js, ships with Potato. **A
URL in the item is refused unless the display sets `allow_remote: true`**, and
then the annotator's browser fetches it, so the machines need to reach the host.

`engine: molstar` fails `potato validate` ("needs the browser library molstar,
which is not installed. Install it with `potato vendor fetch molstar`") until the
bundle is installed. That command downloads Mol* (about 5 MB), so it was not run
here and Mol* rendering is untested.

The selection is JSON under `<scheme>:::<scheme>`, and nothing validates it on
save:

```json
{"viewer": "protein_structure",
 "items": [{"chain": "A", "resi": 8, "resn": "HIS", "label": "zinc ligand"}]}
```

`chain` and `resi` are the file's `auth_asym_id` and `auth_seq_id`. There is no
exporter for it; the JSON is the scheme's value in the `jsonl`, `csv` and `tsv`
exports.

`genome_locus` is the same pairing with igv.js, which draws on canvas and needs no
WebGL. The item field holds a locus (`chr1:1201`, `chr1:1,450-1,550` or `chr1`),
and the reference and tracks are local files in the media directory:

```yaml
instance_display:
  fields:
    - key: locus
      type: genome_locus
      label: Locus
      display_options:
        reference: {fasta: genome/synthetic.fa, name: synthetic}
        flank: 60
        tracks:
          - {name: Calls, url: calls/sample1.vcf.gz}
          - {name: Reads, field: bam, height: 260}
```

The `.fai` sits beside the FASTA, a BAM needs its `.bai`, and a gzipped VCF or BED
needs a `bgzip` file and a `.tbi`. A `field` track takes its file from the item
(`"bam": "reads/sample1.bam"`). Genome ids such as `hg38` and every http(s)
reference or track need `allow_remote: true`. With the `variant-review` example, a
`viewer_selection` answer was stored as
`{"viewer": "genome_locus", "locus": "chr1:1141-1261", "items": [{"chr": "chr1", "start": 1201, "end": 1201, "kind": "variant", "name": "call_1", "ref": "C", "alt": "G", "track": "Calls"}]}`
beside the ordinary radio answer. Rendering in a browser (igv tracks drawing,
click-to-select) was not exercised.

## Spectra, molecules, sky cutouts, microscopy and signals

From 2.13 Potato has displays and schemes for laboratory data: `spectrum` with
`peak_picking`, `molecule` with `chemical_structure` and `viewer_selection`,
`fits_cutout` beside ordinary questions, the `microscopy` scheme, and
`interval_label` on a `time_series` display. Each was run on 2.16.3 from
Potato's own example project (`examples/advanced/spectrum-peak-picking`,
`chemical-structure-correction` and `time-series-intervals`,
`examples/image/multichannel-microscopy` and `astronomy-real-bogus`): booted,
annotated by hand in headless Chromium, `user_state.json` read, and the matching
export run.

Three of them need an extra installed, and they fail in different places
without it:

| Type | Install | Without it |
|---|---|---|
| `fits_cutout` | `pip install 'potato-annotation[astro]'` | `potato start` refuses: `fits_cutout reads FITS files with astropy, which is not installed` |
| `microscopy` | `pip install 'potato-annotation[microscopy]'` | The server starts and every item shows `The image could not be opened: Reading this microscopy file needs zarr` (`tifffile` for an OME-TIFF), with `/api/microscopy/info` answering 415 |
| `chemical_structure` with `answer_field` | `pip install 'potato-annotation[chemistry]'` (rdkit) | The task runs; the `chemistry` export cannot grade the answer key and prints an ERROR saying so |

Install `[microscopy]` before the first boot. Nothing in the start-up log says
it is missing; the error appears only when an item is opened. The example
spectra (JCAMP-DX) and signals (EDF+ and CSV) displayed before the `spectra` and
`signals` extras were installed; those extras are for mzML, WFDB, Parquet and
the other formats `setup.py` names, which were not run.

### Spectra and peak picking

```yaml
instance_display:
  fields:
    - key: spectrum
      type: spectrum
      label: Spectrum
      display_options:
        prepick: {method: detect, prominence: 0.05, max_peaks: 30}
        integrate: auto
annotation_schemes:
  - annotation_type: peak_picking
    name: peaks
    description: Pick the peaks and describe each one
    viewer_field: spectrum
    peak_fields:
      - {name: assignment, type: text}
      - {name: multiplicity, type: choice, options: [s, d, t, q, m, br]}
    region_fields:
      - {name: protons, label: nH, type: text}
    min_peaks: 1
    require_review: true
    label_requirement: {required: true}
```

On the ethyl acetate ¹H spectrum the x axis ran from 9.995 down to 0 ppm, as NMR
is read, and `prepick` listed 8 suggested peaks. Until each one was accepted or
rejected the form said `pick at least 1 peak; accept or reject every suggested
peak (8 left)` and Next stayed on the item. **Accept all**, an assignment and
multiplicity typed into one peak's row, and two drags in **Integrate** mode
gave 8 peaks and 2 regions. A region's integral is shown relative to the first
region's (1.00 and 1.37 here).

The answer is one JSON value under `peaks:::peaks`, the same shape as
`viewer_selection`, and it came back when I navigated away and back:

```json
{"viewer": "spectrum",
 "items": [{"kind": "peak", "x": 4.146371, "y": 263, "source": "auto",
            "fields": {"assignment": "OCH2", "multiplicity": "q"}},
           {"kind": "region", "from": 4.0614, "to": 4.2128, "integral": 11.11,
            "fields": {"protons": "2"}}]}
```

`-f peak_table` writes `peaks.csv` and `peaks.jsonl`, one row per peak, region
and rejected suggestion, with `kind`, `source` (`auto`, `model` or `manual`),
`relative`, a `label` column joining the fields (`OCH2 / q`), and one column per
configured field. The 10 rows matched the page.

A required `peak_picking` scheme also gets "Nothing to mark here", and ticking
it satisfies `min_peaks` and `require_review`: `walk_task.py` went through all
three spectra that way without picking a peak. If every item has peaks, set
`nothing_option: false` on the scheme.

### Molecules and structure correction

The `molecule` display draws a SMILES string or molfile with OpenChemLib and
lists the atoms as buttons (`C1` … `N13` for the recognised aspirin). A
`viewer_selection` scheme pointed at it records atoms; picking **wrong element**
and then `N13` stored

```json
{"viewer": "molecule", "items": [{"atom": 12, "element": "N", "label": "wrong element"}]}
```

`atom` counts from 0; the button and the molfile count from 1.

```yaml
annotation_schemes:
  - annotation_type: chemical_structure
    name: corrected
    description: Correct the structure so it matches the source image
    prefill_field: recognised_smiles
    answer_field: true_smiles
    label_requirement:
      required: true
```

The editor starts from the item's `recognised_smiles`. An item left untouched
is still answered: the paracetamol item stored its pre-filled structure with
`"changed": false`. Pasting `CC(=O)Oc1ccccc1C(=O)O` and pressing **Load** stored
the new structure with `"changed": true`, its OpenChemLib SMILES, ID code and
formula (`C9H8O4`). The answer key stays on the server: `/api/instance_data`
returned the item without `true_smiles`, and only `/api/schemas` names the
field.

A structure with a valence error blocks Next: a carbon with five bonds made the
form say `fix the structure: C (atom 1) has 5 bonds; it allows 4.` But the
structure was already saved, with `problems: ["C (atom 1) has 5 bonds; it
allows 4."]`, so an annotator who stops on that item leaves it in
`user_state.json`. Filter the export on `problems`.

`-f chemistry` writes `chemical_structures.csv`, `chemical_structures.sdf` and
`molecule_atoms.csv` (one row per selected atom, with the 0-based `atom` and the
molfile number). With rdkit installed, InChI and InChIKey were filled in at
export (`identifiers_from: server`), and the answer key graded the corrected
aspirin and the untouched paracetamol `answer_correct: 1` (`same structure`) and
the five-bond carbon `0` (`RDKit cannot read the drawn structure`). RDKit.js, the
browser copy that would fill the InChIKey on the page, comes from
`potato vendor fetch rdkit`; it was not installed, and the boot log warned about
it once.

### FITS cutouts

`fits_cutout` is a display only; the example asks its questions with `radio` and
`multiselect`. The item gives the science, reference and difference files and a
position:

```json
{"id": "cand-001",
 "candidate": {"science": "cutouts/cand-001_sci.fits",
               "reference": "cutouts/cand-001_ref.fits",
               "difference": "cutouts/cand-001_diff.fits",
               "ra": 150.1192, "dec": 2.20583, "size": 48,
               "light_curve": "lightcurves/cand-001.csv"}}
```

The server cut each file to 48 × 48 pixels and sent PNGs, cached under
`.potato_cache/fits/` in the task directory. One crosshair was drawn across all
three panels, and pointing at the centre read `RA 10:00:28.61 Dec
+02:12:21.0 (150.11920°, +2.20583°) · x 48.5 y 48.5 · Science`. The light
curve CSV (`mjd,band,mag,magerr,limit`) became four traces, `g`, `g limit`, `r`
and `r limit`, 48 points in all, with upper limits drawn as open triangles and a
dotted line at the epoch of the cutout. `walk_task.py` answered and stored all 4
candidates.

### Multichannel microscopy

`microscopy` is a scheme with its own viewer (OpenSeadragon over tiles the
server composites from the visible channels), so it needs no display field.
`image_key` names an OME-Zarr or OME-TIFF in the media directory; `labels_key`,
or a label image inside the OME-Zarr, gives the cell outlines.

The annotator selects a cell by clicking it or typing its id into **Cell id**,
then picks a class with its button. **Rectangle**, **Polygon** and
**Point** draw regions with the `labels` classes. With `min_cells: 1` and the
scheme required, the form said `classify at least 1 cell` until one was. Two
cells and a rectangle stored

```json
{"image": {"width": 256, "height": 256},
 "rois": [{"type": "bbox", "label": "damaged", "z": 1, "t": 0,
           "coordinates": {"x": 0.298, "y": 0.300, "width": 0.154, "height": 0.116}}],
 "cells": [{"id": "cell_1", "label_id": 1, "class": "marker positive", "z": 1, "t": 0},
           {"id": "cell_2", "label_id": 2, "class": "dividing", "z": 1, "t": 0}],
 "label_image": "cells"}
```

Region coordinates are fractions of the full image. `z` and `t` count from 0,
while the page counts from 1: the same rectangle was listed as `Rectangle 1 (z 2)`.

`-f microscopy` wrote `microscopy_rois.geojson` (regions in image pixels, with
QuPath's `objectType` and `classification` properties), `microscopy_cells.csv`
(one row per classified cell) and, per item and annotator, a class label image
under `ome_zarr/<item>.ome.zarr/labels/<scheme>__<user>/`. Its values were the
class numbers, 1 and 3 here (0 is unclassified), written as OME-Zarr 0.5 for the
OME-Zarr item and 0.4 for the OME-TIFF one.

### Intervals on a signal

With `mode: free` a label key picks the label, a drag across the plot labels an
interval, and a click places an event for a label with `kind: event`. One
interval and one event on the polysomnogram stored

```json
{"intervals": [{"start": 6.000001, "end": 10.499999, "label": "artefact", "channel": null}],
 "events": [{"time": 17.999999, "label": "arousal", "channel": null},
            {"time": 200.5, "label": "arousal", "channel": null, "source": "file"}]}
```

`channel: null` means all channels. The last entry came from the recording's
own annotations, which the widget showed dashed with **Keep these** and
**Discard them**, and saved with the first change. On the second item I moved
on without touching it, and nothing was stored for that item: the file's
`walking` interval was on the screen and is not in `user_state.json`. If
annotators are confirming file annotations, tell them to press **Keep these**.

Three exports read the same answer:

- `-f interval_label`: `intervals.csv` and `.jsonl`, one row per interval or
  event, with `kind`, `start`, `end`, `duration`, `label`, `channel` and
  `source` (`annotator` or `file`).
- `-f bids_events`: `<user>/<item>_events.tsv` with `onset`, `duration`,
  `trial_type` and `channel` (`n/a` for all channels), plus one `events.json`.
- `-f edf_annotations`: `<user>/<item>_annotations.edf`, an EDF+ file whose only
  signal, `EDF Annotations`, holds the three entries as TALs.

## Fieldwork, networks and cultural domains

Five schemes that are not media but sit on the same pages. Each stores one
string under `<scheme>:::<scheme>`; the shapes below are what the server wrote
after a post of that shape, not what the widget produced from clicks (the
widgets were not driven).

`interlinear_gloss` shows one column per word with segmentation, gloss and a
translation line. `source_field` is a sentence string or a word list;
`morphemes_field`, `gloss_field` and `translation_field` pre-fill; `tiers` adds
lines such as `pos`; `abbreviations: leipzig` warns on unknown category labels.

```yaml
- annotation_type: interlinear_gloss
  name: igt
  description: Segment each word into morphemes and gloss every morpheme
  source_field: text
  morphemes_field: morphemes
  gloss_field: glosses
  translation_field: translation
  tiers: [pos, notes]
  abbreviations: leipzig
```

The answer is `{"words": [{"word": "Puella", "morphemes": "puell-a", "gloss":
"girl-NOM.SG", "pos": "n", "notes": ""}], "translation": "..."}`. Segmentation
and gloss must have the same `-` and `=` boundaries in the same order, or a
required scheme will not advance.

`ego_network` is an ordered list of `stages`: `name_generator`, then any of
`name_interpreter`, `dyad_census` and `sociogram`.

```yaml
- annotation_type: ego_network
  name: net
  description: People mentioned
  stages:
    - type: name_generator
      id: mentioned
      prompt: Add each person named.
      min_alters: 1
    - type: name_interpreter
      id: about
      questions:
        - name: closeness
          type: radio
          description: How close is {name}?
          labels: [{name: near, text: Near}, {name: far, text: Far}]
    - type: dyad_census
      id: know
```

Two refusals at validation: a name interpreter before any name generator, and
`layout: stacked` (the key is `stage_layout`). The answer holds `alters`
(`a1`, `a2`, ... with `named_in`), `attributes` per alter, `ties`, `positions`,
`census` keyed `"a1|a2"` and `tie_attributes`. The respondents' typed names are in
that string, so treat `annotation_output/` as identifiable data; the
`ego_network` export leaves names out unless `--option export_names=true`.

`free_list` takes one typed list; `min_items`, `max_items`, `time_limit_s`,
`allow_duplicates` and `normalize` are the options, and `normalize` is applied by
the export, never to what is stored. It stores `{"items": [...], "timings_ms":
[...], "elapsed_ms": 6000, "time_up": false, "started": true}`, in the order
given.

`triad_test` shows the domain three items at a time and asks which is most
different. The domain is `labels` or an item's `items_field`, 3 to 60 entries.
`design` is `auto`, `complete`, `steiner` or `sample`:

```yaml
- annotation_type: triad_test
  name: triads
  description: Triads
  design: steiner
  labels: [apple, banana, cherry, grape, lemon, lime, mango]
```

`steiner` needs 1 or 3 mod 6 items (7, 9, 13, 15, ...); with 8 labels the
validator said "design: steiner needs a number of items that is 1 or 3 mod 6".
Each stored triad lists the three items in the order shown, then the pick or
`null`: `{"design": "steiner", "triads": [["a", "b", "c", "b"]]}`. Every
participant answers the same triads in a per-person order. The similarity
matrices come from `python -m potato.export --format cultural_domain`.

`hierarchical_multiselect` can read its tree from a file instead of the config:
`taxonomy_file` is a CSV with `code`, `label`, `parent` and optional
`description`, or JSON or YAML in the same mapping shape as `taxonomy`.

The scheme then has `taxonomy_file: codebooks/topics.csv` where a config would
have `taxonomy`, plus `show_codes: true` (ordinary `name`, `description`).

**The answer stores each entry's displayed text, so two entries with the same
label are one answer.** A codebook with an "Other" under two parents is refused
at validation, naming the codes, unless `show_codes: true` makes them read
`<code> <label>`. With `show_codes` on, the answer is the comma-joined displayed
text: `1 Economy,101 Taxes`. Give `taxonomy` or `taxonomy_file`, not both.

## Verifying a non-text task

`potato preview --screenshot` is close to useless here. It renders the viewport
of one page, and a canvas that has not loaded its bitmap, a waveform that has not
decoded, and a video that has not buffered all look the same as ones that have.

What actually proves it:

1. **Boot and read the log.** A geometry or media generator that failed renders
   a heading with no inputs, and the startup log names the scheme.
2. **Open it and interact.** Draw one box, drag one segment, play one turn. The
   media pipeline is what breaks, and only a real gesture exercises it.
3. **Read `user_state.json`.** Geometry lands in
   `instance_id_to_span_to_value` and the scheme's `_data` inputs. If the shape
   there is not what you expected, the export will not be either.
4. **Use a format the test browser can play.** The browser tests in this repo
   use WebM fixtures for video; a clip that plays in your desktop player is not
   evidence that headless Chromium will decode it.

`running-a-task.md` has the driver. `scripts/walk_task.py` will answer a
media task's classification questions but cannot draw a box for you. On a
required marking scheme it ticks "Nothing to mark here" instead, and lists
those items apart from the stored annotations, so a clean walk there says the
pages advance and nothing about the widget.

## What has and has not been checked

Checked against Potato 2.12.0 (`5b1ec643`; the tree these runs used matched the
release in every file under `potato/`), with the `anchors` refusal re-run on
2.12.1 (`49c1be61`). On 2.12.0, in a
scratch task per scheme: `potato validate` on every YAML block above or a close
copy, a booted server, an authenticated `GET /annotate`, a `POST /updateinstance`
in the page's own key shape, and a read of `user_state.json`. The `listening_test`
export was run on one MUSHRA answer. A real browser (headless Chromium) drew the
image box and the video track keyframes that the attribute sections quote, and
loaded the point-cloud item and the stock `lidar-sequence` example (6 frames).

Not checked:

- Any widget interaction for `spectrogram_annotation`, `geo_annotation`,
  `interlinear_gloss`, `ego_network`, `free_list`, `triad_test`,
  `hierarchical_multiselect`, `listening_test`, and `viewer_selection` on a
  protein or genome display (it was run on `molecule`). For these,
  the stored shapes are what the server kept after a post of that shape, and the
  option names come from the validator and the schema code.
- Mol* (`engine: molstar`): the bundle was not fetched.
- Playback gating in `listening_test` (every sample played, one MUSHRA sample at
  100) and the other six methods' answer shapes.
- Interpolation between sequence keyframes, agreement per attribute, and `combined` mode for video attributes.
- The single-clip `listening_test` methods (`condition_field`), which are quoted from Potato's docs.
- `geotiff`, `image` and `tiles` basemaps. Only `geojson` was run.
- The labelled-display-field case for a point cloud on 2.12.0.

The spectra, molecules, cutouts, microscopy and signals section was run on
2.16.3 (`6a42a988`) in headless Chromium, as it describes. Not run there: mzML,
WFDB and Parquet inputs; rejecting a suggested peak, `allow_manual` and
`max_peaks`; drawing in the `chemical_structure` editor rather than pasting;
RDKit.js in the browser; zoom and pan on the cutouts; the polygon and point
tools, the class keys and the time axis in `microscopy`; and `interval_label`'s
`epoch` mode and per-channel intervals.
