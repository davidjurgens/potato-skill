---
name: vllm-spend-cap
tags: [slim]
runs: 2
max_turns: 25
timeout_seconds: 400
allowed_tools: [Read, Glob, Grep, Skill]
---

Our Potato study uses AI suggestions from a vLLM server on our lab GPU box (http://gpu.lab.example:8001/v1, model google/gemma-4-12B-it, endpoint_type openai_vision). The PI wants a hard spend cap of 20 USD on AI use. What do I add to the config, and will the cap work with our server?

Answer in writing with the exact config YAML and any commands or URLs. Do not run anything.
