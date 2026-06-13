# Frontend Refinement + Waitlist Capture — Design

**Date:** 2026-06-13
**Status:** Approved for implementation
**Scope:** Landing page (`app/page.tsx` + components), one new API route, one IAM policy change.

---

## 1. Problem

A designer's-eye pass over the live landing page (`https://scout-logi-2-0.vercel.app`)
surfaced one critical gap and a set of polish issues.

**Critical:** The page builds toward an "Early Access" section that promises
*"Join the list and we'll reach out with priority access"* — but there is **no
form, no input, no button**. The only interactive CTA on the entire page is the
Hero's "How it works" jump-link. For a pre-launch waitlist page, lead capture is
the primary job and it is currently impossible.

**Polish:**
- Hero is unbalanced: a recent commit removed the floating card + right panel,
  leaving the Hero as a single left column in `max-w-4xl` with a dead right half.
- Brand mark renders twice above the fold (nav lockup + 160px hero mark).
- Body copy sits at `opacity 0.45–0.5` on the dark background (borderline WCAG).
- Footer reads `© 2025`; it is 2026.
- Dead CSS: `.reveal`, `.float-card`, `.bloom-dot` keyframes in `globals.css`
  are unused — `ScrollReveal` uses Framer Motion `whileInView`.

What works and is **out of scope**: `HowItWorks` (numbered steps + video) and
`SampleAnalysis` (bento metrics + observation cards) — core layouts stay as-is.

---

## 2. Verified Infrastructure Facts

Confirmed via AWS CLI against account `485231031194` on 2026-06-13:

| Fact | Value |
|------|-------|
| Send mechanism | AWS SES (`sesv2`), region `us-east-1` — same as main pitchscout report emails |
| `pitchscout.ai` identity | Verified ✅, DKIM `SUCCESS`, feedback forwarding on |
| SES account | Production access enabled (out of sandbox), `SendingEnabled: true`, 50k/day quota |
| Sender `support@pitchscout.ai` | Valid — domain-level verification covers any `@pitchscout.ai` address |
| App AWS creds | `pitchscout-lab-s3` IAM user — **S3-only** inline policy; needs `ses:SendEmail` added |

---

## 3. Architecture

### 3.1 Lead-capture flow

```
Visitor → WaitlistForm (client component, in EarlyAccess)
        → POST /api/waitlist  { name, email, honeypot }
        → validate (zod-free manual: required, email regex, honeypot empty)
        → lib/email.ts: sendWaitlistNotification()
        → @aws-sdk/client-sesv2 SendEmailCommand
            from:    support@pitchscout.ai
            to:      process.env.WAITLIST_NOTIFY_EMAIL  (default dpalmer.it@gmail.com)
            subject: "New waitlist signup — {name}"
            html:    branded internal alert (design tokens)
        → 200 { ok: true }  |  4xx validation  |  5xx send failure
```

### 3.2 New / changed files

