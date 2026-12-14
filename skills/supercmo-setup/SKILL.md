---
name: supercmo-setup
description: Diagnoses which capabilities are ready or blocked, sets up the keys, then sets up the brand from its website. Use when the user asks to "set me up," "setup," "help me get set up," "get started," "help me get started," "get me started," "what can you do," or to configure or finish setting up SuperCMO, or on a no_provider_configured error.
license: Apache-2.0
metadata:
  version: "0.1.0"
  category: creative
  related-skills: "onboarding-user"
  summary: "Gets you from installed to generating in a few simple steps"
---

# Setup

Get DeepSpace working so SuperCMO can generate, then set up the brand from the user's website.

## Workflow

### Step 1: Check what's set up

Call `setup_status` with `check: true` to see which capabilities already work. It validates any keys that are set and never generates.

Where `setup_status` isn't there at all — the tool doesn't exist yet — the install just ran and the agent hasn't loaded the SuperCMO tools. Ask the user to restart the agent, then try again; only if it's still missing after a restart is it a broken install.

First time through, nothing is set up: go straight to Step 2. Where a working setup is already there, skip to Step 4.

### Step 2: Set up DeepSpace

Image, video, voiceover, transcription, analysis and website reading all run through DeepSpace, billed to the user's DeepSpace account at the provider's cost — no vendor keys. Check `deepspace auth whoami`; if it fails, ask the user to run:

```bash
npm install -g deepspace
deepspace auth login
```

The login opens a browser, so it needs the user. Two optional keys remain, in `~/.supercmo/.env` one per line: `SCRAPECREATORS_API_KEY` for social research (https://scrapecreators.com), and `WAVESPEED_API_KEY` for anyone who wants their own WaveSpeed lane (used with `SUPERCMO_MEDIA_PROVIDER=wavespeed`). Ask for them only when a task needs them.

### Step 3: Verify

Re-run `setup_status` with `check: true` and say what changed — which capabilities went from blocked to ready. Don't declare success from the fact that a file was written.

Where DeepSpace still shows as not ready, the `deepspace` command is not on the PATH the agent's MCP server sees, or the login expired; have the user run `deepspace auth login` again and restart the agent. Where an optional key doesn't register, the variable name is misspelled in `~/.supercmo/.env`, the key was pasted with surrounding quotes or a trailing space, or an old `export` in the shell is shadowing the file.

### Step 4: Set up the brand

Offer it — "you're set up; want me to set up your brand from your website?" — and on yes, trigger the `onboarding-user` skill.

### Step 5: Suggest what to do next

Skip this step where `onboarding-user` ran in Step 4: it already closed with the same list.

Close with this list:

- **Create a UGC video** — a creator-style video for your product.
- **Create a product ad video** — a produced ad or commercial for your product.
- **Generate product photos** — packshots and lifestyle shots from one product photo.
- **Research competitor ads** — what's working in your category, and what nobody runs.

## Edge cases

- **`setup_status` isn't available and nothing generates** → the skills were installed without the MCP server. Reinstall this repo as a Claude Code plugin, or point the host at `uvx --from <this repo> supercmo-skills` (see the README's Install section).
- **A probe fails on an optional key that is set** → the vendor rejected it: expired, revoked, or from the wrong product. Name the vendor and have them re-issue it; don't retry.
- **The user asks about billing or balance** → usage is on their DeepSpace account; point them to the DeepSpace dashboard rather than guessing balances.
