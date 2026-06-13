import type { Metadata } from 'next'
import PageShell from '@/app/components/PageShell'
import ContactForm from '@/app/components/ContactForm'

export const metadata: Metadata = {
  title: 'Contact — PitchScout AI',
  description: 'Get in touch with the PitchScout AI team.',
}

export default function ContactPage() {
  return (
    <PageShell eyebrow="Contact" title="Get in touch." intro="Questions about early access, footage, or anything else? Send us a note and we'll get back to you.">
      <div className="max-w-[480px] w-full">
        <ContactForm />
        <div className="text-xs mt-6" style={{ color: 'rgba(246,244,239,0.4)' }}>
          Prefer email? Reach us directly at{' '}
          <a href="mailto:support@pitchscout.ai" className="underline hover:text-[#3A9DF2] transition-colors">support@pitchscout.ai</a>.
        </div>
      </div>
    </PageShell>
  )
}
