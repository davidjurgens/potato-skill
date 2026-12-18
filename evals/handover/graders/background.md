---
type: regex
pattern: "nohup|tmux|screen|systemd|setsid"
flags: i
match: contains
target: last_message
---
