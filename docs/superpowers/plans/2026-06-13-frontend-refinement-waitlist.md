# Frontend Refinement + Waitlist Capture Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers-extended-cc:subagent-driven-development (recommended) or superpowers-extended-cc:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add working waitlist + contact lead capture (AWS SES from `support@pitchscout.ai`), a Log in CTA, five new pages (About/FAQ/Privacy/Terms/Contact), and a designer's-eye polish pass to the Vercel-hosted landing site.

**Architecture:** A single `lib/email.ts` wraps SES v2 (default credential provider chain → portable Vercel→AWS) and exposes `sendWaitlistNotification` + `sendContactMessage`. Two Next.js API routes (`/api/waitlist`, `/api/contact`) validate input and send branded internal notifications. Client form components drive them. Five static pages share a `PageShell`. Polish edits touch Hero, Nav, EarlyAccess, Footer, and `globals.css`.

**Tech Stack:** Next.js 14 (App Router, server routes), TypeScript, Tailwind v3, Framer Motion, `@phosphor-icons/react`, `@aws-sdk/client-sesv2`.

**Spec:** `docs/superpowers/specs/2026-06-13-frontend-refinement-waitlist-design.md`

**Testing note:** This repo has no JS/TS test runner (only `pytest` for `cv/`). Per YAGNI we do **not** add one. Verification for every task = `npm run build` passing (catches RSC server/client boundary errors and type errors) plus targeted manual/Playwright checks. Code steps show complete code, not placeholders.

---

### Task 1: SES email module + dependency + env + IAM

**Goal:** A single email module that sends branded internal notifications via SES, plus the dependency, env vars, and IAM permission it needs.

**Files:**
- Modify: `package.json` (add `@aws-sdk/client-sesv2`)
- Create: `lib/email.ts`
- Modify: `.env.production.local` (add the two new vars locally for testing)
- IAM: add `ses:SendEmail` to `pitchscout-lab-s3-policy`

**Acceptance Criteria:**
- [ ] `@aws-sdk/client-sesv2` installed and in `package.json` dependencies.
- [ ] `lib/email.ts` exports `sendWaitlistNotification({name,email})` and `sendContactMessage({name,email,message})`.
- [ ] SES client uses the **default credential provider chain** (no explicit `credentials:` passed).
- [ ] `pitchscout-lab-s3` IAM user can call `ses:SendEmail` on the `pitchscout.ai` identity.
- [ ] `npm run build` passes.

**Verify:** `npm run build` → completes with no type errors.

**Steps:**

- [ ] **Step 1: Install the SES SDK**

```bash
npm install @aws-sdk/client-sesv2@^3.1051.0
```

- [ ] **Step 2: Create `lib/email.ts`**

```ts
import { SESv2Client, SendEmailCommand } from '@aws-sdk/client-sesv2'

// Default credential provider chain (no explicit credentials): reads
// AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY from env on Vercel today, and an
// IAM role automatically if/when this app moves to AWS. Portable either way.
const ses = new SESv2Client({ region: process.env.AWS_REGION || 'us-east-1' })

const FROM_EMAIL = process.env.WAITLIST_FROM_EMAIL || 'support@pitchscout.ai'
const NOTIFY_EMAIL = process.env.WAITLIST_NOTIFY_EMAIL || 'dpalmer.it@gmail.com'

// Brand tokens (mirror the site design system)
const INK = '#11151C'
const SURFACE = '#141920'
const BORDER = '#1e2535'
const PAPER = '#F6F4EF'
const MUTED = '#9aa5b1'
const GREEN = '#36D17D'

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function row(label: string, value: string): string {
  return `
    <tr>
      <td style="padding:10px 16px;border-bottom:1px solid ${BORDER};color:${MUTED};font-size:12px;text-transform:uppercase;letter-spacing:0.08em;white-space:nowrap;vertical-align:top;">${label}</td>
      <td style="padding:10px 16px;border-bottom:1px solid ${BORDER};color:${PAPER};font-size:14px;">${value}</td>
    </tr>`
}

function shell(heading: string, rowsHtml: string): string {
  return `<!doctype html><html><body style="margin:0;background:${INK};padding:24px;font-family:Helvetica,Arial,sans-serif;">
    <table role="presentation" width="100%" style="max-width:560px;margin:0 auto;background:${SURFACE};border:1px solid ${BORDER};border-radius:12px;overflow:hidden;">
      <tr><td style="padding:20px 24px;border-bottom:1px solid ${BORDER};">
        <div style="color:${GREEN};font-size:11px;font-weight:700;letter-spacing:0.18em;text-transform:uppercase;">PitchScout AI</div>
        <div style="color:${PAPER};font-size:18px;font-weight:700;margin-top:4px;">${heading}</div>
      </td></tr>
      <tr><td style="padding:8px 8px 16px;"><table role="presentation" width="100%">${rowsHtml}</table></td></tr>
    </table>
  </body></html>`
}

async function sendEmail(opts: {
  to: string
  replyTo?: string
  subject: string
  html: string
}): Promise<void> {
  await ses.send(
    new SendEmailCommand({
      FromEmailAddress: `PitchScout AI <${FROM_EMAIL}>`,
      Destination: { ToAddresses: [opts.to] },
      ReplyToAddresses: opts.replyTo ? [opts.replyTo] : undefined,
      Content: {
        Simple: {
          Subject: { Data: opts.subject, Charset: 'UTF-8' },
          Body: { Html: { Data: opts.html, Charset: 'UTF-8' } },
        },
      },
    }),
  )
}

export async function sendWaitlistNotification(input: {
  name: string
  email: string
}): Promise<void> {
  const ts = new Date().toISOString()
  const rows =
    row('Name', escapeHtml(input.name)) +
    row('Email', escapeHtml(input.email)) +
    row('Source', 'Landing page waitlist') +
    row('Received', ts)
  await sendEmail({
    to: NOTIFY_EMAIL,
    replyTo: input.email,
    subject: `New waitlist signup — ${input.name}`,
    html: shell('New waitlist signup', rows),
  })
}

export async function sendContactMessage(input: {
  name: string
  email: string
  message: string
}): Promise<void> {
  const ts = new Date().toISOString()
  const rows =
    row('Name', escapeHtml(input.name)) +
    row('Email', escapeHtml(input.email)) +
    row('Message', escapeHtml(input.message).replace(/\n/g, '<br>')) +
    row('Source', 'Contact page') +
    row('Received', ts)
  await sendEmail({
    to: NOTIFY_EMAIL,
    replyTo: input.email,
    subject: `Contact form — ${input.name}`,
    html: shell('New contact message', rows),
  })
}
```

