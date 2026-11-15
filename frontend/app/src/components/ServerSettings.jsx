/**
 * ServerSettings — permet de connecter l'APK au backend sans reconstruire
 * l'application : l'URL saisie est enregistrée dans le localStorage et
 * prioritaire sur l'URL compilée au build (`VITE_API_URL`).
 */
import { useState } from 'react'
import { DEFAULT_API_URL, getApiBase, probeApi, setStoredApiUrl } from '../api/client'
import { Svg, stroke } from './uiPrimitives'

const MODAL_STYLE = {
  position: 'fixed', inset: 0, zIndex: 200,
  display: 'flex', alignItems: 'center', justifyContent: 'center',
  background: 'var(--overlay)', animation: 'fadeIn .2s ease', padding: 16,
}

const CARD_STYLE = {
  width: '100%', maxWidth: 440, padding: 24, borderRadius: 'var(--r-lg)',
  background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
  boxShadow: 'var(--shadow-md)', position: 'relative',
  animation: 'slideUp .25s cubic-bezier(0.16, 1, 0.3, 1)',
}

const FIELD_STYLE = {
  width: '100%', padding: '10px 12px', borderRadius: 'var(--r-sm)',
  border: '1px solid var(--border)', background: 'var(--bg-primary)',
  color: 'var(--text-primary)', fontSize: 'var(--fs-sm)', outline: 'none',
}

const BUTTON_STYLE = {
  minHeight: 40, padding: '0 14px', borderRadius: 'var(--r-sm)',
  border: '1px solid var(--border)', background: 'transparent',
  color: 'var(--text-primary)', fontSize: 'var(--fs-sm)', fontWeight: 600,
}

function isHttpUrl(value) {
  try {
    const { protocol } = new URL(value)
    return protocol === 'http:' || protocol === 'https:'
  } catch {
    return false
  }
}

function reload() {
  window.location.reload()
}

export function ServerSettings({ open, onClose }) {
  const [value, setValue]     = useState('')
  const [status, setStatus]   = useState(null) // {tone, text}
  const [busy, setBusy]       = useState(false)

  if (!open) return null

  const active = getApiBase()
  const draft  = value || active || DEFAULT_API_URL

  const test = async () => {
    if (!isHttpUrl(draft)) {
      setStatus({ tone: 'error', text: 'URL invalide : elle doit commencer par http:// ou https://' })
      return
    }
    setBusy(true)
    setStatus({ tone: 'muted', text: 'Test en cours…' })
    const result = await probeApi(draft)
    setBusy(false)
    setStatus(
      result.ok
        ? { tone: 'ok', text: `Backend joignable — ${result.data?.faq_count ?? 0} FAQ indexées` }
        : { tone: 'error', text: `Échec : ${result.error}` }
    )
  }

  const save = () => {
    if (!isHttpUrl(draft)) {
      setStatus({ tone: 'error', text: 'URL invalide : elle doit commencer par http:// ou https://' })
      return
    }
    setStoredApiUrl(draft)
    reload()
  }

  const reset = () => {
    setStoredApiUrl('')
    reload()
  }

  const toneColor = {
    ok: 'var(--success)',
    error: 'var(--error)',
    muted: 'var(--text-tertiary)',
  }[status?.tone] || 'var(--text-tertiary)'

  return (
    <div style={MODAL_STYLE} role="dialog" aria-modal="true" aria-label="Serveur">
      <div style={CARD_STYLE}>
        <button onClick={onClose} aria-label="Fermer" style={{
          position: 'absolute', top: 12, right: 12,
          width: 28, height: 28, borderRadius: 6,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--text-tertiary)', background: 'transparent',
        }}>
          <Svg size={14}>{stroke('M18 6L6 18M6 6l12 12', 1.5)}</Svg>
        </button>

        <h2 style={{ fontSize: 'var(--fs-lg)', fontWeight: 700, marginBottom: 6 }}>Serveur</h2>
        <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: 16 }}>
          Adresse du backend utilisé par l'application. À modifier si l'APK affiche
          « Serveur inaccessible ».
        </p>

        <label htmlFor="server-url" style={{ display: 'block', fontSize: 'var(--fs-xs)', color: 'var(--text-tertiary)', marginBottom: 6 }}>
          URL du backend
        </label>
        <input
          id="server-url"
          type="url"
          inputMode="url"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck="false"
          value={value}
          placeholder={active || 'https://mon-backend.exemple.com'}
          onChange={(e) => { setValue(e.target.value); setStatus(null) }}
          style={FIELD_STYLE}
        />
        <p style={{ fontSize: 11.5, color: 'var(--text-tertiary)', marginTop: 6 }}>
          Active : {active || 'aucune URL configurée'}
        </p>

        {status && (
          <p role="status" style={{ fontSize: 'var(--fs-xs)', color: toneColor, marginTop: 10 }}>
            {status.text}
          </p>
        )}

        <div style={{ display: 'flex', gap: 8, marginTop: 18, flexWrap: 'wrap' }}>
          <button type="button" onClick={test} disabled={busy} style={BUTTON_STYLE}>
            {busy ? 'Test…' : 'Tester'}
          </button>
          <button type="button" onClick={save} style={{
            ...BUTTON_STYLE,
            background: 'var(--accent-strong)',
            borderColor: 'transparent',
            color: '#fff',
          }}>
            Enregistrer
          </button>
          <button type="button" onClick={reset} style={{ ...BUTTON_STYLE, color: 'var(--text-secondary)' }}>
            Réinitialiser
          </button>
        </div>

        <p style={{ fontSize: 11.5, color: 'var(--text-tertiary)', marginTop: 14, lineHeight: 1.55 }}>
          Le backend doit exposer <code>/api/health/</code> et autoriser l'origine de
          l'application (CORS). Enregistrer recharge l'application.
        </p>
      </div>
    </div>
  )
}

export default ServerSettings
