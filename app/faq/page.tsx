import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'

export const metadata: Metadata = {
  title: 'FAQ — PitchScout AI',
  description: 'Common questions about PitchScout AI: supported footage, file sizes, turnaround, pricing, and player privacy.',
}

const faqs = [
  {
    q: 'What footage do I need?',
    a: "Any match footage from a phone, sideline camera, or tactical camera works. You can upload MP4, MOV, or AVI files up to 5 GB. Clearer, wider angles produce better tracking, but you don't need professional equipment.",
  },
  {
    q: 'Which player does it analyse?',
    a: 'You tell us. Enter the jersey number, position, and age group before uploading, and the AI tracks that player throughout the entire match.',
  },
  {
    q: 'How long does analysis take?',
    a: "You'll receive a detailed report once analysis is complete. Processing time depends on the length of the footage — you don't need to wait around; we'll notify you when it's ready.",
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
