import { CheckCircle } from '@phosphor-icons/react/dist/ssr'
import ScrollReveal from './ScrollReveal'

const trustItems = [
  { text: 'No subscription fees during early access', blue: false },
  { text: 'Works with footage from any camera or phone', blue: true },
  { text: 'Player privacy fully protected — no names stored', blue: false },
  { text: 'Designed for youth academies, clubs, and independent scouts', blue: true },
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
          {/* Left */}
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
              <p className="leading-relaxed mb-8 max-w-[420px]" style={{ color: 'rgba(246,244,239,0.5)' }}>
                PitchScout AI is launching ahead of the fall season. Join the list and we'll reach out with priority access — free to try, no commitment required.
              </p>
            </div>
          </ScrollReveal>

          {/* Right: trust items */}
          <ScrollReveal delay={150}>
            <div className="flex flex-col gap-3 lg:pt-14">
              {trustItems.map(({ text, blue }) => (
                <div
                  key={text}
                  className={`flex items-start gap-4 p-4 rounded-xl border transition-colors duration-200 ${
                    blue
                      ? 'border-[rgba(58,157,242,0.1)] hover:border-[rgba(58,157,242,0.28)]'
                      : 'border-[rgba(54,209,125,0.08)] hover:border-[rgba(54,209,125,0.22)]'
                  }`}
                  style={{ background: blue ? 'rgba(58,157,242,0.03)' : 'rgba(54,209,125,0.02)' }}
                >
                  <CheckCircle size={20} weight="fill" style={{ color: blue ? '#3A9DF2' : '#36D17D', flexShrink: 0, marginTop: 1 }} />
                  <span className="text-sm leading-relaxed" style={{ color: '#F6F4EF' }}>{text}</span>
                </div>
              ))}
            </div>
          </ScrollReveal>
        </div>
      </div>
    </section>
  )
}