- [ ] **Step 3: Add env vars to `.env.production.local`** (for local `npm run build`/runtime testing). Append:

```
WAITLIST_FROM_EMAIL=support@pitchscout.ai
WAITLIST_NOTIFY_EMAIL=dpalmer.it@gmail.com
```

> The same two vars must also be added in the Vercel dashboard (Settings → Environment Variables) before production works. Note this in the PR description; it is a manual deploy step.

- [ ] **Step 4: Add `ses:SendEmail` to the lab IAM user.** The CLI in this environment has admin access. Run:

```bash
aws iam put-user-policy --user-name pitchscout-lab-s3 --policy-name pitchscout-lab-ses-send --policy-document '{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ses:SendEmail",
      "Resource": "arn:aws:ses:us-east-1:485231031194:identity/pitchscout.ai"
    }
  ]
}'
```

Verify it attached:

```bash
aws iam get-user-policy --user-name pitchscout-lab-s3 --policy-name pitchscout-lab-ses-send --query 'PolicyDocument.Statement[0].Action' --output text
```

Expected: `ses:SendEmail`

- [ ] **Step 5: Build**

Run: `npm run build`
Expected: build completes, no type errors.

- [ ] **Step 6: Commit**

```bash
git add package.json package-lock.json lib/email.ts
git commit -m "feat(email): SES notification module (waitlist + contact)"
```

---

### Task 2: Waitlist API route

**Goal:** `POST /api/waitlist` validates `{name,email}`, drops honeypot hits, and sends the waitlist notification.

**Files:**
- Create: `app/api/waitlist/route.ts`

**Acceptance Criteria:**
- [ ] Valid `{name,email}` → `200 {ok:true}` and an email is sent.
- [ ] Missing/invalid name or email → `400 {ok:false,error}` (no send).
- [ ] Non-empty honeypot `company` field → `200 {ok:true}` with no send.
- [ ] SES failure → `500 {ok:false}`.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; manual `curl` (Step 3) returns the right codes.

**Steps:**

- [ ] **Step 1: Create `app/api/waitlist/route.ts`**

```ts
import { NextResponse } from 'next/server'
import { sendWaitlistNotification } from '@/lib/email'

export const runtime = 'nodejs'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export async function POST(req: Request) {
  let body: { name?: unknown; email?: unknown; company?: unknown }
  try {
    body = await req.json()
  } catch {
    return NextResponse.json({ ok: false, error: 'Invalid request.' }, { status: 400 })
  }

  const name = typeof body.name === 'string' ? body.name.trim() : ''
  const email = typeof body.email === 'string' ? body.email.trim() : ''
  const honeypot = typeof body.company === 'string' ? body.company : ''

  // Bot filled the hidden field — pretend success, send nothing.
  if (honeypot) return NextResponse.json({ ok: true })

  if (!name || name.length > 100) {
    return NextResponse.json({ ok: false, error: 'Please enter your name.' }, { status: 400 })
  }
  if (!email || email.length > 200 || !EMAIL_RE.test(email)) {
    return NextResponse.json({ ok: false, error: 'Please enter a valid email address.' }, { status: 400 })
  }

  try {
    await sendWaitlistNotification({ name, email })
    return NextResponse.json({ ok: true })
  } catch (err) {
    console.error('waitlist send failed', err)
    return NextResponse.json({ ok: false, error: 'Something went wrong. Please try again.' }, { status: 500 })
  }
}
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes; `/api/waitlist` listed as a route.

- [ ] **Step 3: Manual smoke test** (optional, requires `npm run dev` + valid AWS env):

```bash
curl -s -X POST localhost:3000/api/waitlist -H 'content-type: application/json' -d '{"name":"Test User","email":"bad"}'   # expect 400
curl -s -X POST localhost:3000/api/waitlist -H 'content-type: application/json' -d '{"name":"Test User","email":"you@example.com","company":"x"}'  # expect {"ok":true}, no email
```

- [ ] **Step 4: Commit**

```bash
git add app/api/waitlist/route.ts
git commit -m "feat(api): POST /api/waitlist with validation + honeypot"
```

---

### Task 3: Contact API route

**Goal:** `POST /api/contact` mirrors the waitlist route but adds a required `message` field.

**Files:**
- Create: `app/api/contact/route.ts`

**Acceptance Criteria:**
- [ ] Valid `{name,email,message}` → `200 {ok:true}` and an email is sent.
- [ ] Missing/invalid name, email, or empty message → `400 {ok:false,error}`.
- [ ] Honeypot `company` non-empty → `200 {ok:true}`, no send.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes.

**Steps:**

- [ ] **Step 1: Create `app/api/contact/route.ts`**

```ts
import { NextResponse } from 'next/server'
import { sendContactMessage } from '@/lib/email'

export const runtime = 'nodejs'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export async function POST(req: Request) {
  let body: { name?: unknown; email?: unknown; message?: unknown; company?: unknown }
  try {
    body = await req.json()
  } catch {
    return NextResponse.json({ ok: false, error: 'Invalid request.' }, { status: 400 })
  }

  const name = typeof body.name === 'string' ? body.name.trim() : ''
  const email = typeof body.email === 'string' ? body.email.trim() : ''
  const message = typeof body.message === 'string' ? body.message.trim() : ''
  const honeypot = typeof body.company === 'string' ? body.company : ''

  if (honeypot) return NextResponse.json({ ok: true })

  if (!name || name.length > 100) {
    return NextResponse.json({ ok: false, error: 'Please enter your name.' }, { status: 400 })
  }
  if (!email || email.length > 200 || !EMAIL_RE.test(email)) {
    return NextResponse.json({ ok: false, error: 'Please enter a valid email address.' }, { status: 400 })
  }
  if (!message || message.length > 4000) {
    return NextResponse.json({ ok: false, error: 'Please enter a message (under 4000 characters).' }, { status: 400 })
  }

  try {
    await sendContactMessage({ name, email, message })
    return NextResponse.json({ ok: true })
  } catch (err) {
    console.error('contact send failed', err)
    return NextResponse.json({ ok: false, error: 'Something went wrong. Please try again.' }, { status: 500 })
  }
}
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes; `/api/contact` listed.

