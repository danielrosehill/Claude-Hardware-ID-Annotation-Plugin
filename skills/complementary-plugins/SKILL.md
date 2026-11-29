---
name: complementary-plugins
description: List and install plugins that complement hardware-id-annotation: hardware-spec-assembly, procurement-tools. Use on "related plugins".
---

# Complementary plugins

Plugins that split a job with `hardware-id-annotation` or hand work to and from it.

| Plugin | Marketplace | What it adds | Repo |
|--------|-------------|--------------|------|
| `hardware-spec-assembly` | `danielrosehill` | Define hardware project BOMs with ESP32-first focus — onboarding captures location/vendors/on-hand gear, then skills for spec creation, live web… | https://github.com/danielrosehill/Claude-Hardware-Spec-Assembly-Plugin |
| `procurement-tools` | `danielrosehill` | Product research and procurement skills with a particular focus on technical specification conformance — does this part actually meet the… | https://github.com/danielrosehill/procurement-tools-plugin |

## Procedure

1. Show the table above. Mark any plugin already installed (`claude plugins list`).
2. For each one the user wants, install it:
   ```bash
   claude plugins marketplace add danielrosehill/Claude-Code-Plugins   # once per machine
   claude plugins install hardware-spec-assembly@danielrosehill
   claude plugins install procurement-tools@danielrosehill
   ```
3. If the user's setup discovers skills on demand instead of installing plugins (a skills catalogue or
   gateway), say so and don't install: search the catalogue for the plugin name instead.

## How they fit

- hardware-id-annotation identifies parts from photos, hardware-spec-assembly designs the build BOM, procurement-tools sources it.
