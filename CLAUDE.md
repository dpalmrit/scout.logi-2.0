# scout.logi-2.0 — Claude Code Project

This is the PitchScout Lab: a Next.js 14 app with Google OAuth, a CV analysis
dashboard, and a Modal GPU pipeline (YOLOv8 + ByteTrack + SigLIP). Deployed on
Vercel. **Completely separate from the main pitchscout.ai project.**

---

## ⚠️ Project Boundaries

This project (`/Users/dee/scout.logi-2.0/`) is **NOT** the main pitchscout.ai
production app. They are separate repos, separate deployments, separate infra.

| This project (scout.logi-2.0) | Main project (pitchscout.ai) |
|-------------------------------|------------------------------|
| Vercel — `scout-logi-2-0` | S3 + CloudFront |
| `pitchscout-lab-485231031194` S3 | `pitchscout-frontend-485231031194` S3 |
| IAM user `pitchscout-lab-s3` | IAM role `ScoutLogi_TwelveLabsTrigger-role-afncimlz` |
| NextAuth + Google OAuth | Cognito `us-east-1_x0jPhS0xj` |
| Modal GPU pipeline | AWS Lambda + TwelveLabs |
| `/Users/dee/scout.logi-2.0/` | `/Users/dee/ClaudeCode/` |

**Never run `aws s3 cp` or `aws cloudfront` commands targeting
`pitchscout-frontend-485231031194` or `E273GLVTYKNEMG` from this directory.**
The default AWS CLI profile has access to both accounts — always double-check
the bucket/function name before any deploy command.

---

## Key URLs

| Resource | Value |
|----------|-------|
| GitHub repo | `https://github.com/dpalmrit/scout.logi-2.0` |
| Vercel deployment | `https://scout-logi-2-0.vercel.app` (Vercel project `prj_tL4wmEyPc82q8DEPnowX0L2Ecmwv`) |
| Lab dashboard | `https://scout-logi-2-0.vercel.app/lab/dashboard` |
| Modal pipeline | `https://scout-logi--pitchscout-lab-trigger.modal.run` |
| S3 lab bucket | `pitchscout-lab-485231031194` |
| Google Drive | `https://drive.google.com/drive/folders/1IDkKBv1Jz_UQec6uJT7eg0gKFJx87IWG` |

---

## Deployment

- **Vercel** — auto-deploys on every push to `main` via Vercel GitHub integration
- **Modal pipeline** — deploy with `modal deploy modal_pipeline/pipeline.py` from this directory
- No `output: 'export'` — this is a server-side Next.js app running on Vercel Functions
- No `basePath` — the app runs at root on the Vercel domain

**Approved CLI commands (pre-authorized):**
```bash
vercel --prod                            # deploy to production
modal deploy modal_pipeline/pipeline.py  # deploy CV pipeline GPU worker
python3 -m pytest tests/cv/ -v           # run CV pipeline test suite
```

---

## Tech Stack

- Next.js 14 (server-side, Vercel Functions — not static export)
- Tailwind CSS v3
- Outfit font via `next/font/google`
- `@phosphor-icons/react` — no emojis anywhere
- NextAuth v4 — Google OAuth, JWT session strategy
- `@aws-sdk/client-s3` — lab job storage (`pitchscout-lab-485231031194`)
- Modal — GPU inference (YOLOv8x + ByteTrack + HSV KMeans team classifier)
- `d3` + `d3-delaunay` — Voronoi/Radar/Trajectory visualisations

---

## Project Structure

