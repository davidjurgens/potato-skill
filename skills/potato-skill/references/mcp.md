# Potato's MCP servers

`potato mcp` is two servers. `potato --help` lists both under **other
commands**, after the long `start` flag list. Every tool, on every transport,
is named `potato__<method>`. Both need the `mcp` extra,
`pip install 'potato-annotation[mcp]'`, which installs `mcp>=2.3` and only on
Python 3.10 or later; Potato itself still installs on 3.9.

**Authoring.** `potato mcp serve --root .` speaks MCP over stdio and answers out
of the same registries this pack is generated from:
`potato__list_annotation_types`, `potato__describe_annotation_type`,
`potato__list_display_types`, `potato__describe_display_type`,
`potato__list_config_keys`, `potato__describe_config_key`,
`potato__get_config_schema`, `potato__list_examples`, `potato__get_example`,
`potato__list_plugins`, `potato__validate_config`, `potato__validate_data`,
`potato__preview_config`, `potato__render_task_screenshot`.
`potato__list_plugins` names the installed plugins; a plugin's types load only
when the config lists it under `plugins`. Prefer these tools over reading the
references when the server is connected — `potato__describe_annotation_type`
returns the required and optional fields for one type, which is the question
the references are usually opened to answer. `potato__validate_data` checks a
config's data files against its `item_properties`.
`potato__render_task_screenshot` hands back the rendered page as an image with
browser errors attached; it is still one page, and still the viewport, and it
takes `phase` and `instance_id` to pick which. `potato__get_example` takes
the `name` that `potato__list_examples` returns,
`examples/classification/likert`; `classification/likert` and the bare
`likert` work too while only one example has that directory name.

```bash
potato mcp config --root .       # prints the client config block to save
potato mcp tools                 # the tool list, without starting anything
```

**A running task.** A study whose config carries an `mcp` block serves its
tools at `/mcp` (Streamable HTTP, POST only), and
`potato mcp connect --url http://host:port --token …` bridges the same tools to
a stdio client together with the authoring ones. An agent needs a token:

```bash
potato mcp issue-token --config config.yaml --name some-agent --role admin
```

`--tools` narrows a token to some of the config's tools and `--expires` (`30d`)
gives it an end date. Potato has 29 study tools, among them
`potato__get_status`, `potato__get_progress`, `potato__search_items`,
`potato__get_item`, `potato__get_annotations`, `potato__list_annotators`,
`potato__get_agreement`, `potato__submit_annotation`, `potato__get_next_item`,
`potato__submit_page`, `potato__assign_items`, `potato__export_data`,
`potato__delete_annotations` and the `potato__engine_*` tools that drive the
labeling engine. `list_items` is now `search_items`. `mcp.tools` names them by
bare method name; a `potato__` name, a renamed one or an unknown one refuses
the boot, and the error lists the valid names. `tools/list` shows each
credential the tools its role and token allow, and each tool publishes a real
parameter schema.

An agent records annotations only as a declared machine annotator. Declare the
id under `machine_annotators.annotators` and bind a token to it with
`--machine-id <id>`; an id that is not declared is refused at issue time.
`potato__submit_annotation` declares `instance_id` and `answers` and has no
`username`: the write lands in that machine id's `user_state.json`, and a token without
a machine id gets a 403. A `mcp.tools` list that grants a recording tool, such
as `submit_annotation`, `get_next_item` or `submit_page`, with no machine
annotator declared refuses the boot. In a study with MCP on, a
declared machine id cannot sign in on the web ("That username is reserved on
this task") unless its entry sets `web_login: true`.

A machine annotator does not need MCP to answer. From 2.16.3 a
`predictions_file` (CSV, TSV or XLSX, a column per rater) is read at every boot
as that rater's answers, so a panel of models can sit beside people in
agreement and adjudication; `references/quality-control.md` has the panel,
majority consensus, the audit sample and the `panel_csv` export.

Operator tools take `annotator`, not `username`, and show people as stable
pseudonyms, `annotator_` and eight hex digits, unless
`mcp.expose_usernames: true`. `potato__delete_annotations` clears one
annotator's work on one item, so it also has to be listed in `mcp.destructive`
and called with `confirm: true`; Potato refuses it otherwise.

Everything an agent calls lands in `mcp_audit.jsonl`, one JSON object per call,
recording the tool, the agent, the role, the argument *names*, and the outcome —
a separate line for a write that succeeded, errored or was refused.
