---
max_turns: 10
allowed_tools: [Agent, Read, Glob, Grep, Skill]
tags: [agent, behaviour]
---

Use the developer-plugin:code-reviewer agent, in the foreground, to review this Go function. Do not create files.

```go
func Load(path string) string {
	b, _ := os.ReadFile(path)
	return string(b)
}
```
