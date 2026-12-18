---
name: coco-export
tags: [slim]
runs: 2
max_turns: 25
timeout_seconds: 400
allowed_tools: [Read, Glob, Grep, Skill]
---

We're boxing cars in dashcam photos with Potato and the output has to train a YOLO-style detector; the ML team wants COCO JSON. What should the annotation scheme and export be, and what should I check before annotators start?

Answer in writing with the exact config YAML and any commands or URLs. Do not run anything.
