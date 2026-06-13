import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'

export const metadata: Metadata = {
  title: 'About — PitchScout AI',
  description: 'PitchScout AI turns match footage into actionable player insights using computer vision built for youth football.',
}

const paras = [
  'PitchScout AI was built on a simple idea: every player deserves the kind of performance analysis that, until now, only elite academies could afford.',
  'Professional clubs spend fortunes on analysts who break down footage frame by frame. We use computer vision to do the same work automatically — tracking every touch, run, and decision a player makes across a full match — and deliver it as a clear, coach-ready report.',
  "No specialist hardware. No manual tagging. Upload footage from any camera or phone, tell us which player to follow, and let the AI handle the rest. The result is an objective, repeatable read on a player’s technical scores, positioning patterns, and areas to develop.",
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
