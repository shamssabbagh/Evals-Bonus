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
