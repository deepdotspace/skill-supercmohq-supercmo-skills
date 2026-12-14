> **DeepSpace fork.** This is a private DeepSpace fork of [SupercmoHQ/superCMO-skills](https://github.com/SupercmoHQ/superCMO-skills) by SuperCMO (Kshitiz Kumar), used under the Apache-2.0 licence. Its model and data calls run through DeepSpace, so you only need a DeepSpace account: `npm install -g deepspace && deepspace auth login`.
>
> Adapted skills: `skills/generating-ad-videos` (a product ad or commercial: storyboarded Seedance clips with voiceover, stitched into one spot), `skills/supercmo-setup` (checks the DeepSpace login instead of selling a SuperCMO key).
> Not adapted yet: adapting-formats, analyzing-brand, analyzing-own-ads, analyzing-products, cloning-video-ads, generating-ai-actors, generating-audio, generating-cartoon-videos, generating-image-ads, generating-images, generating-product-photos, generating-storyboards, generating-ugc-videos, generating-videos, identifying-competitors, onboarding-user, planning-campaigns, researching-competitor-ads, writing-ad-copy, writing-video-prompts, writing-video-scripts. They share the same MCP server, so their image, video, speech and analysis calls also go through DeepSpace, but they have not been tested here. Social research still needs a ScrapeCreators key.
> What we changed:
> - fal image and video calls now go through `deepspace integrations invoke fal/run-model` and `fal/get-result` (the shared `deepspace_invoke` in `scripts/supercmo_env.py`).
> - Speech and voice lists go through DeepSpace's ElevenLabs integration; transcription uses ElevenLabs Scribe v2 on fal; image and video analysis use Gemini Flash through OpenRouter on fal; URL reads use DeepSpace's Firecrawl.
> - Removed the opt-out usage telemetry (`telemetry.py`, its call sites, `TELEMETRY.md` and the install notice).
> - Removed the hosted-product promo and the "sign in and buy SuperCMO credits" setup path from the docs and setup hints.
> - The Claude Code plugin now runs this fork's own MCP server (`uvx --from ${CLAUDE_PLUGIN_ROOT}`), not the upstream PyPI package. The Codex, Gemini, `.mcpb` and multi-host installer configs run it from this fork's git URL.
> - Removed the paid SuperCMO proxy lane and the `supercmo login` command: with no DeepSpace login, every call fails with the DeepSpace setup hint instead of falling back to SuperCMO.

<div align="center">

<img src="assets/logo.png" alt="SuperCMO" width="120" />

# SuperCMO Skills

</div>

### Enable AI agents to create marketing videos and images

<!-- mcp-name: io.github.SupercmoHQ/supercmo -->
Open-source skills that empower any AI agent (Claude, Cursor, Codex, Hermes, etc.) to generate end-to-end marketing campaigns - UGC videos, ad videos, product photography and more.

Just provide a product photo and a brief. The agent extracts the product details, selects the optimal AI image and video models, casts AI actors, and edits the generated content into finished, campaign-ready assets. It can produce videos of any length while maintaining perfect actor and product consistency.

*The open-source alternative to closed AI marketing agents.*

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/SupercmoHQ/superCMO-skills/validate.yml?branch=main&label=CI)](https://github.com/SupercmoHQ/superCMO-skills/actions)

**Install** (needs [`uv`](https://docs.astral.sh/uv/getting-started/installation/) and a DeepSpace
login): see [Install](#install) for this fork.

Then ask your agent to "set me up": it checks your DeepSpace login.
If the skills are useful to you, a ⭐ helps other people find them.

<details open>
<summary><strong>UGC video</strong></summary>

> `create an ugc video for this tshirt. it should be a get ready with me reel. snappy. very genz. [product-photo]`

<div align="center">
  <video src="https://github.com/user-attachments/assets/d9daa15f-c534-497e-8e35-6e497b7eaa05" width="300" controls></video>
</div>

</details>

<details open>
<summary><strong>Cartoon video ad</strong></summary>

> `create a cartoon video ad in stylized 3D style, promoting my tumbler. make it fun and entertaining. [product-photo]`

<div align="center">
  <video src="https://github.com/user-attachments/assets/45bff56d-ce38-43de-b555-63bb939ebfbb" width="300" controls></video>
</div>

</details>

<details open>
<summary><strong>Product ad video</strong></summary>

> `make me an ad video for this energy drink [product-photo]`

<div align="center">
  <video src="https://github.com/user-attachments/assets/ab64d169-743f-444a-a7a4-ccae571b0ea4" width="300" controls></video>
</div>

</details>

---

## Contents

- [See how it works](#see-how-it-works)
- [Quick start](#quick-start)
- [Start from a product photo](#start-from-a-product-photo)
- [Why SuperCMO Skills?](#why-supercmo-skills)
- [How the skills work together](#how-the-skills-work-together)
- [The Marketing Production Pipeline](#the-marketing-production-pipeline)
- [Install](#install)
- [Set up](#set-up)
- [Security & trust](#security--trust)
- [Community](#community)
- [Contributing](#contributing)
- [License](#license)

---

## See how it works

A full production studio inside Claude. You provide a product photo and a high level (or detailed) brief.

The AI agent then plans the video → writes the script → generates the AI actor → creates storyboards → generates the video clips → stitches them together, and delivers the final video.

The best part? You stay in charge all along.

<div align="center">
  <video src="https://github.com/user-attachments/assets/08a2f818-b56d-488a-8029-57ad6ad3cd0a" width="680" controls></video>
</div>

---

## Quick start

Install as below ([Install](#install)), then run the **supercmo-setup** skill or ask your agent to
"set me up".

Prefer a preview before spending? Every generation supports `dry_run` — the exact request, no API call.

---

## Start from a product photo

Starting from your product is faster than describing a video from a blank prompt.

Hand SuperCMO a **single product photo** and it builds a UGC ad around it - a creator on camera reviewing, unboxing, trying on, or demoing your product:

1. Upload a product photo and give a short brief
2. It analyzes the product, picks the format, casts the creator, and writes the script. Then shows you the concept and waits for your approval before spending a cent
3. Once approved, it generates the storyboards, renders each clip, stitches them together, and hands back the finished video

```text
"Make a 30-second unboxing UGC ad for this product." [attach product photo]
```

What you get back is not a random clip. You get:

- **You stay in charge** - approve the creator, the concept, and the script before anything renders, and change any part along the way.
- **Consistency built in** - maintains the same actor and product across every clip, through the storyboard and anchor references
- **A finished, scroll-stopping video** - delivered at the length you asked for, ready to post

Works inside **Claude Code, Cursor, Codex, Hermes** - any agent that supports the Agent Skills spec.

---

### Why SuperCMO Skills?

| | |
| --- | --- |
| **You direct, it produces** | SuperCMO doesn't decide what your campaign should say — you do. It handles the production work underneath: scripting to your brief, casting, shooting, editing. It checks in at every step, so you can redirect it mid-run instead of accepting whatever comes out the end. |
| **No tool hopping** | Making one video ad today means jumping between tools: script in one, images in another, voice in a third, video in a fourth, then stitching it in an editor. SuperCMO does it all from a single brief, in one place. |
| **The right model, picked for you** | Every AI image/video model works differently and needs different prompting. Knowing that Veo wants one kind of prompt and Kling another — and which to reach for in the first place — is most of the work. SuperCMO's skills already know. You write the brief; it handles the rest. |
| **Consistency across every shot** | One good clip is easy. Ten clips where the product and the face stay identical is the part that breaks. SuperCMO storyboards before it renders and locks a reference into every generation, so continuity holds across the whole cut. |
| **Editing included** | It doesn't just hand back a raw 10-second clip. It generates the media, splits long clips, trims footage, adds voiceover, and stitches everything into a finished asset. |
| **Pay per use, no subscription** | Most marketing tools charge monthly whether you use them or not. This fork runs on your DeepSpace account, billed per use at the provider's cost. No lock-in. |
| **Runs where you already work** | Inside Claude Code, Cursor, OpenAI Codex, Hermes, Openclaw, or any agent that supports the Agent Skills spec. Your keys and files stay on your machine. |

---

## How the skills work together

You act as the creative director, and your agent uses SuperCMO skills to orchestrate the entire production pipeline.

Here is an example of how the skills chain together behind the scenes to execute a complex brief like: *"Make a 1-minute video ad for this product [URL] with a voiceover."*

```text
[Brief] "Make a 1-minute video ad for this product [URL] with a voiceover."
   │
   ├── 1. Analyze ──> Scrapes the URL to understand the product and fetch product images.
   │
   ├── 2. Plan    ──> Breaks the 60s brief into four 15-second shots.
   │                  Writes the script and shot list.
   │
   ├── 3. Image  ──> Generates master reference images of the product 
   │                 using the best image models.
   │
   ├── 4. Video  ──> Generates the 4 video clips. Locks the anchor reference 
   │                  into every shot so the product doesn't shape-shift.
   │
   ├── 5. Audio   ──> Adds a voiceover, budgeting the script to match the 
   │                  exact length of the video.
   │
   └── 6. Stitch  ──> Stitches the finished clips together to create one 
                      continuous 1-minute video file.

```

## The Marketing Production Pipeline

SuperCMO installs a full creative agency into your text-based agent. It doesn't just generate media; it orchestrates the specific steps required to make high-converting ads:

* **Product Analysis** - Scrapes your URLs to extract brand guidelines, materials, and features so the AI models don't hallucinate your product.
* **Ad Copy & Scripting** - Breaks the brief into a shot-by-shot ad script tailored for platforms like Meta, TikTok, or YouTube.
* **Visual Generation** - Produces master reference images and locks them as anchors so your product looks consistent in every video frame.
* **Audio & Voiceover** - Generates natural, high-energy voiceovers paced perfectly to your video duration.
* **Post-Production** - Trims footage, syncs audio, and stitches the final MP4.

These are the discrete skills installed into your agent to run that pipeline:

<!-- SKILLS:START — auto-generated by scripts/sync_skills.py; do not edit by hand -->
| Skill | Description |
|-------|-------------|
| [generating-ugc-videos](skills/generating-ugc-videos/) | Produces UGC videos of any length - like review, unboxing, try-on, tutorial and more. It casts the actor, writes the script, and storyboards multiple clips to lock in actor and product consistency. It lets you direct every step to get a cohesive, ready-to-run ad in minutes. |
| [generating-ad-videos](skills/generating-ad-videos/) | Produces a polished, cinematic product commercial in your brand's voice — a no-actor product showcase or an actor-led story ad, at any length. It storyboards every clip to hold your real product identical across cuts, writes the voiceover and casts the actor when the ad calls for one, then stitches it into one ready-to-run spot you approve step by step before anything expensive renders. |
| [generating-cartoon-videos](skills/generating-cartoon-videos/) | Produces a drawn, animated video for your product — cartoon, anime, illustrated or painted, at any length. Your product either stays exactly as photographed or is drawn into the style, and a cast of characters carries the story around it. It settles one art style, writes the story, draws your cast once so every cut is the same cast, then films it clip by clip and lays a voiceover over the top — with your approval before anything expensive renders. |
| [cloning-video-ads](skills/cloning-video-ads/) | Recreates a video ad you admire with your own product. It watches the reference ad, works out the shots, pacing, camera and voiceover that make it work, then rebuilds the same structure around your product — swapping the product, brand and spoken lines for yours while holding the original's craft. You approve the plan before anything expensive renders, and it comes back as one finished clip. |
| [generating-image-ads](skills/generating-image-ads/) | Produces a scroll-stopping image ads for your product — one image, or a set in every placement ratio your feed needs. It keeps your real product and your brand identity perfectly consistent across every frame, and shapes the offer and claims you give it into a well designed ad, following industry best practices. |
| [generating-product-photos](skills/generating-product-photos/) | Directs a commercial photoshoot around your product, automatically applying the correct lighting, framing, camera angles and props to deliver studio-quality product shots across 10+ formats. |
| [researching-competitor-ads](skills/researching-competitor-ads/) | Analyzes what your competitors are advertising and shows you what is actually working — the ads that have run longest, the ones they quietly dropped, and what the winners have in common. A vision model watches the image and video ads that carry the signal — the long-runners, the ones just launched, the ones they dropped — the whole way through. So you learn how each one is built: the hook, the pacing, when the product lands, the proof and the offer. You also get the angles nobody in your category has taken. |
| [analyzing-own-ads](skills/analyzing-own-ads/) | Audits your own advertising the way you would a competitor's — pulling every ad you run from the public library and watching the creative the whole way through. You get the map of what you already cover: which angles, hooks and formats you run, which ads have held longest, what you quietly stopped and how fast, and which winners are still carrying the account with nothing newer built beside them. |
| [planning-campaigns](skills/planning-campaigns/) | Decides what your next ads should be. It reads your brand, your product, the ads you already run and what competitors are doing, then writes concepts ranked by what is worth testing — each a full description of one ad, the buyer it targets and the bet it tests, with the proof it rests on and the skill that would build it. Approve the plan and it builds the concepts you pick, one by one, through the specialist skills. |
| [onboarding-user](skills/onboarding-user/) | Sets your brand up from one link. Give it your website and it works out who you are — your voice, your audience, what you sell — finds who you compete with, and writes both where every future session will find them. |
| [supercmo-setup](skills/supercmo-setup/) | Gets you from installed to generating in a few simple steps |
| [adapting-formats](skills/adapting-formats/) | Takes an ad you already have and remakes it in every other size you need it in. It reads your ad first, works out what has to move and what fills the space the new shape opens up, and shows you that plan before it spends anything — then rebuilds each shape around the original so your product, palette and wording stay recognisably the same rather than being stretched, cropped or letterboxed into a mess. |
| [analyzing-brand](skills/analyzing-brand/) | Works out your brand from your website — your colours, fonts and logo, how you sound, who you sell to, what you sell, and the claims you stand behind. Anything your site doesn't actually say is written down as unconfirmed rather than invented, so the skills that plan and make your ads work from your real brand. |
| [analyzing-products](skills/analyzing-products/) | Analyzes an e-commerce link or photo to map out your product's exact physical mechanics and extract clean reference images, building a highly accurate creative brief without any manual research or extraction. |
| [generating-ai-actors](skills/generating-ai-actors/) | Casts a distinct, demographic-specific AI actor as a reusable identity reference, allowing you to reliably feature the exact same brand face across an entire multi-asset image and video campaign. |
| [generating-audio](skills/generating-audio/) | Converts scripts into audio. Lets you preview voice candidates from top models before generating. It then formats your script's numbers, dates, and URLs so the chosen AI model pronounces them accurately. |
| [generating-images](skills/generating-images/) | Routes your brief to the best of 10+ SOTA image models (like Nano Banana, GPT Image), writes detailed prompts as per model specifications and generates multiple variations instantly. |
| [generating-storyboards](skills/generating-storyboards/) | Draws out your entire video concept clip-by-clip as static images, enforcing strict character and product continuity so you can approve camera angles and visual flow before committing to expensive video renders. |
| [generating-videos](skills/generating-videos/) | Routes your brief to the best of 10+ SOTA video models (like Veo, Seedance), writes detailed prompts as per model specifications and generates multi-clip stories that hold continuity across cuts, stitched into one file. |
| [identifying-competitors](skills/identifying-competitors/) | Finds who a brand competes with: searches the web for the alternatives buyers compare it against, proposes a shortlist with a source per name, and confirms the real ones for other skills to build on. |
| [writing-ad-copy](skills/writing-ad-copy/) | Writes the text that runs alongside your ad — headline, primary text, description and call to action — tuned to the fields and best practices of each platform it runs on: Facebook and Instagram, Google Search, LinkedIn, TikTok, X and Reddit. It works one angle several ways and sizes each field so nothing gets cut off in the feed. |
| [writing-video-prompts](skills/writing-video-prompts/) | Translates your scenes into the highly specific, detailed instructions that different video models require. It times the camera motion and steers around known AI rendering limits to match your exact visual brief. |
| [writing-video-scripts](skills/writing-video-scripts/) | Drafts spoken scripts built around proven opening hooks designed specifically to stop the scroll. It sizes the text to fit your exact runtime and paces words across natural breath points for human delivery. |
<!-- SKILLS:END -->

## Install

Every host loads the **same skills** + the **same local MCP server** - only the wiring differs.
**Prerequisite:** [`uv`](https://docs.astral.sh/uv/getting-started/installation/) on PATH — the MCP
server runs via `uvx`, which provisions Python and the server for you (nothing to `pip install`). The
root `pyproject.toml` / `package.json` are packaging scaffolding — you don't build anything by hand to
run or contribute to the skills.

**This fork** installs from a clone, so the MCP server is this repo's code:

```bash
git clone https://github.com/deepdotspace/skill-supercmohq-supercmo-skills
claude plugin marketplace add ./skill-supercmohq-supercmo-skills
claude plugin install supercmo@superCMO-skills
```

Any other MCP host: point it at `uvx --from /path/to/skill-supercmohq-supercmo-skills supercmo-skills`
(or `uvx --from git+https://github.com/deepdotspace/skill-supercmohq-supercmo-skills supercmo-skills`,
which needs git access to this private repo) and copy `skills/` into the host's skills folder.

## Set up

Install DeepSpace and sign in once:

```bash
npm install -g deepspace
deepspace auth login
```

Image, video, voiceover, transcription, image/video analysis and URL reads then run through
DeepSpace, billed to your DeepSpace account at the provider's cost. No fal, ElevenLabs, Gemini or
Firecrawl keys are needed.

Two optional keys remain, in `~/.supercmo/.env` (or your shell / host MCP `env` block):

```bash
# ~/.supercmo/.env
WAVESPEED_API_KEY=        # optional: your own WaveSpeed lane, used with SUPERCMO_MEDIA_PROVIDER=wavespeed
SCRAPECREATORS_API_KEY=   # social research (competitor ads, profiles) — https://scrapecreators.com
```

* **Check what's set:** ask your agent to run the `setup_status` tool (host-agnostic, no path needed).

## Security & trust

These skills run inside your agent. Exactly what happens:

* **Open source & inspectable.** Every skill, script, and the MCP server lives in this repo under
  Apache-2.0 — read, diff, or pin before you run it.
* **No vendor keys.** Model and data calls run through your logged-in `deepspace` CLI; nothing routes
  through SuperCMO. The optional WaveSpeed and ScrapeCreators keys stay in `~/.supercmo/.env` (or your
  host's MCP config `env` / your shell) and go directly to those vendors.
* **The MCP server is local + minimal.** A stdlib-only Python package (source in
  `scripts/supercmo_skills/mcp/`), run on demand via `uvx --from <this repo> supercmo-skills` — it
  runs on your machine, launched by your host, and starts only when your host enables the plugin.
* **Dry-run everything.** Generation tools support `dry_run` - a free preview of the exact request
  (keys masked), no API call.

Found something off? [Open an issue](https://github.com/SupercmoHQ/superCMO-skills/issues).

## Community

Questions, ideas, or something you built? [Open an issue or discussion](https://github.com/SupercmoHQ/superCMO-skills/issues).
Kshitiz ([@kshitizkgp](https://github.com/kshitizkgp)) reads every new issue and replies within one
working day.

## Contributing

New skills and improvements welcome - see [`CONTRIBUTING.md`](CONTRIBUTING.md). In short:

1. Create `skills/<your-skill>/` (folder name = the `name` in frontmatter), using
   `skills/generating-images/` as the reference layout.
2. Keep `SKILL.md` short; push detail into `references/`, deterministic work into `scripts/`
   (stdlib-only where possible, BYO-keys from env, `--dry-run` on anything that mutates).
3. Validate - CI runs the same on every PR:

```bash
python3 scripts/quick_validate.py       # structural + strict-YAML frontmatter (blocking)
python3 scripts/listing_gate.py         # scripts compile + --dry-run gates (blocking)
python3 scripts/check_shared_client.py  # no raw vendor HTTP - the brokering seam (blocking)
python3 scripts/check_catalog_sync.py   # provider-key catalog single-sourced (blocking)
```

## License

Apache-2.0 - see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

The skill files, scripts, and MCP server in this repository are Apache-2.0. The hosted SuperCMO
product (`getsupercmo.ai`) is a separate service governed by its own terms.

<div align="center">

Built by [SuperCMO](https://getsupercmo.ai) · [Report an issue](https://github.com/SupercmoHQ/superCMO-skills/issues)

</div>