| File | Action | Purpose |
|------|--------|---------|
| `lib/email.ts` | create | SES client (default credential provider chain) + `sendWaitlistNotification({name,email})` and `sendContactMessage({name,email,message})`, each returning branded HTML and sent via a shared internal `sendEmail()` helper. |
| `app/api/waitlist/route.ts` | create | `POST` handler: parse JSON, validate, honeypot check, call `sendWaitlistNotification`, return JSON. `runtime = 'nodejs'`. |
| `app/components/WaitlistForm.tsx` | create | `'use client'` form (name + email), submit/loading/success/error states, honeypot field, Framer Motion consistent with site. |
| `app/components/EarlyAccess.tsx` | modify | Replace the right-column static trust-list block with `<WaitlistForm />`. Keep the trust items as supporting copy under/around the form. |
| `app/components/Hero.tsx` | modify | CTA row: primary "Join the waitlist" (anchor → `#early-access`), secondary "How it works", and "Log in" (→ `/lab`). Rebalance column; remove duplicated 160px brand mark. |
| `app/components/Nav.tsx` | modify | Add a "Log in" link (→ `/lab`) on the right of the nav (desktop list + mobile menu), styled as a subtle button so it reads as the persistent account entry point. |
| `app/components/Footer.tsx` | modify | `© 2025` → `© 2026`; add nav links to the five new pages (Privacy, Terms, About, FAQ, Contact). |
| `app/about/page.tsx` | create | About page — story / what PitchScout does. Real copy. |
| `app/faq/page.tsx` | create | FAQ page — common pre-launch questions. Real copy. |
| `app/privacy/page.tsx` | create | Privacy Policy — drafted boilerplate, marked `DRAFT — pending legal review`. |
| `app/terms/page.tsx` | create | Terms of Service — drafted boilerplate, marked `DRAFT — pending legal review`. |
| `app/contact/page.tsx` | create | Contact page with a message form (name + email + message), reusing email infra. |
| `app/components/ContactForm.tsx` | create | `'use client'` form for the contact page; submit/loading/success/error + honeypot. |
| `app/api/contact/route.ts` | create | `POST` handler mirroring `/api/waitlist`: validate → `sendContactMessage` → JSON. |
| `app/components/PageShell.tsx` | create | Shared layout wrapper for the static pages (Nav + max-width prose container + Footer) so all five pages are visually consistent. |
| `app/globals.css` | modify | Delete unused `.reveal`, `.float-card`, `.bloom-dot` + their keyframes and reduced-motion entries. Bump shared body-text opacity tokens. |
| IAM `pitchscout-lab-s3-policy` | modify | Add statement: `Allow ses:SendEmail`, `Resource` scoped to the verified identity ARN `arn:aws:ses:us-east-1:485231031194:identity/pitchscout.ai` (least privilege). |

### 3.3 Credential portability (Vercel now → AWS later)

`lib/email.ts` constructs the SES client to use the **default AWS credential
provider chain** — it reads explicit `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`
from env on Vercel today, and will transparently pick up an IAM **role** when the
app moves to AWS (Amplify SSR / OpenNext). No code change at migration time. The
`ses:SendEmail` permission attaches to whichever principal runs the app.

> Note: `lib/s3.ts` currently passes explicit `credentials:` — leave it as-is to
> avoid scope creep. Only the new `lib/email.ts` uses the default chain. (Both
> work on Vercel; the default chain is simply migration-friendly.)

---

## 4. Email content (internal notification)

- **From:** `PitchScout <support@pitchscout.ai>`
- **To:** `WAITLIST_NOTIFY_EMAIL` (default `dpalmer.it@gmail.com`; flip to
  `help@pitchscout.ai` once Google Workspace is live — env-only change)
- **Subject:** `New waitlist signup — {name}`
- **Body:** Minimal branded HTML using existing tokens (ink `#11151C`, paper
  `#F6F4EF`, signal-green `#36D17D`, electric-blue `#3A9DF2`): name, email,
  timestamp (UTC), source = "Landing page waitlist".
- **Reply-To:** the visitor's email (so a reply goes straight to the lead).

**Deferred (not built now):** visitor-facing "you're on the list" confirmation
email. Awaits the official outbound template + Workspace. `lib/email.ts` will be
structured so adding `sendWaitlistConfirmation()` later is additive.

---

## 5. Validation & error handling

| Case | Behaviour |
|------|-----------|
| Missing name or email | `400 { ok:false, error:'…' }`; form shows inline message |
| Malformed email | `400`; inline message |
| Honeypot field non-empty | `200 { ok:true }` silently (pretend success; do not send) |
| SES send throws | `500 { ok:false }`; form shows "Something went wrong — try again or email support@pitchscout.ai" |
| Success | `200 { ok:true }`; form swaps to success state ("You're on the list") |

No persistence in this iteration — the email *is* the record. (A future S3/Mongo
append is possible but out of scope.)

---

## 6. Environment variables (add to Vercel + `.env`)

| Var | Value |
|-----|-------|
| `WAITLIST_NOTIFY_EMAIL` | `dpalmer.it@gmail.com` (default; switchable later) |
| `WAITLIST_FROM_EMAIL` | `support@pitchscout.ai` |

Reuses existing `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`.

---

## 7. Polish details

