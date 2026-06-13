import { Warning } from '@phosphor-icons/react/dist/ssr'

export default function DraftBanner() {
  return (
    <div
      className="flex items-start gap-3 p-4 rounded-xl border mb-2"
      style={{ background: 'rgba(245,158,11,0.06)', borderColor: 'rgba(245,158,11,0.25)' }}
    >
      <Warning size={18} weight="fill" style={{ color: '#f59e0b', flexShrink: 0, marginTop: 1 }} />
      <span className="text-xs leading-relaxed" style={{ color: 'rgba(246,244,239,0.7)' }}>
        <strong style={{ color: '#f59e0b' }}>DRAFT — pending legal review.</strong> This document is placeholder copy and is not yet a binding legal agreement. It will be replaced before public launch.
      </span>
    </div>
  )
}
