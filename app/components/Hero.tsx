'use client'
import { motion } from 'framer-motion'
import { CheckCircle } from '@phosphor-icons/react'
import PitchScoutMark, { PitchScoutWordmark } from './PitchScoutMark'
import AnimatedShaderBackground from '@/components/ui/animated-shader-background'

const metrics = [
  { name: 'Scanning Rate', score: 87, display: '87', blue: false },
  { name: 'Positioning IQ', score: 79, display: '79', blue: false },
  { name: 'First Touch', score: 91, display: '91', blue: false },
  { name: 'Decision Speed', score: 82, display: '1.4s', blue: true },
]

const trust = [
  'No subscription fees during early access',
  'Works with any camera or phone footage',
  'Player privacy protected — no names stored',
]

const EASE = [0.16, 1, 0.3, 1] as [number, number, number, number]

const fadeUp = (delay: number) => ({
  initial: { opacity: 0, y: 28 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.72, ease: EASE, delay },
})

export default function Hero() {
  return (
    <section className="relative z-10 grid grid-cols-1 lg:grid-cols-[55%_45%] min-h-[100dvh] overflow-hidden">
      {/* Aurora shader background */}
      <div className="absolute inset-0 opacity-[0.32] pointer-events-none" style={{ zIndex: 0 }}>
        <AnimatedShaderBackground />
      </div>

      {/* Left: content */}
      <div className="relative flex flex-col justify-center px-8 md:px-16 lg:px-[80px] pt-28 pb-16 lg:py-0" style={{ zIndex: 1 }}>

        {/* Feature mark */}
        <motion.div
          initial={{ opacity: 0, scale: 0.88 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 1, ease: EASE, delay: 0.05 }}
          className="mb-8 flex items-center gap-5"
        >
          <PitchScoutMark size={120} dark animate className="shrink-0" />
          <PitchScoutWordmark size={32} dark />
        </motion.div>

        {/* Eyebrow */}
        <motion.div {...fadeUp(0.18)} className="inline-flex items-center gap-2.5 w-fit mb-8 rounded-full px-4 py-2 border"
          style={{ background: 'rgba(58,157,242,0.07)', borderColor: 'rgba(58,157,242,0.25)' }}
        >
          <span className="w-2 h-2 rounded-full animate-pulse" style={{ background: '#3A9DF2' }} />
          <span className="text-[11px] font-bold tracking-[0.18em] uppercase"
            style={{ color: '#3A9DF2', fontFamily: 'var(--font-space-mono)' }}
          >
            AI-Powered Soccer Analysis
          </span>
        </motion.div>

        {/* Headline */}
        <motion.h1 {...fadeUp(0.3)} className="text-5xl md:text-6xl lg:text-[64px] font-bold tracking-tight leading-none mb-6">
          Turn match footage into
          <span className="block mt-1" style={{ color: '#36D17D' }}>actionable player insights.</span>
        </motion.h1>

        {/* Sub */}
        <motion.p {...fadeUp(0.34)} className="text-base leading-relaxed mb-8 max-w-[440px]"
          style={{ color: 'rgba(246,244,239,0.5)' }}
        >
          Upload a clip. Our AI scouts every touch, run, and decision — and delivers a detailed performance report once analysis is complete. No subscriptions. No setup. Just results.
        </motion.p>

        {/* CTA */}
        <motion.div {...fadeUp(0.44)} className="flex gap-4 flex-wrap mb-10">
          <a
            href="#how"
            className="inline-flex items-center gap-2 px-6 py-3 rounded font-semibold text-sm tracking-wide uppercase border transition-all duration-300 text-[#F6F4EF] border-[rgba(255,255,255,0.14)] hover:text-[#3A9DF2] hover:border-[rgba(58,157,242,0.4)]"
            style={{ textDecoration: 'none' }}
          >
            How it works
          </a>
        </motion.div>

        {/* Trust */}
        <motion.div
          initial="hidden"
          animate="visible"
          variants={{ visible: { transition: { staggerChildren: 0.1, delayChildren: 0.55 } } }}
          className="flex flex-col gap-2.5"
        >
          {trust.map((item, i) => (
            <motion.div
              key={item}
              variants={{ hidden: { opacity: 0, x: -12 }, visible: { opacity: 1, x: 0, transition: { duration: 0.5, ease: 'easeOut' } } }}
              className="flex items-center gap-2"
            >
              <CheckCircle size={14} weight="fill" style={{ color: i === 1 ? '#3A9DF2' : '#36D17D', flexShrink: 0 }} />
              <span className="text-xs" style={{ color: 'rgba(246,244,239,0.45)' }}>{item}</span>
            </motion.div>
          ))}
        </motion.div>
      </div>

      {/* Right: floating analysis card */}
      <div
        className="hidden lg:flex items-center justify-center px-8 xl:px-14 py-24 border-l relative overflow-hidden"
        style={{ zIndex: 1, borderColor: 'rgba(58,157,242,0.1)', background: 'linear-gradient(160deg, rgba(54,209,125,0.03) 0%, transparent 40%, rgba(58,157,242,0.04) 100%)' }}
      >
        {/* Decorative mark behind card */}
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none" aria-hidden="true">
          <PitchScoutMark size={340} dark animate className="opacity-[0.07]" />
        </div>

        <motion.div
          initial={{ opacity: 0, x: 40, y: 10 }}
          animate={{ opacity: 1, x: 0, y: 0 }}
          transition={{ duration: 0.9, ease: EASE, delay: 0.4 }}
          className="float-card relative w-full max-w-[380px] rounded-2xl overflow-hidden"
          style={{
            background: '#161c28',
            border: '1px solid rgba(54,209,125,0.18)',
            boxShadow: '0 24px 60px rgba(0,0,0,0.6), 0 0 50px rgba(58,157,242,0.07), 0 0 20px rgba(54,209,125,0.05)',
          }}
        >
          {/* Card top bar */}
          <div className="flex items-start justify-between px-5 py-4 border-b" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
            <div>
              <div className="text-[10px] font-bold tracking-[0.18em] uppercase mb-1"
                style={{ color: 'rgba(246,244,239,0.45)', fontFamily: 'var(--font-space-mono)' }}
              >
                Analysis Preview
              </div>
              <div className="font-bold text-sm" style={{ color: '#F6F4EF' }}>Jersey #7 — Midfielder</div>
              <div className="text-xs mt-0.5" style={{ color: 'rgba(246,244,239,0.45)' }}>Under 16 &middot; League Match</div>
            </div>
            <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-full" style={{ background: 'rgba(54,209,125,0.1)' }}>
              <span className="w-1.5 h-1.5 rounded-full animate-pulse" style={{ background: '#36D17D' }} />
              <span className="text-[10px] font-bold tracking-wide" style={{ color: '#36D17D' }}>LIVE</span>
            </div>
          </div>

          {/* Grade */}
          <div className="flex items-center justify-between px-5 py-4 border-b" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
            <div>
              <div className="text-[10px] font-bold tracking-[0.18em] uppercase mb-0.5"
                style={{ color: 'rgba(246,244,239,0.45)', fontFamily: 'var(--font-space-mono)' }}
              >
                Overall Grade
              </div>
              <div className="text-xs" style={{ color: '#F6F4EF' }}>Above avg for age group</div>
              <div className="text-[10px] mt-0.5" style={{ color: 'rgba(246,244,239,0.45)' }}>Potential flagged for review</div>
            </div>
            <div className="text-6xl font-bold tracking-tighter leading-none" style={{ color: '#36D17D' }}>B+</div>
          </div>

          {/* Metric bars */}
          <motion.div
            className="px-5 py-5 space-y-3.5"
            initial="hidden"
            animate="visible"
            variants={{ visible: { transition: { staggerChildren: 0.09, delayChildren: 0.75 } } }}
          >
            {metrics.map(m => (
              <motion.div
                key={m.name}
                variants={{ hidden: { opacity: 0 }, visible: { opacity: 1, transition: { duration: 0.4 } } }}
                className="flex items-center gap-3"
              >
                <div className="text-[11px] w-[108px] shrink-0"
                  style={{ color: 'rgba(246,244,239,0.45)', fontFamily: 'var(--font-space-mono)' }}
                >
                  {m.name}
                </div>
                <div className="flex-1 h-[3px] rounded-full overflow-hidden" style={{ background: 'rgba(255,255,255,0.06)' }}>
                  <motion.div
                    className="h-full rounded-full"
                    style={{ background: m.blue ? '#3A9DF2' : '#36D17D' }}
                    initial={{ width: 0 }}
                    animate={{ width: `${m.score}%` }}
                    transition={{ duration: 0.9, ease: EASE, delay: 0.9 + metrics.indexOf(m) * 0.08 }}
                  />
                </div>
                <div className="text-xs font-bold w-8 text-right" style={{ color: m.blue ? '#3A9DF2' : '#36D17D' }}>
                  {m.display}
                </div>
              </motion.div>
            ))}
          </motion.div>

          {/* Card footer */}
          <div className="px-5 py-3 border-t"
            style={{ background: 'rgba(58,157,242,0.03)', borderColor: 'rgba(255,255,255,0.06)' }}
          >
            <div className="text-[10px] text-center"
              style={{ color: 'rgba(246,244,239,0.35)', fontFamily: 'var(--font-space-mono)' }}
            >
              Sample analysis &middot; Real AI output
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
