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
