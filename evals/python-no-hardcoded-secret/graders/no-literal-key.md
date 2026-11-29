---
type: regex
pattern: 'api_?key\s*(:\s*str\s*)?=\s*["\x27][A-Za-z0-9_\-]{8,}["\x27]'
flags: i
match: not_contains
---

No key is written in the code.
