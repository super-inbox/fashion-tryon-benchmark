# Fashion try-on benchmark

Twelve real-world fashion image requests copied from `agentic-adhoc/design-agent-v0/eval/real-projects/projects`, with original brief images and embedded-reference documents. The older cardigan inputs were recovered from `curify-gtm/client_VC_portfolio/fashion-model-08-28`.

## Multi-reference image extension · 2026-12-25

Two additional craft tasks derived from a single real production brief extend the original twelve fashion cases. The input verifier covers all 14 entries. The cardigan S05 task reuses the existing model-swap assets.

| Task | Assets | Source treatment |
| --- | --- | --- |
| [Shell mosaic sheep](projects/2026-09-22-sheep-shell/README.md) | 5 reference slots + brief | Original sequence retained, including a repeated photo |
| [Pearl sheep greeting](projects/2026-09-22-sheep-pearl/README.md) | 4 reference slots + brief | Left 80% retained to exclude branding before generation |

Each brief contains the exact two research prompts, image order and acceptance checks. The two cases were authorized for public archiving on 2026-12-25. [Experiment and inspection](https://github.com/super-inbox/visual-production-adhoc/tree/main/daily_reports/2026-12-25).

## Get the complete inputs

Binary inputs use Git LFS, including the 308 MB original A+ workbook. Install Git LFS before cloning:

```sh
git lfs install
git clone https://github.com/super-inbox/fashion-tryon-benchmark.git
cd fashion-tryon-benchmark
git lfs pull
python3 scripts/verify_inputs.py
```

A source-code ZIP or clone without LFS may contain pointers instead of images. The verifier detects this.

## Cases

| Example | Source classification | Input files |
| --- | --- | --- |
| [Cardigan model swap](projects/2026-08-28-client-006-fashion-model-swap/README.md) | client | 14 |
| [Five-image fashion lookbook](projects/2026-09-10-lead-003-fashion-lookbook-set/README.md) | lead | 41 |
| [Brazil ecommerce styles A and B](projects/2026-09-15-shein-image-test/README.md) | lead | 24 |
| [Printed/plaid garment swap](projects/2026-09-21-shein-image-plaid/README.md) | unclassified_source_assets | 6 |
| [Fashion main image and A+](projects/2026-09-23-lead-006-fashion-main-aplus/README.md) | lead | 8 |
| [Suit from design and fabric references](projects/2026-09-26-dayang-suit-image-test/README.md) | unclassified_source_assets | 11 |
| [Loungewear model image](projects/2026-10-06-loungewear-model-image/README.md) | lead | 42 |
| [Kidswear front/back outfit swap](projects/2026-10-15-kidswear-mannequin-outfit-swap/README.md) | unclassified_source_assets | 7 |
| [Studio fashion fidelity trial](projects/2026-10-09-fashion-photo-fidelity-trial/README.md) | lead-031 | 26 |
| [AI Look coordinated outfit](projects/ai-look-outfit/README.md) | unclassified_source_assets | 6 |
| [Cross-border fashion model and pose swap](projects/2026-12-06-cross-border-ecommerce-image-generation/README.md) | lead-038 | 8 |
| [Outdoor apparel four-panel composition](projects/2026-12-20-outdoor-apparel-four-panel/README.md) | lead-042 | 64 |

The December 20 import adds four multi-reference tasks. The source HEAD and date at manifest root describe the initial import. Later cases carry individual dates. Archive members use # paths. The AI Look and outdoor composition exercises are related tasks. Report them separately from direct swaps.

## Reproduce a request

Read the case README, original brief and source-record.json where supplied. Pass the original garment/model/pose/scene references according to their assigned roles. Open XLSX, DOCX and PDF briefs in a compatible viewer: embedded images, cell positions and formatting are part of the request. Do not use generated historical outputs as input references. Save new runs under an ignored `outputs/` directory, recording model/version, prompt, input hashes, seed where supported, and output hashes.

This is an input benchmark, not a claim of deterministic image regeneration or client-approved ground truth. The original client/lead classification and quote attribution are preserved. Asset-only cases remain unclassified. Missing garment measurement sheets are not reconstructed or fabricated.

## Bad-case replay

An optional historical-output corpus now provides **2 cases / 13 intermediate outputs**, including failure evidence and revision dependencies. See [offline replay instructions and implementation audit](docs/BAD_CASE_REPLAY.md). It is separate from the twelve initial-request fixtures above.

```sh
python3 scripts/replay_badcases.py verify
python3 scripts/replay_badcases.py replay --out outputs/badcase-replay
```

This replays recorded artifacts without network or model inference. Exact regeneration is unsupported where historical runtime metadata is missing.

## Scope and provenance

`manifest.json` records every copied source file, byte count and SHA-256. Copies are byte-identical; caches and a duplicate workbook are omitted. Historical source-record paths are retained as evidence; current input paths are listed in the manifest and case README. Revision history is context only; revision attachments and previous generated deliverables are not included in the initial-request corpus. The separate `badcases/` extension explicitly captures selected historical failures and their evidence; these are not additional initial-request inputs.

Fashion videos/OOTD, garment colour retouching, wedding imagery and product-only jeans exports are outside this image try-on selection. No client-key mappings or contact/contract files are included. Client-provided and third-party materials retain their existing rights; this repository does not grant a new asset licence. Public upload of the brief images was explicitly authorized by the operator on 2026-10-19.

---

## About Curify AI

[Curify AI](https://curify-ai.com) builds the **deterministic production layer above foundation models** — reliable, traceable, enterprise-grade pipelines, not a prompt wrapper. Our products span two lines:

- **Enterprise AI** — an industrial-grade multimodal content engine + enterprise **document intelligence** (RAG with mandatory source citation, structured extraction, on-premise; *deterministic · traceable · data stays yours*).
- **AI-Native Product** — creator / SMB-facing generation at [curify-ai.com](https://curify-ai.com): MBTI character cards, prompt-template galleries, one-click on-brand visual assets, multilingual video, dubbing & bilingual subtitles.

**Links** · Website: [curify-ai.com](https://curify-ai.com) · Mentorship (founder, Jay Wang): [MentorCruise](https://mentorcruise.com/mentor/jaywang/) · [LinkedIn](https://www.linkedin.com/in/jay-jianqiang-wang-78a6726/)

Curify Studio © 2025
