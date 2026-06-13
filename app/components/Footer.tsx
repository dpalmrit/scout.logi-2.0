import { PitchScoutWordmark } from './PitchScoutMark'

const pageLinks = [
  { href: '/about', label: 'About' },
  { href: '/faq', label: 'FAQ' },
  { href: '/contact', label: 'Contact' },
  { href: '/privacy', label: 'Privacy' },
  { href: '/terms', label: 'Terms' },
]

export default function Footer() {
  return (
    <footer className="relative z-10 border-t" style={{ borderColor: 'rgba(54,209,125,0.07)' }}>
      <div className="max-w-[1100px] mx-auto px-8 md:px-12 py-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-5">
        <a href="/" style={{ textDecoration: 'none', lineHeight: 1 }}>
          <PitchScoutWordmark size={18} dark />
        </a>
        <ul className="flex gap-6 list-none m-0 p-0 flex-wrap">
          {pageLinks.map(l => (
            <li key={l.href}>
              <a
                href={l.href}
                className="text-xs transition-colors duration-200 text-[rgba(246,244,239,0.5)] hover:text-[#F6F4EF]"
                style={{ textDecoration: 'none' }}
              >
                {l.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="text-xs" style={{ color: 'rgba(246,244,239,0.3)', fontFamily: 'var(--font-space-mono)' }}>
          &copy; 2026 PitchScout AI. All rights reserved.
        </div>
      </div>
    </footer>
  )
}