```
app/
  layout.tsx                   — Outfit font, metadata
  page.tsx                     — Landing page assembly
  globals.css                  — Pitch grid texture, keyframes
  components/
    Nav.tsx                    — 'use client' — hamburger toggle, glassmorphic
    Hero.tsx                   — Split-screen 55/45, floating analysis card
    HowItWorks.tsx             — Vertical numbered steps
    SampleAnalysis.tsx         — Bento metrics grid
    EarlyAccess.tsx            — 2-col split: headline + trust checklist
    Footer.tsx                 — Minimal, 3-col
    ScrollReveal.tsx           — 'use client' — IntersectionObserver fade-in
    lab/
      JobCard.tsx              — Job status card
      LoginButton.tsx          — Google OAuth button
      RadarCanvas.tsx          — D3 radar chart
      SessionWrapper.tsx       — NextAuth session provider
      StatsPanel.tsx           — Player stats display
      TrajectoryView.tsx       — D3 trajectory lines
      UploadZone.tsx           — S3 presigned upload
      VoronoiView.tsx          — D3 Voronoi territory
  lab/
    dashboard/page.tsx         — Job list + upload
    layout.tsx                 — Lab auth wrapper
    login/page.tsx             — OAuth sign-in page
    results/[jobId]/page.tsx   — Analysis results viewer
  api/
    auth/[...nextauth]/route.ts — NextAuth handler
    jobs/                       — Job CRUD + presigned URLs
lib/
  auth.ts     — NextAuth config (allowed emails allowlist)
  s3.ts       — S3 job storage helpers
  modal.ts    — Modal pipeline trigger
  types.ts    — Shared TypeScript types
cv/                            — Modular Python CV pipeline (37 tests, all green)
  __init__.py
  config.yaml                  — All tuneable params (thresholds, model names)
  types.py                     — Shared dataclasses: BallState, PlayerFrame, MatchStats, …
  main.py                      — Orchestrator: loads config, runs full pipeline, uploads results
  scene_validator.py           — Green-ratio + frame-diff: filters replays/crowd shots
  team_classifier.py           — HSV KMeans n=5: A, B, GK_A, GK_B, REF
  homography.py                — Contour-RANSAC + EMA smoothing + rolling 10-frame LK guard
  ball_tracker.py              — Kalman (x,y,vx,vy) + velocity guard + possession null state
  analytics.py                 — Distance, velocity zones, sprint debounce, possession, heatmap
  exporters.py                 — players.csv, ball.csv, events.csv, match_summary.json, heatmaps/
  checkpoint.py                — Frame-level JSON checkpoint every 500 frames → S3
tests/
  cv/
    test_checkpoint.py         — 5 tests
    test_team_classifier.py    — 4 tests
    test_ball_tracker.py       — 5 tests
    test_analytics.py          — 5 tests
    test_homography.py         — 4 tests
    test_exporters.py          — 5 tests
    test_scene_validator.py    — 5 tests
    test_main.py               — 4 tests
modal_pipeline/
  pipeline.py                  — Thin Modal wrapper (89 lines): delegates to cv.main.run()
  requirements.txt             — Modal image deps (SigLIP/UMAP/transformers removed)
```

---

## Vercel Environment Variables

Set in Vercel dashboard (Settings > Environment Variables):

| Variable | Purpose |
|----------|---------|
| `GOOGLE_CLIENT_ID` | OAuth client ID from Google Cloud Console |
| `GOOGLE_CLIENT_SECRET` | OAuth client secret from Google Cloud Console |
| `NEXTAUTH_SECRET` | JWT signing secret (`openssl rand -base64 32`) |
| `NEXTAUTH_URL` | Canonical URL (e.g. `https://scout-logi-2-0.vercel.app`) |
| `AWS_REGION` | `us-east-1` |
| `AWS_ACCESS_KEY_ID` | `pitchscout-lab-s3` IAM user key |
| `AWS_SECRET_ACCESS_KEY` | `pitchscout-lab-s3` IAM user secret |
| `PITCHSCOUT_LAB_BUCKET` | `pitchscout-lab-485231031194` |
| `MODAL_TRIGGER_URL` | `https://scout-logi--pitchscout-lab-trigger.modal.run` |

---

## Google Drive

All session notes, artifacts, and plans for this project go in:
**[scout.logi-2.0 — Project Root](https://drive.google.com/drive/folders/1IDkKBv1Jz_UQec6uJT7eg0gKFJx87IWG)**

Subfolders:
- `Session Notes/` — `1ZTiOARfhnawIe0AjnBM-NEZRFD7mA47w`
- `Code Artifacts/` — `1aY4F-Tv5_CK0nrT4Am1NGWzc7tQ-NgW0`
- `Plans & Specs/` — `16aKmvm7092k6j0IfejlzHBn2eQp5P0TI`

---

## Session History

- **2026-05-20** — Initial build and deployment
  - Built full Next.js landing page (design-taste-frontend skill)
  - Fixed RSC build error: event handlers in server components
  - Made repo public; connected to Vercel (`scout-logi-2-0`)
- **2026-05-21** — PitchScout Lab shipped (14 tasks)
  - NextAuth Google OAuth (3 allowed emails)
  - Job management API (create / status / results)
  - Lab dashboard (upload, job list, cancel)
  - Radar / Voronoi / Trajectory / Stats viewers
  - Modal pipeline: YOLOv8x + ByteTrack + SigLIP deployed
- **2026-05-22** — Pipeline optimisation
  - Roboflow 403 → switched to `yolov8x.pt` weights
  - Batch YOLO inference (8 frames/call)
  - Parallel 6-chunk T4 processing (65 min → 3–4 min for 90-min match)
  - `$0.55` per 90-min video at T4 pricing
  - Orchestrate uses spawn + S3 polling (no starmap blocking)
  - Stats/trajectory homography fallback for img-coord pipeline
- **2026-05-25/26** — CV pipeline refactor (modular `cv/` package)
  - Designed 8-module architecture; fixed 3 spec issues (velocity zones, homography matching, team classifier accumulation)
  - Implemented all 10 tasks TDD: `checkpoint`, `team_classifier`, `ball_tracker`, `analytics`, `homography`, `exporters`, `scene_validator`, `main` — 37/37 tests passing
  - Key fixes vs old monolith: n=5 KMeans (was n=2), PTS timestamps (not frame_idx/fps), rolling LK median (not single-frame), contour-RANSAC (not mismatched point arrays), all-tracks classify (not per-track)
  - Modal wrapper slimmed 777 → 89 lines; SigLIP/UMAP/transformers removed from deps
