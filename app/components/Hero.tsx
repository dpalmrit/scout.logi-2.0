'use client'
import { motion } from 'framer-motion'
import { CheckCircle } from '@phosphor-icons/react'
import AnimatedShaderBackground from '@/components/ui/animated-shader-background'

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
    <section className="relative z-10 min-h-[100dvh] flex flex-col overflow-hidden">
      {/* Aurora shader background */}
      <div className="absolute inset-0 opacity-[0.32] pointer-events-none" style={{ zIndex: 0 }}>
        <AnimatedShaderBackground />
      </div>

      {/* Content */}
      <div className="relative flex flex-col justify-center flex-1 px-8 md:px-16 lg:px-[80px] pt-28 pb-16 lg:py-32 max-w-4xl" style={{ zIndex: 1 }}>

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
        <motion.p {...fadeUp(0.34)} className="text-base leading-relaxed mb-8 max-w-[560px]"
          style={{ color: 'rgba(246,244,239,0.62)' }}
        >
          Upload a clip. Our AI scouts every touch, run, and decision — and delivers a detailed performance report once analysis is complete. No subscriptions. No setup. Just results.
        </motion.p>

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
              <span className="text-xs" style={{ color: 'rgba(246,244,239,0.62)' }}>{item}</span>
            </motion.div>
          ))}
        </motion.div>
      </div>

    </section>
  )
}
