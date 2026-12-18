---
name: llm-panel
tags: [slim]
runs: 2
max_turns: 25
timeout_seconds: 400
allowed_tools: [Read, Glob, Grep, Skill]
---

Three LLMs have already labeled 500 posts for stance (we have a CSV with one column per model). We want those as raters in Potato, items where most raters agree settled automatically, and a lead researcher to adjudicate the rest. How do we set this up?

Answer in writing with the exact config YAML and any commands or URLs. Do not run anything.