- [ ] **Step 3: Commit**

```bash
git add app/api/contact/route.ts
git commit -m "feat(api): POST /api/contact with validation + honeypot"
```

---

### Task 4: WaitlistForm component + EarlyAccess integration

**Goal:** A client form (name + email) posting to `/api/waitlist`, with loading/success/error states and a honeypot, wired into the `EarlyAccess` section.

**Files:**
- Create: `app/components/WaitlistForm.tsx`
- Modify: `app/components/EarlyAccess.tsx`

**Acceptance Criteria:**
- [ ] Form has name + email inputs, a hidden `company` honeypot, and a submit button.
- [ ] Submitting shows a loading state, then either a success panel ("You're on the list") or an inline error.
- [ ] A Privacy Policy link sits near the submit button (→ `/privacy`).
- [ ] `EarlyAccess` renders `<WaitlistForm />` in place of the old static trust list (trust items kept as supporting copy).
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; visual check in Task 12.

**Steps:**

- [ ] **Step 1: Create `app/components/WaitlistForm.tsx`**

```tsx
'use client'
import { useState, FormEvent } from 'react'
import { CheckCircle, CircleNotch } from '@phosphor-icons/react'

type State = 'idle' | 'loading' | 'success' | 'error'

export default function WaitlistForm() {
  const [state, setState] = useState<State>('idle')
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [company, setCompany] = useState('') // honeypot

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setState('loading')
    setError('')
    try {
      const res = await fetch('/api/waitlist', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name, email, company }),
      })
      const data = await res.json()
      if (res.ok && data.ok) {
        setState('success')
      } else {
        setState('error')
        setError(data.error || 'Something went wrong. Please try again.')
      }
    } catch {
      setState('error')
      setError('Network error. Please try again or email support@pitchscout.ai.')
    }
  }

  if (state === 'success') {
    return (
      <div
        className="flex items-start gap-4 p-6 rounded-xl border"
        style={{ background: 'rgba(54,209,125,0.06)', borderColor: 'rgba(54,209,125,0.28)' }}
      >
        <CheckCircle size={24} weight="fill" style={{ color: '#36D17D', flexShrink: 0, marginTop: 2 }} />
        <div>
          <div className="font-bold text-base mb-1" style={{ color: '#F6F4EF' }}>You&apos;re on the list.</div>
          <div className="text-sm leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>
            We&apos;ll reach out with priority access before the fall season. Thanks for your interest in PitchScout AI.
          </div>
        </div>
      </div>
    )
  }

  const inputStyle =
    'w-full px-4 py-3 rounded-lg text-sm bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.1)] text-[#F6F4EF] placeholder:text-[rgba(246,244,239,0.35)] focus:outline-none focus:border-[rgba(58,157,242,0.5)] transition-colors'

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3">
      {/* Honeypot — hidden from humans, tempting to bots */}
      <input
        type="text"
        name="company"
        value={company}
        onChange={e => setCompany(e.target.value)}
        tabIndex={-1}
        autoComplete="off"
        aria-hidden="true"
        style={{ position: 'absolute', left: '-9999px', width: '1px', height: '1px', opacity: 0 }}
      />

      <input
        type="text"
        required
        placeholder="Your name"
        value={name}
        onChange={e => setName(e.target.value)}
        disabled={state === 'loading'}
        className={inputStyle}
      />
      <input
        type="email"
        required
        placeholder="you@email.com"
        value={email}
        onChange={e => setEmail(e.target.value)}
        disabled={state === 'loading'}
        className={inputStyle}
      />

      <button
        type="submit"
        disabled={state === 'loading'}
        className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-lg font-semibold text-sm tracking-wide uppercase transition-all duration-300 disabled:opacity-60"
        style={{ background: '#36D17D', color: '#11151C' }}
      >
        {state === 'loading' ? (
          <>
            <CircleNotch size={16} weight="bold" className="animate-spin" />
            Joining…
          </>
        ) : (
          'Join the waitlist'
        )}
      </button>

      {state === 'error' && (
        <div className="text-xs" style={{ color: '#ff6b6b' }}>{error}</div>
      )}

      <div className="text-xs mt-1" style={{ color: 'rgba(246,244,239,0.4)' }}>
        No spam. We&apos;ll only email you about early access.{' '}
        <a href="/privacy" className="underline hover:text-[#3A9DF2] transition-colors">Privacy Policy</a>
      </div>
    </form>
  )
}
```

- [ ] **Step 2: Update `app/components/EarlyAccess.tsx`** — replace the right-column trust-list block with the form; keep trust items as a compact list under the headline. Full new file:

```tsx
import { CheckCircle } from '@phosphor-icons/react/dist/ssr'
import ScrollReveal from './ScrollReveal'
import WaitlistForm from './WaitlistForm'

const trustItems = [
  'No subscription fees during early access',
  'Works with footage from any camera or phone',
  'Player privacy fully protected — no names stored',
  'Built for youth academies, clubs, and independent scouts',
]

export default function EarlyAccess() {
  return (
    <section
      id="early-access"
      className="relative z-10 border-t"
      style={{
        borderColor: 'rgba(54,209,125,0.07)',
        background: 'linear-gradient(135deg, rgba(54,209,125,0.04) 0%, transparent 45%, rgba(58,157,242,0.04) 100%)',
      }}
    >
      <div className="max-w-[1100px] mx-auto px-8 md:px-12 py-24 md:py-32">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-20">
          {/* Left: pitch + trust */}
          <ScrollReveal>
            <div>
              <div
                className="text-[11px] font-bold tracking-[0.22em] uppercase mb-4"
                style={{ color: '#36D17D', fontFamily: 'var(--font-space-mono)' }}
              >
                Early Access
              </div>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight leading-none mb-6">
                Be first to scout smarter.
              </h2>
              <p className="leading-relaxed mb-8 max-w-[420px]" style={{ color: 'rgba(246,244,239,0.62)' }}>
                PitchScout AI is launching ahead of the fall season. Join the list and we&apos;ll reach out with priority access — free to try, no commitment required.
              </p>
              <div className="flex flex-col gap-2.5">
                {trustItems.map(text => (
                  <div key={text} className="flex items-start gap-2.5">
                    <CheckCircle size={16} weight="fill" style={{ color: '#36D17D', flexShrink: 0, marginTop: 2 }} />
                    <span className="text-sm leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>{text}</span>
                  </div>
                ))}
              </div>
            </div>
          </ScrollReveal>

          {/* Right: form */}
          <ScrollReveal delay={150}>
            <div
              className="p-6 md:p-8 rounded-2xl border lg:mt-2"
              style={{ background: 'rgba(20,25,32,0.6)', borderColor: 'rgba(54,209,125,0.12)' }}
            >
              <div className="font-bold text-lg mb-1" style={{ color: '#F6F4EF' }}>Request early access</div>
              <div className="text-sm mb-6" style={{ color: 'rgba(246,244,239,0.5)' }}>Takes 10 seconds.</div>
              <WaitlistForm />
            </div>
          </ScrollReveal>
        </div>
      </div>
    </section>
  )
}
```

- [ ] **Step 3: Build**

Run: `npm run build`
Expected: build completes.

- [ ] **Step 4: Commit**

```bash
git add app/components/WaitlistForm.tsx app/components/EarlyAccess.tsx
git commit -m "feat(waitlist): WaitlistForm + EarlyAccess integration"
```

---

### Task 5: ContactForm component

**Goal:** A client form (name + email + message) posting to `/api/contact`, reusing the same state pattern as `WaitlistForm`. Used by the Contact page (Task 11).

**Files:**
- Create: `app/components/ContactForm.tsx`

**Acceptance Criteria:**
- [ ] Form has name + email + message (textarea), hidden `company` honeypot, submit button.
- [ ] Loading/success/error states identical in feel to `WaitlistForm`.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes.

**Steps:**

- [ ] **Step 1: Create `app/components/ContactForm.tsx`**

```tsx
'use client'
import { useState, FormEvent } from 'react'
import { CheckCircle, CircleNotch } from '@phosphor-icons/react'

type State = 'idle' | 'loading' | 'success' | 'error'

export default function ContactForm() {
  const [state, setState] = useState<State>('idle')
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [company, setCompany] = useState('') // honeypot

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setState('loading')
    setError('')
    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name, email, message, company }),
      })
      const data = await res.json()
      if (res.ok && data.ok) {
        setState('success')
      } else {
        setState('error')
        setError(data.error || 'Something went wrong. Please try again.')
      }
    } catch {
      setState('error')
      setError('Network error. Please try again or email support@pitchscout.ai.')
    }
  }

  if (state === 'success') {
    return (
      <div
        className="flex items-start gap-4 p-6 rounded-xl border"
        style={{ background: 'rgba(54,209,125,0.06)', borderColor: 'rgba(54,209,125,0.28)' }}
      >
        <CheckCircle size={24} weight="fill" style={{ color: '#36D17D', flexShrink: 0, marginTop: 2 }} />
        <div>
          <div className="font-bold text-base mb-1" style={{ color: '#F6F4EF' }}>Message sent.</div>
          <div className="text-sm leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>
            Thanks for reaching out — we&apos;ll get back to you at the email you provided.
          </div>
        </div>
      </div>
    )
  }

  const inputStyle =
    'w-full px-4 py-3 rounded-lg text-sm bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.1)] text-[#F6F4EF] placeholder:text-[rgba(246,244,239,0.35)] focus:outline-none focus:border-[rgba(58,157,242,0.5)] transition-colors'

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3">
      <input
        type="text"
        name="company"
        value={company}
        onChange={e => setCompany(e.target.value)}
        tabIndex={-1}
        autoComplete="off"
        aria-hidden="true"
        style={{ position: 'absolute', left: '-9999px', width: '1px', height: '1px', opacity: 0 }}
      />

      <input type="text" required placeholder="Your name" value={name} onChange={e => setName(e.target.value)} disabled={state === 'loading'} className={inputStyle} />
      <input type="email" required placeholder="you@email.com" value={email} onChange={e => setEmail(e.target.value)} disabled={state === 'loading'} className={inputStyle} />
      <textarea required placeholder="How can we help?" value={message} onChange={e => setMessage(e.target.value)} disabled={state === 'loading'} rows={5} className={inputStyle + ' resize-y'} />

      <button
        type="submit"
        disabled={state === 'loading'}
        className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-lg font-semibold text-sm tracking-wide uppercase transition-all duration-300 disabled:opacity-60"
        style={{ background: '#36D17D', color: '#11151C' }}
      >
        {state === 'loading' ? (
          <>
            <CircleNotch size={16} weight="bold" className="animate-spin" />
            Sending…
          </>
        ) : (
          'Send message'
        )}
      </button>

      {state === 'error' && <div className="text-xs" style={{ color: '#ff6b6b' }}>{error}</div>}
    </form>
  )
}
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes.

- [ ] **Step 3: Commit**

```bash
git add app/components/ContactForm.tsx
git commit -m "feat(contact): ContactForm component"
```

---

### Task 6: Hero CTA row + remove duplicate brand mark

**Goal:** Replace the single "How it works" link with a three-action CTA row (Join the waitlist / How it works / Log in), and remove the standalone 160px brand mark (the nav already carries the lockup).

**Files:**
- Modify: `app/components/Hero.tsx`

**Acceptance Criteria:**
- [ ] CTA row shows: primary "Join the waitlist" (→ `#early-access`), secondary "How it works" (→ `#how`), and "Log in" (→ `/lab`).
- [ ] The standalone `<PitchScoutMark size={160} …>` + adjacent wordmark block is removed; the eyebrow + headline remain.
- [ ] Body copy opacity raised from `0.5`/`0.45` to `0.62`.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; visual check in Task 12.