- **Hero:** CTA row — primary "Join the waitlist" (filled, signal-green or
  electric-blue accent) + secondary "How it works" (current ghost style) +
  "Log in" (→ `/lab`, ghost/text style, lowest visual weight so it doesn't
  compete with the waitlist conversion). Remove the standalone 160px
  `PitchScoutMark` from the Hero (nav already carries the lockup); keep the
  eyebrow + headline. Optionally widen the content column or add intentional
  right-side treatment so the void reads as deliberate.
- **Nav:** Add "Log in" (→ `/lab`) at top-right as a subtle bordered button —
  the persistent account entry point, present in both the desktop link list and
  the mobile menu. Routes logged-in users to `/lab/dashboard`, others to
  `/lab/login`, via the existing `/lab` redirect.
- **Contrast:** Raise recurring `rgba(246,244,239,0.45)` / `0.5` body text to
  ~`0.62`. Apply consistently across Hero, HowItWorks, SampleAnalysis, EarlyAccess.
- **Footer year:** 2026.
- **Dead CSS:** remove `.reveal{}`, `.reveal.visible{}`, `.float-card{}`,
  `.bloom-dot{}`, `@keyframes float`, `@keyframes bloom`, and their reduced-motion
  blocks. Keep the body grid texture and reduced-motion handling for animations
  still in use.

---

## 7a. Additional pages

Five new routes, all wrapped in a shared `PageShell` (Nav + centered prose
container using site tokens + Footer) so they read as one family. Each gets
proper `metadata` (title/description) for SEO. All linked from the Footer.

| Route | Content | Notes |
|-------|---------|-------|
| `/about` | Story + what PitchScout does, drawn from existing landing copy. | Real copy. |
| `/faq` | ~6–8 Q&A: what footage works, file size/formats, how long analysis takes, cost during early access, privacy, who it's for. | Real copy; answers must stay consistent with landing claims. |
| `/privacy` | Data collected (name, email, uploaded footage), how it's used, retention, the "no player names stored" claim, contact for requests. | **`DRAFT — pending legal review`** banner at top. |
| `/terms` | Acceptance, early-access/beta disclaimer, acceptable use, IP, liability limits, contact. | **`DRAFT — pending legal review`** banner at top. |
| `/contact` | `ContactForm` (name + email + message) → `/api/contact` → `sendContactMessage` → `WAITLIST_NOTIFY_EMAIL`, Reply-To = sender. | Replaces the Footer `mailto:` with a real page. |

**Consistency rule:** FAQ/Privacy answers about footage formats, file-size limit
(5 GB per HowItWorks), privacy ("no names stored"), and pricing ("free during
early access") must match the exact claims already on the landing page — no new
promises introduced.

The contact email reuses the same SES path as the waitlist; `/api/contact`
mirrors `/api/waitlist` (validation, honeypot, error contract in §5).

## 8. Testing / verification

- `npm run build` passes (no RSC server/client boundary errors — `WaitlistForm`
  is `'use client'`, route is server-only).
- Manual: submit form on local/preview → notification email arrives at
  `dpalmer.it@gmail.com` from `support@pitchscout.ai`, Reply-To = visitor.
- Validation: empty fields, bad email, honeypot all behave per §5.
- Visual QA via Playwright: Hero CTA renders + scrolls to `#early-access`;
  contrast bump applied; footer says 2026; no console errors beyond known
  doubleclick/YouTube ad noise.
- Lab pages (`/lab/*`) unaffected — no shared component touched except possibly
  shared tokens; spot-check `/lab/login`.
- All five new routes render via `PageShell`, are reachable from the Footer, carry
  correct `metadata`, and look consistent; `/contact` submits → email arrives.
- Privacy/Terms show the `DRAFT — pending legal review` banner.

---

## 9. Out of scope

- Visitor confirmation email + official outbound template (deferred).
- Lawyer-reviewed legal copy — Privacy/Terms ship as clearly-marked drafts.
- Google Workspace setup for receiving at help@/support@ (user will tackle).
- Vercel → AWS migration (code is built migration-ready; migration itself separate).
- Persisting signups to a datastore.
- Redesign of HowItWorks / SampleAnalysis core layouts.
