import { suppticLogo } from './logos'

/* ── Icônes (trait fin, cohérent avec l'esprit institutionnel) ── */
export const Svg = ({ size = 20, children, ...rest }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden {...rest}>{children}</svg>
)
export const stroke = (d, w = 2) => <path d={d} stroke="currentColor" strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" />

export const IcoSend = () => <Svg size={18}>{stroke('M5 12h14M12 5l7 7-7 7')}</Svg>
export const IcoNewChat = () => <Svg size={18}>{stroke('M12 5v14M5 12h14')}</Svg>
export const IcoHistory = () => <Svg size={18}>{stroke('M12 8v4l3 3m6-3a9 9 0 1 1-9-9 8.959 8.959 0 0 1 4.5 1.2')}</Svg>
export const IcoUser = ({ size = 18 }) => <Svg size={size}><circle cx="12" cy="7" r="4" stroke="currentColor" strokeWidth="1.5"/>{stroke('M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2', 1.5)}</Svg>
export const IcoMail = ({ size = 18 }) => <Svg size={size}>{stroke('M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2zM22 6l-10 7L2 6', 1.5)}</Svg>
export const IcoLock = ({ size = 18 }) => <Svg size={size}><rect x="3" y="11" width="18" height="11" rx="2" stroke="currentColor" strokeWidth="1.5"/>{stroke('M7 11V7a5 5 0 0 1 10 0v4', 1.5)}</Svg>
export const IcoSun = () => <Svg size={18}><circle cx="12" cy="12" r="4" stroke="currentColor" strokeWidth="1.5"/>{stroke('M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41', 1.5)}</Svg>
export const IcoMoon = () => <Svg size={18}>{stroke('M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z', 1.5)}</Svg>
export const IcoCopy = () => <Svg size={14}><rect x="9" y="9" width="13" height="13" rx="2" stroke="currentColor" strokeWidth="1.5"/>{stroke('M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1', 1.5)}</Svg>
export const IcoCheck = () => <Svg size={14}>{stroke('M20 6L9 17l-5-5', 2)}</Svg>
export const IcoThumbUp = () => <Svg size={14}>{stroke('M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3', 1.5)}</Svg>
export const IcoThumbDown = () => <Svg size={14}>{stroke('M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3H10zM17 2h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3', 1.5)}</Svg>
export const IcoRefresh = () => <Svg size={16}>{stroke('M21 12a9 9 0 1 1-2.64-6.36M21 3v6h-6', 1.5)}</Svg>
export const IcoWifiOff = () => <Svg size={16}>{stroke('M1 1l22 22M16.72 11.06A10.94 10.94 0 0 1 19 12.55M5 12.55a10.94 10.94 0 0 1 5.17-2.39M8.53 16.11a6 6 0 0 1 6.95 0M12 20h.01', 1.5)}</Svg>
export const IcoDownload = () => <Svg size={16}>{stroke('M12 3v12m0 0l4-4m-4 4l-4-4M4 21h16', 1.5)}</Svg>
export const IcoChevDown = () => <Svg size={16}>{stroke('M6 9l6 6 6-6', 1.5)}</Svg>
export const IcoChevRight = () => <Svg size={16}>{stroke('M9 6l6 6-6 6', 1.5)}</Svg>
export const IcoPlus = () => <Svg size={16}>{stroke('M12 5v14M5 12h14', 1.5)}</Svg>
export const IcoMenu = () => <Svg size={20}>{stroke('M4 6h16M4 12h16M4 18h16', 1.5)}</Svg>

/** Logo institutionnel SUP'PTIC (rond, assorti au launcher Android) */
export function BrandLogo({ size = 28, radius = '50%' }) {
  return (
    <img
      src={suppticLogo}
      alt=""
      width={size}
      height={size}
      style={{
        width: size, height: size, borderRadius: radius,
        objectFit: 'cover', display: 'block', flexShrink: 0,
        boxShadow: '0 1px 3px rgba(0,0,0,.2)',
      }}
    />
  )
}

/** Point d'état coloré (santé du service). */
export function StatusDot({ status }) {
  const c = { online: 'var(--success)', degraded: 'var(--warning)', offline: 'var(--error)', checking: 'var(--text-tertiary)' }
  return <span aria-hidden style={{ width: 7, height: 7, borderRadius: '50%', background: c[status] || 'var(--text-tertiary)', flexShrink: 0, animation: status === 'checking' ? 'pulse 1.5s ease infinite' : 'none' }} />
}

/** Pilule d'information discrète (pipeline IA) — masquée sur très petits écrans. */
export function SubtlePill({ text, tone = 'neutral' }) {
  const tones = {
    accent: { color: 'var(--accent)', background: 'var(--accent-bg)' },
    neutral: { color: 'var(--text-tertiary)', background: 'transparent', border: '1px solid var(--border-light)' },
    warning: { color: 'var(--warning)', background: 'var(--warning-bg)' },
  }
  return (
    <span className="header-subtle" style={{
      alignItems: 'center', padding: '3px 9px', borderRadius: 'var(--r-full)',
      fontSize: 11, fontWeight: 600, whiteSpace: 'nowrap', ...tones[tone],
    }}>
      {text}
    </span>
  )
}