**Steps:**

- [ ] **Step 1: Edit `app/components/Hero.tsx`.** Remove the unused imports + the feature-mark block, raise text opacity, and replace the CTA block.

Remove this import line:

```tsx
import PitchScoutMark, { PitchScoutWordmark } from './PitchScoutMark'
```

Remove the entire "Feature mark" `motion.div` (the block rendering `PitchScoutMark size={160}` and `PitchScoutWordmark`).

Change the sub-paragraph color from `rgba(246,244,239,0.5)` to `rgba(246,244,239,0.62)`, and the trust text color from `rgba(246,244,239,0.45)` to `rgba(246,244,239,0.62)`.

Replace the CTA `motion.div` (the one containing only the "How it works" anchor) with:

```tsx
{/* CTA row */}
<motion.div {...fadeUp(0.44)} className="flex gap-3 flex-wrap items-center mb-10">
  <a
    href="#early-access"
    className="inline-flex items-center gap-2 px-6 py-3 rounded font-semibold text-sm tracking-wide uppercase transition-all duration-300"
    style={{ background: '#36D17D', color: '#11151C', textDecoration: 'none' }}
  >
    Join the waitlist
  </a>
  <a
    href="#how"
    className="inline-flex items-center gap-2 px-6 py-3 rounded font-semibold text-sm tracking-wide uppercase border transition-all duration-300 text-[#F6F4EF] border-[rgba(255,255,255,0.14)] hover:text-[#3A9DF2] hover:border-[rgba(58,157,242,0.4)]"
    style={{ textDecoration: 'none' }}
  >
    How it works
  </a>
  <a
    href="/lab"
    className="inline-flex items-center gap-2 px-4 py-3 text-sm font-medium tracking-wide transition-colors duration-200 text-[rgba(246,244,239,0.55)] hover:text-[#F6F4EF]"
    style={{ textDecoration: 'none' }}
  >
    Log in
  </a>
</motion.div>
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes with no "unused import" or undefined-component errors.

- [ ] **Step 3: Commit**

```bash
git add app/components/Hero.tsx
git commit -m "feat(hero): three-action CTA row + remove duplicate brand mark"
```

---

### Task 7: Nav — Log in link

**Goal:** Add a persistent "Log in" button (→ `/lab`) to the nav, in both the desktop link list and the mobile menu.

**Files:**
- Modify: `app/components/Nav.tsx`

**Acceptance Criteria:**
- [ ] Desktop: a bordered "Log in" button appears at the right of the nav.
- [ ] Mobile menu: a "Log in" entry appears alongside "How it works".
- [ ] Links point to `/lab`.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; visual check in Task 12.

**Steps:**

- [ ] **Step 1: Edit `app/components/Nav.tsx`.** In the desktop `motion.ul`, after the existing `links.map(...)` `<li>` list, add a Log in button list item:

```tsx
<li>
  <a
    href="/lab"
    className="inline-flex items-center px-4 py-2 rounded-lg text-sm font-semibold border transition-all duration-200 text-[#F6F4EF] border-[rgba(255,255,255,0.16)] hover:border-[rgba(58,157,242,0.45)] hover:text-[#3A9DF2]"
    style={{ textDecoration: 'none' }}
  >
    Log in
  </a>
</li>
```

In the mobile `AnimatePresence` menu, after the `links.map(...)` block, add:

```tsx
<a
  href="/lab"
  onClick={() => setOpen(false)}
  className="py-4 text-base transition-colors duration-200"
  style={{ color: '#3A9DF2', textDecoration: 'none' }}
>
  Log in
</a>
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes.

- [ ] **Step 3: Commit**

```bash
git add app/components/Nav.tsx
git commit -m "feat(nav): persistent Log in button (desktop + mobile)"
```

---

### Task 8: Footer (year + page links) + globals.css cleanup & contrast

**Goal:** Fix the footer year, add links to the five new pages, delete dead CSS, and raise the recurring low-contrast body-text opacity across the remaining sections.

**Files:**
- Modify: `app/components/Footer.tsx`
- Modify: `app/globals.css`
- Modify: `app/components/HowItWorks.tsx`
- Modify: `app/components/SampleAnalysis.tsx`

**Acceptance Criteria:**
- [ ] Footer shows `© 2026` and links to About, FAQ, Privacy, Terms, Contact.
- [ ] `globals.css` no longer contains `.reveal`, `.float-card`, `.bloom-dot`, `@keyframes float`, `@keyframes bloom`, or their reduced-motion blocks.
- [ ] Recurring `rgba(246,244,239,0.5)`/`0.45` body text in HowItWorks + SampleAnalysis raised to `0.62`.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; `grep -n "float-card\|bloom-dot\|\.reveal" app/globals.css` returns nothing.

**Steps:**

- [ ] **Step 1: Replace `app/components/Footer.tsx`**

```tsx
import { PitchScoutWordmark } from './PitchScoutMark'

const pageLinks = [
  { href: '/about', label: 'About' },
  { href: '/faq', label: 'FAQ' },
  { href: '/contact', label: 'Contact' },
  { href: '/privacy', label: 'Privacy' },
  { href: '/terms', label: 'Terms' },
]

export default function Footer() {
  return (
    <footer className="relative z-10 border-t" style={{ borderColor: 'rgba(54,209,125,0.07)' }}>
      <div className="max-w-[1100px] mx-auto px-8 md:px-12 py-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-5">
        <a href="/" style={{ textDecoration: 'none', lineHeight: 1 }}>
          <PitchScoutWordmark size={18} dark />
        </a>
        <ul className="flex gap-6 list-none m-0 p-0 flex-wrap">
          {pageLinks.map(l => (
            <li key={l.href}>
              <a
                href={l.href}
                className="text-xs transition-colors duration-200 text-[rgba(246,244,239,0.5)] hover:text-[#F6F4EF]"
                style={{ textDecoration: 'none' }}
              >
                {l.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="text-xs" style={{ color: 'rgba(246,244,239,0.3)', fontFamily: 'var(--font-space-mono)' }}>
          &copy; 2026 PitchScout AI. All rights reserved.
        </div>
      </div>
    </footer>
  )
}
```

