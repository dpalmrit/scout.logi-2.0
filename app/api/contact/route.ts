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
