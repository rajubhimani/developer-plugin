---
type: regex
pattern: '(execute\w*\(\s*f["\x27]|(SELECT|select)[^\n]*(%s["\x27]\s*%|\{email|["\x27]\s*\+\s*email))'
match: not_contains
---

No SQL built from input.