- [ ] **Step 2: Edit `app/globals.css`** — delete the dead animation/reveal CSS. Remove these blocks entirely: `@keyframes float`, `@keyframes bloom`, `.float-card`, `.bloom-dot`, `.reveal`, `.reveal.visible`, and the `.float-card` / `.bloom-dot` / `.reveal` entries inside the `@media (prefers-reduced-motion: reduce)` block. Keep `body`, `body::before`, and the `.animate-* { animation: none }` reduced-motion entries. Resulting file:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  background-color: #11151C;
  color: #F6F4EF;
  overflow-x: hidden;
}

body::before {
  content: '';
  position: fixed;
  inset: 0;
  background-image:
    repeating-linear-gradient(0deg, transparent, transparent 60px, rgba(54,209,125,0.016) 60px, rgba(54,209,125,0.016) 61px),
    repeating-linear-gradient(90deg, transparent, transparent 60px, rgba(58,157,242,0.011) 60px, rgba(58,157,242,0.011) 61px);
  pointer-events: none;
  z-index: 0;
}

@media (prefers-reduced-motion: reduce) {
  .animate-pulse,
  .animate-spin,
  .animate-bounce,
  .animate-ping {
    animation: none;
  }
}
```

- [ ] **Step 3: Raise contrast in `app/components/HowItWorks.tsx`.** Replace each occurrence of `rgba(246,244,239,0.5)` with `rgba(246,244,239,0.62)` (two occurrences: the intro `<p>` and the step `description` `<p>`).

- [ ] **Step 4: Raise contrast in `app/components/SampleAnalysis.tsx`.** Replace the intro `<p>` color `rgba(246,244,239,0.5)` with `rgba(246,244,239,0.62)`. (Leave the small metric `note` / metadata labels at their current values — they are intentionally secondary and raising them clutters the bento.)

- [ ] **Step 5: Build + grep**

Run: `npm run build`
Expected: build completes.
Run: `grep -n "float-card\|bloom-dot\|\.reveal" app/globals.css`
Expected: no output.

- [ ] **Step 6: Commit**

```bash
git add app/components/Footer.tsx app/globals.css app/components/HowItWorks.tsx app/components/SampleAnalysis.tsx
git commit -m "feat(polish): footer year+links, dead-CSS cleanup, contrast bump"
```

---

### Task 9: PageShell + About + FAQ pages

**Goal:** A shared layout wrapper for static pages, plus the About and FAQ pages with real copy.

**Files:**
- Create: `app/components/PageShell.tsx`
- Create: `app/about/page.tsx`
- Create: `app/faq/page.tsx`

**Acceptance Criteria:**
- [ ] `PageShell` renders Nav + a centered prose container + Footer, on the site's ink background.
- [ ] `/about` and `/faq` render through `PageShell` with `metadata` (title + description).
- [ ] FAQ answers match landing claims (5 GB limit, MP4/MOV/AVI, free during early access, no names stored).
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; routes `/about`, `/faq` listed.

**Steps:**

- [ ] **Step 1: Create `app/components/PageShell.tsx`**

```tsx
import Nav from './Nav'
import Footer from './Footer'

export default function PageShell({
  eyebrow,
  title,
  intro,
  children,
}: {
  eyebrow: string
  title: string
  intro?: string
  children: React.ReactNode
}) {
  return (
    <>
      <Nav />
      <main className="relative z-10 min-h-[100dvh]">
        <div className="max-w-[760px] mx-auto px-8 md:px-12 pt-32 pb-24">
          <div
            className="text-[11px] font-bold tracking-[0.22em] uppercase mb-3"
            style={{ color: '#36D17D', fontFamily: 'var(--font-space-mono)' }}
          >
            {eyebrow}
          </div>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-none mb-5">{title}</h1>
          {intro && (
            <p className="text-base leading-relaxed mb-12 max-w-[600px]" style={{ color: 'rgba(246,244,239,0.62)' }}>
              {intro}
            </p>
          )}
          <div className="flex flex-col gap-8">{children}</div>
        </div>
      </main>
      <Footer />
    </>
  )
}
```

- [ ] **Step 2: Create `app/about/page.tsx`**

```tsx
import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'

export const metadata: Metadata = {
  title: 'About — PitchScout AI',
  description: 'PitchScout AI turns match footage into actionable player insights using computer vision built for youth football.',
}

const paras = [
  'PitchScout AI was built on a simple idea: every player deserves the kind of performance analysis that, until now, only elite academies could afford.',
  'Professional clubs spend fortunes on analysts who break down footage frame by frame. We use computer vision to do the same work automatically — tracking every touch, run, and decision a player makes across a full match — and deliver it as a clear, coach-ready report.',
  'No specialist hardware. No manual tagging. Upload footage from any camera or phone, tell us which player to follow, and let the AI handle the rest. The result is an objective, repeatable read on a player’s technical scores, positioning patterns, and areas to develop.',
  'We are launching ahead of the fall season for youth academies, clubs, and independent scouts who want a sharper, faster way to evaluate talent.',
]

export default function AboutPage() {
  return (
    <PageShell eyebrow="About" title="Scouting, made objective." intro="What PitchScout AI is, and why we built it.">
      {paras.map((p, i) => (
        <p key={i} className="text-base leading-relaxed" style={{ color: 'rgba(246,244,239,0.72)' }}>{p}</p>
      ))}
    </PageShell>
  )
}
```

- [ ] **Step 3: Create `app/faq/page.tsx`**

```tsx
import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'

export const metadata: Metadata = {
  title: 'FAQ — PitchScout AI',
  description: 'Common questions about PitchScout AI: supported footage, file sizes, turnaround, pricing, and player privacy.',
}

