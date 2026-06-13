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
