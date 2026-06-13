'use client'
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { List, X } from '@phosphor-icons/react'
import { PitchScoutLockup } from './PitchScoutMark'

const links = [
  { href: '#how', label: 'How it works' },
]

export default function Nav() {
  const [open, setOpen] = useState(false)

  return (
    <>
      <nav className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-8 md:px-12 h-16 bg-[rgba(17,21,28,0.90)] backdrop-blur-xl border-b border-[rgba(54,209,125,0.1)]">
        <motion.a
          href="/"
          style={{ textDecoration: 'none', lineHeight: 1 }}
          initial={{ opacity: 0, x: -12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
        >
          <PitchScoutLockup wordmarkSize={22} dark animate={false} />
        </motion.a>

        <motion.ul
          className="hidden lg:flex items-center gap-8 list-none m-0 p-0"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          {links.map(l => (
            <li key={l.href}>
              <a
                href={l.href}
                className="text-sm font-medium tracking-wide transition-colors duration-200"
                style={{ color: 'rgba(246,244,239,0.45)', textDecoration: 'none' }}
                onMouseEnter={e => (e.currentTarget.style.color = '#3A9DF2')}
                onMouseLeave={e => (e.currentTarget.style.color = 'rgba(246,244,239,0.45)')}
              >
                {l.label}
              </a>
            </li>
          ))}
          <li>
            <a
              href="/lab"
              className="inline-flex items-center px-4 py-2 rounded-lg text-sm font-semibold border transition-all duration-200 text-[#F6F4EF] border-[rgba(255,255,255,0.16)] hover:border-[rgba(58,157,242,0.45)] hover:text-[#3A9DF2]"
              style={{ textDecoration: 'none' }}
            >
              Log in
            </a>
          </li>
        </motion.ul>

        <button
          className="lg:hidden p-1 bg-transparent border-none cursor-pointer"
          style={{ color: '#F6F4EF' }}
          onClick={() => setOpen(o => !o)}
          aria-label={open ? 'Close menu' : 'Open menu'}
        >
          <AnimatePresence mode="wait" initial={false}>
            <motion.span
              key={open ? 'close' : 'open'}
              initial={{ opacity: 0, rotate: -90, scale: 0.8 }}
              animate={{ opacity: 1, rotate: 0, scale: 1 }}
              exit={{ opacity: 0, rotate: 90, scale: 0.8 }}
              transition={{ duration: 0.18 }}
              style={{ display: 'block' }}
            >
              {open ? <X size={24} /> : <List size={24} />}
            </motion.span>
          </AnimatePresence>
        </button>
      </nav>

      <AnimatePresence>
        {open && (
          <motion.div
            className="lg:hidden fixed top-16 left-0 right-0 z-40 flex flex-col px-6 pb-8 pt-2 border-b border-[rgba(54,209,125,0.1)] bg-[rgba(17,21,28,0.97)] backdrop-blur-xl"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.22, ease: 'easeOut' }}
          >
            {links.map(l => (
              <a
                key={l.href}
                href={l.href}
                onClick={() => setOpen(false)}
                className="py-4 text-base border-b border-[rgba(54,209,125,0.07)] transition-colors duration-200"
                style={{ color: 'rgba(246,244,239,0.45)', textDecoration: 'none' }}
              >
                {l.label}
              </a>
            ))}
            <a
              href="/lab"
              onClick={() => setOpen(false)}
              className="py-4 text-base transition-colors duration-200"
              style={{ color: '#3A9DF2', textDecoration: 'none' }}
            >
              Log in
            </a>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  )
}