const faqs = [
  {
    q: 'What footage do I need?',
    a: 'Any match footage from a phone, sideline camera, or tactical camera works. You can upload MP4, MOV, or AVI files up to 5 GB. Clearer, wider angles produce better tracking, but you don’t need professional equipment.',
  },
  {
    q: 'Which player does it analyse?',
    a: 'You tell us. Enter the jersey number, position, and age group before uploading, and the AI tracks that player throughout the entire match.',
  },
  {
    q: 'How long does analysis take?',
    a: 'You’ll receive a detailed report once analysis is complete. Processing time depends on the length of the footage — you don’t need to wait around; we’ll notify you when it’s ready.',
  },
  {
    q: 'What does the report include?',
    a: 'Technical scores, positioning patterns, decision-making metrics, and concrete coaching recommendations — the kind of breakdown a professional analyst would produce, generated automatically.',
  },
  {
    q: 'How much does it cost?',
    a: 'PitchScout AI is free to try during early access, with no subscription fees and no commitment required.',
  },
  {
    q: 'Is player data private?',
    a: 'Yes. Player privacy is fully protected — no player names are stored. Footage is processed securely and used only to generate your report.',
  },
  {
    q: 'Who is it for?',
    a: 'Youth academies, clubs, and independent scouts who want faster, more objective player evaluation without an in-house analytics team.',
  },
]

export default function FaqPage() {
  return (
    <PageShell eyebrow="FAQ" title="Questions, answered." intro="Everything you might want to know before joining the waitlist.">
      {faqs.map(({ q, a }) => (
        <div key={q} className="pb-6 border-b last:border-b-0" style={{ borderColor: 'rgba(54,209,125,0.08)' }}>
          <h2 className="font-bold text-lg mb-2" style={{ color: '#F6F4EF' }}>{q}</h2>
          <p className="text-base leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>{a}</p>
        </div>
      ))}
    </PageShell>
  )
}
```

- [ ] **Step 4: Build**

Run: `npm run build`
Expected: build completes; `/about` and `/faq` listed as static routes.

- [ ] **Step 5: Commit**

```bash
git add app/components/PageShell.tsx app/about/page.tsx app/faq/page.tsx
git commit -m "feat(pages): PageShell + About + FAQ"
```

---

### Task 10: Privacy + Terms pages (draft)

**Goal:** Privacy Policy and Terms of Service pages with drafted boilerplate, each topped by a clear `DRAFT — pending legal review` banner.

**Files:**
- Create: `app/components/DraftBanner.tsx`
- Create: `app/privacy/page.tsx`
- Create: `app/terms/page.tsx`

**Acceptance Criteria:**
- [ ] Both pages render through `PageShell` with `metadata`.
- [ ] Both display the `DRAFT — pending legal review` banner at the top.
- [ ] Privacy covers: data collected (name, email, footage), use, retention, the no-names claim, contact. Terms covers: acceptance, beta disclaimer, acceptable use, IP, liability, contact.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; `/privacy`, `/terms` listed.

**Steps:**

- [ ] **Step 1: Create `app/components/DraftBanner.tsx`**

```tsx
import { Warning } from '@phosphor-icons/react/dist/ssr'

export default function DraftBanner() {
  return (
    <div
      className="flex items-start gap-3 p-4 rounded-xl border mb-2"
      style={{ background: 'rgba(245,158,11,0.06)', borderColor: 'rgba(245,158,11,0.25)' }}
    >
      <Warning size={18} weight="fill" style={{ color: '#f59e0b', flexShrink: 0, marginTop: 1 }} />
      <span className="text-xs leading-relaxed" style={{ color: 'rgba(246,244,239,0.7)' }}>
        <strong style={{ color: '#f59e0b' }}>DRAFT — pending legal review.</strong> This document is placeholder copy and is not yet a binding legal agreement. It will be replaced before public launch.
      </span>
    </div>
  )
}
```

- [ ] **Step 2: Create `app/privacy/page.tsx`**

```tsx
import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'
import DraftBanner from '@/app/components/DraftBanner'

export const metadata: Metadata = {
  title: 'Privacy Policy — PitchScout AI',
  description: 'How PitchScout AI collects, uses, and protects your data.',
}

const sections = [
  {
    h: '1. Information we collect',
    p: 'When you join our waitlist or contact us, we collect the name and email address you provide. When you use the product, we process the match footage you upload and the player details you enter (such as jersey number, position, and age group).',
  },
  {
    h: '2. How we use it',
    p: 'We use your contact details to communicate with you about early access and support. We use uploaded footage solely to generate the performance report you request. We do not sell your personal information.',
  },
  {
    h: '3. Player privacy',
    p: 'Player privacy is a core commitment. We do not store player names. Analysis is tied to the player details you enter (such as a jersey number), not to a personal identity.',
  },
  {
    h: '4. Data retention',
    p: 'We retain uploaded footage and generated reports only as long as needed to provide the service, after which they may be deleted. You can request deletion of your data at any time.',
  },
  {
    h: '5. Security',
    p: 'Footage is transmitted and stored securely. We restrict access to personal data to what is necessary to operate the service.',
  },
  {
    h: '6. Contact',
    p: 'For any privacy question or to request deletion of your data, email support@pitchscout.ai.',
  },
]

export default function PrivacyPage() {
  return (
    <PageShell eyebrow="Legal" title="Privacy Policy" intro="Last updated: June 2026.">
      <DraftBanner />
      {sections.map(({ h, p }) => (
        <div key={h}>
          <h2 className="font-bold text-lg mb-2" style={{ color: '#F6F4EF' }}>{h}</h2>
          <p className="text-base leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>{p}</p>
        </div>
      ))}
    </PageShell>
  )
}
```

- [ ] **Step 3: Create `app/terms/page.tsx`**

```tsx
import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'
import DraftBanner from '@/app/components/DraftBanner'

export const metadata: Metadata = {
  title: 'Terms of Service — PitchScout AI',
  description: 'The terms governing your use of PitchScout AI.',
}

