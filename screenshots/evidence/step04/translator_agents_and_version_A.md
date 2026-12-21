# Antigravity Translation Agents & Minimal Version A Prompts

## .agents/agents/translator-fr.md

```markdown
---
name: translator-fr
description: Translates English text to French. Step 1 of the English loop and Step 2 of the Hebrew loop.
model: flash
tools: []
subagent:
  workspace_mode: inherit
  isolation: context
---
Translate the text you receive from English to French. Output only the translation.
```

## versions/A/translator-fr.md

```text
Translate the text you receive from English to French. Output only the translation.
```

## .agents/agents/translator-he.md

```markdown
---
name: translator-he
description: Translates French text to Hebrew. Step 2 of the English loop and Step 3 of the Hebrew loop.
model: flash
tools: []
subagent:
  workspace_mode: inherit
  isolation: context
---
Translate the text you receive from French to Hebrew. Output only the translation.
```

## versions/A/translator-he.md

```text
Translate the text you receive from French to Hebrew. Output only the translation.
```

## .agents/agents/translator-en.md

```markdown
---
name: translator-en
description: Translates Hebrew text to English. Step 3 of the English loop and Step 1 of the Hebrew loop.
model: flash
tools: []
subagent:
  workspace_mode: inherit
  isolation: context
---
Translate the text you receive from Hebrew to English. Output only the translation.
```

## versions/A/translator-en.md

```text
Translate the text you receive from Hebrew to English. Output only the translation.
```
