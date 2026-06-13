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