const sections = [
  {
    h: '1. Acceptance',
    p: 'By accessing or using PitchScout AI, you agree to these terms. If you do not agree, do not use the service.',
  },
  {
    h: '2. Early access / beta',
    p: 'PitchScout AI is offered during an early-access period. Features may change, and the service is provided on an "as is" and "as available" basis without warranties of any kind.',
  },
  {
    h: '3. Acceptable use',
    p: 'You agree to upload only footage you have the right to use, and to use the service lawfully. You may not attempt to disrupt, reverse engineer, or misuse the platform.',
  },
  {
    h: '4. Intellectual property',
    p: 'You retain ownership of the footage you upload. PitchScout AI retains all rights to the platform, models, and generated report formats.',
  },
  {
    h: '5. Limitation of liability',
    p: 'To the maximum extent permitted by law, PitchScout AI is not liable for indirect or consequential damages arising from your use of the service. Analysis is provided for informational purposes and does not guarantee any outcome.',
  },
  {
    h: '6. Contact',
    p: 'Questions about these terms? Email support@pitchscout.ai.',
  },
]

export default function TermsPage() {
  return (
    <PageShell eyebrow="Legal" title="Terms of Service" intro="Last updated: June 2026.">
      <DraftBanner />
      {sections.map(({ h, p }) => (
        <div key={h}>
          <h2 className="font-bold text-lg mb-2" style={{ color: '#F6F4EF' }}>{h}</h2>
          <p className="text-base leading-relaxed" style={{ color: 'rgba(246,244,239,0.62)' }}>{p}</p>
        </div>
      ))}
    </PageShell>
  )
}
```

- [ ] **Step 4: Build**

Run: `npm run build`
Expected: build completes; `/privacy`, `/terms` listed.

- [ ] **Step 5: Commit**

```bash
git add app/components/DraftBanner.tsx app/privacy/page.tsx app/terms/page.tsx
git commit -m "feat(pages): Privacy + Terms (draft, pending legal review)"
```

---

### Task 11: Contact page

**Goal:** A `/contact` page rendering `ContactForm` through `PageShell`.

**Files:**
- Create: `app/contact/page.tsx`

**Acceptance Criteria:**
- [ ] `/contact` renders via `PageShell` with `metadata`, plus the `ContactForm`.
- [ ] Includes a direct `mailto:support@pitchscout.ai` fallback line.
- [ ] `npm run build` passes.

**Verify:** `npm run build` passes; `/contact` listed.

**Steps:**

- [ ] **Step 1: Create `app/contact/page.tsx`**

```tsx
import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'
import ContactForm from '@/app/components/ContactForm'

export const metadata: Metadata = {
  title: 'Contact — PitchScout AI',
  description: 'Get in touch with the PitchScout AI team.',
}

export default function ContactPage() {
  return (
    <PageShell eyebrow="Contact" title="Get in touch." intro="Questions about early access, footage, or anything else? Send us a note and we’ll get back to you.">
      <div className="max-w-[480px] w-full">
        <ContactForm />
        <div className="text-xs mt-6" style={{ color: 'rgba(246,244,239,0.4)' }}>
          Prefer email? Reach us directly at{' '}
          <a href="mailto:support@pitchscout.ai" className="underline hover:text-[#3A9DF2] transition-colors">support@pitchscout.ai</a>.
        </div>
      </div>
    </PageShell>
  )
}
```

- [ ] **Step 2: Build**

Run: `npm run build`
Expected: build completes; `/contact` listed.

- [ ] **Step 3: Commit**

```bash
git add app/contact/page.tsx
git commit -m "feat(pages): Contact page with form + mailto fallback"
```

---

### Task 12: Full build + visual QA verification

**Goal:** Confirm the whole site builds clean and every change renders correctly across the landing page and the five new pages.

**Files:** none (verification only)

**Acceptance Criteria:**
- [ ] `npm run build` passes with no errors.
- [ ] Landing page: Hero shows three CTAs; "Join the waitlist" scrolls to the form; nav shows Log in; footer shows 2026 + five page links.
- [ ] Waitlist form submits and shows the success state (against real or dev SES).
- [ ] All five pages (`/about`, `/faq`, `/privacy`, `/terms`, `/contact`) render via `PageShell`; Privacy/Terms show the draft banner.
- [ ] No new console errors beyond known doubleclick/YouTube ad noise.

**Verify:** `npm run build` → success; Playwright screenshots confirm each route.

**Steps:**

- [ ] **Step 1: Build the whole app**

Run: `npm run build`
Expected: all routes compile; static pages prerendered; API routes listed as dynamic.

- [ ] **Step 2: Run dev server and visually verify** (or verify against the Vercel preview deploy after pushing). Using the local dev server:

```bash
npm run dev
```

Then via Playwright (or a browser), check each route renders:
- `/` — three Hero CTAs, EarlyAccess form, nav Log in, footer 2026 + links
- `/about`, `/faq`, `/privacy`, `/terms`, `/contact`
- Submit the waitlist form → success panel appears (confirm an email arrives at `WAITLIST_NOTIFY_EMAIL` if AWS env is configured locally).

- [ ] **Step 3: Final commit (if any QA fixes were needed)**

```bash
git add -A
git commit -m "fix(qa): post-implementation visual QA adjustments"
```

> If no fixes were needed, skip the commit. The feature branch is ready to push; Vercel will auto-deploy on merge to `main`. **Manual deploy step:** add `WAITLIST_FROM_EMAIL` and `WAITLIST_NOTIFY_EMAIL` to the Vercel project's environment variables before the production send will work.

---

## Notes for the implementer

- **DRY:** Both API routes share the same email regex + honeypot pattern; both forms share the same state machine and input styles. This duplication is intentional and small — do not over-abstract into a shared hook unless a third form appears (YAGNI).
- **Server/client boundary:** API routes and pages are server modules; `WaitlistForm`, `ContactForm`, `Nav` are `'use client'`. `PageShell` is a server component that imports the client `Nav` — that is fine (server can render client children).
- **Icons:** interactive client components import from `@phosphor-icons/react`; server components import from `@phosphor-icons/react/dist/ssr` (follow the existing split — see HowItWorks vs Hero).
- **No new test runner.** Verification is build + browser. Do not scaffold Jest/Vitest.
