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
