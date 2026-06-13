import Nav from './Nav'
import Footer from './Footer'

export default function PageShell({
  eyebrow,
  title,
  intro,
  children,
}: {
  eyebrow: string
  title: string
  intro?: string
  children: React.ReactNode
}) {
  return (
    <>
      <Nav />
      <main className="relative z-10 min-h-[100dvh]">
        <div className="max-w-[760px] mx-auto px-8 md:px-12 pt-32 pb-24">
          <div
            className="text-[11px] font-bold tracking-[0.22em] uppercase mb-3"
            style={{ color: '#36D17D', fontFamily: 'var(--font-space-mono)' }}
          >
            {eyebrow}
          </div>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-none mb-5">{title}</h1>
          {intro && (
            <p className="text-base leading-relaxed mb-12 max-w-[600px]" style={{ color: 'rgba(246,244,239,0.62)' }}>
              {intro}
            </p>
          )}
          <div className="flex flex-col gap-8">{children}</div>
        </div>
      </main>
      <Footer />
    </>
  )
}
