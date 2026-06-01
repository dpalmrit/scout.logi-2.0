type Props = {
  size?: number
  dark?: boolean
  mono?: boolean
  animate?: boolean
  className?: string
}

const C1: [number, number, number] = [54, 209, 125]  // Signal green
const C2: [number, number, number] = [58, 157, 242]  // Electric blue
const H: [number, number] = [120, 76]
const COLS = 16, ROWS = 10
const X0 = 22, X1 = 218, Y0 = 24, Y1 = 128

function lerp(a: number, b: number, t: number) { return a + (b - a) * t }
function mix(t: number) {
  return `rgb(${C1.map((v, i) => Math.round(lerp(v, C2[i], t))).join(',')})`
}

type Dot = { x: number; y: number; r: number; t: number }

function buildDots(): Dot[] {
  const xs = (X1 - X0) / (COLS - 1)
  const ys = (Y1 - Y0) / (ROWS - 1)
  const dots: Dot[] = []
  for (let ri = 0; ri < ROWS; ri++) {
    const y = Y0 + ri * ys
    for (let ci = 0; ci < COLS; ci++) {
      const x = X0 + ci * xs
      const dh = Math.hypot(x - H[0], y - H[1])
      const t = Math.min(1, dh / 130)
      const r = Math.max(1.5, 6.2 * (1 - dh / 160))
      dots.push({ x: +x.toFixed(1), y: +y.toFixed(1), r: +r.toFixed(2), t: +t.toFixed(3) })
    }
  }
  return dots
}

const DOTS = buildDots()

export default function PitchScoutMark({ size = 240, dark = true, mono = false, animate = false, className }: Props) {
  const height = Math.round(size * 150 / 240)
  const stroke = mono ? (dark ? '#F6F4EF' : '#11151C') : (dark ? '#FFFFFF' : '#3D4856')
  const sOp = mono ? 0.9 : (dark ? 1 : 0.82)
  const L = { fill: 'none' as const, stroke, strokeWidth: 1.8, opacity: sOp }

  return (
    <svg
      width={size}
      height={height}
      viewBox="0 0 240 150"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      {DOTS.map((d, i) => {
        const delay = animate ? `${-(2.8 - Math.min(d.t, 1) * 2.8).toFixed(3)}s` : undefined
        return (
          <circle
            key={i}
            cx={d.x}
            cy={d.y}
            r={d.r}
            fill={mono ? (dark ? '#F6F4EF' : '#11151C') : mix(d.t)}
            opacity={mono ? +(1 - d.t * 0.7).toFixed(2) : 0.95}
            className={animate ? 'bloom-dot' : undefined}
            style={animate ? {
              transformBox: 'fill-box',
              transformOrigin: 'center',
              animationDelay: delay,
            } : undefined}
          />
        )
      })}
      <rect x="12" y="14" width="216" height="124" {...L} />
      <line x1="120" y1="14" x2="120" y2="138" {...L} />
      <circle cx="120" cy="76" r="18" {...L} />
      <circle cx="120" cy="76" r="1.8" fill={stroke} opacity={sOp} />
      <rect x="12" y="48" width="30" height="56" {...L} />
      <rect x="198" y="48" width="30" height="56" {...L} />
      <rect x="12" y="62" width="12" height="28" {...L} />
      <rect x="216" y="62" width="12" height="28" {...L} />
    </svg>
  )
}

export function PitchScoutWordmark({ size = 48, dark = true }: { size?: number; dark?: boolean }) {
  const scoutColor = dark ? '#F6F4EF' : '#11151C'
  return (
    <span
      style={{
        fontFamily: '"Space Grotesk", sans-serif',
        fontSize: size,
        letterSpacing: '-0.03em',
        lineHeight: 1,
        whiteSpace: 'nowrap',
        display: 'inline-flex',
        alignItems: 'flex-start',
      }}
    >
      <span style={{ fontWeight: 400, color: '#36D17D' }}>pitch</span>
      <span style={{ fontWeight: 700, color: scoutColor }}>SCOUT</span>
      <sup
        style={{
          fontSize: '0.4em',
          fontWeight: 700,
          letterSpacing: '0.12em',
          marginLeft: '0.4em',
          transform: 'translateY(0.12em)',
          color: '#3A9DF2',
        }}
      >
        AI
      </sup>
    </span>
  )
}

export function PitchScoutLockup({ wordmarkSize = 24, dark = true, animate = false }: {
  wordmarkSize?: number
  dark?: boolean
  animate?: boolean
}) {
  const markSize = Math.round(wordmarkSize * 1.85)
  const gap = Math.round(wordmarkSize * 0.3)
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap }}>
      <PitchScoutMark size={markSize} dark={dark} animate={animate} />
      <PitchScoutWordmark size={wordmarkSize} dark={dark} />
    </span>
  )
}
