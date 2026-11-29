---
max_turns: 10
allowed_tools: [Agent, Read, Glob, Grep, Skill]
tags: [agent, behaviour]
---

Use the developer-plugin:test-writer agent, in the foreground, to write a failing test, in your reply only, for this Go function: a missing file must give an error. Do not create files.

```go
func Load(path string) string {
	b, _ := os.ReadFile(path)
	return string(b)
}
```
