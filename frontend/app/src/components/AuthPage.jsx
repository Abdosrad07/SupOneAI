import { useState } from 'react'
import { haptic } from '../utils/haptics'
import { Svg, stroke, IcoUser, IcoMail, IcoLock, BrandLogo } from './uiPrimitives'

/**
 * AuthPage — écran de connexion / inscription.
 * Même design system que le reste de l'app (tokens CSS globaux).
 * Logique de validation et d'appel API inchangée (onLogin reçoit
 * { username, email?, password } + le mode 'login' | 'signup').
 */
export default function AuthPage({ mode, onSwitch, onLogin, submitting, serverError }) {
  const [identifier, setIdentifier] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPwd, setShowPwd] = useState(false)
  const [errors, setErrors] = useState({})

  const validate = () => {
    const e = {}
    if (mode === 'signup') {
      if (!username.trim()) e.username = "Le nom est requis"
      else if (username.trim().length < 3) e.username = "3 caractères minimum"
      if (email && !/^\S+@\S+\.\S+$/.test(email)) e.email = "Format invalide"
    } else if (!identifier.trim()) {
      e.identifier = "Entrez votre nom ou email"
    }
    if (!password) e.password = "Le mot de passe est requis"
    else if (password.length < 6) e.password = "6 caractères minimum"
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const handleSubmit = (ev) => {
    ev.preventDefault()
    if (submitting) return
    if (!validate()) return
    haptic('light')
    if (mode === 'signup') {
      onLogin({ username: username.trim(), email: email.trim(), password }, 'signup')
    } else {
      onLogin({ username: identifier.trim(), password }, 'login')
    }
  }

  const inputStyle = (hasErr) => ({
    width: '100%', minHeight: 46, padding: '10px 12px 10px 38px', borderRadius: 'var(--r-sm)',
    border: `1px solid ${hasErr ? 'var(--error)' : 'var(--border)'}`,
    background: 'var(--bg-input)', color: 'var(--text-primary)',
    /* ≥ 16 px : évite le zoom automatique iOS sur la saisie */
    fontSize: 16, outline: 'none', transition: 'border-color var(--t-fast)',
  })
  const errStyle = { color: 'var(--error)', fontSize: 'var(--fs-xs)', marginTop: 4, marginLeft: 2 }

  return (
    <div style={{
      flex: 1, display: 'flex', alignItems: 'flex-start', justifyContent: 'center',
      padding: 20, paddingTop: 'clamp(28px, 9vh, 88px)',
      animation: 'fadeIn .4s ease', overflowY: 'auto',
    }}>
      <form
        onSubmit={handleSubmit}
        style={{ width: '100%', maxWidth: 360, animation: 'slideUp .3s ease' }}
      >
        <div style={{ textAlign: 'center', marginBottom: 26 }}>
          <div style={{ width: 52, height: 52, margin: '0 auto 16px', overflow: 'hidden', borderRadius: '50%', boxShadow: 'var(--shadow-sm)' }}>
            <BrandLogo size={52} />
          </div>
          <h2 style={{ fontSize: 'var(--fs-xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {mode === 'login' ? 'Bienvenue' : 'Créer un compte'}
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--fs-sm)', marginTop: 6, lineHeight: 1.5 }}>
            {mode === 'login' ? 'Connectez-vous pour retrouver vos discussions' : "Rejoignez SUP'ONE AI"}
          </p>
        </div>

        {serverError && (
          <div role="alert" style={{
            marginBottom: 14, padding: '10px 12px', borderRadius: 'var(--r-sm)',
            background: 'var(--error-bg)', border: '1px solid var(--error-border)',
            fontSize: 'var(--fs-xs)', color: 'var(--error)', animation: 'slideDown .2s ease',
          }}>
            {serverError}
          </div>
        )}

        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {mode === 'signup' ? (
            <>
              <div>
                <div style={{ position: 'relative' }}>
                  <span style={{ position: 'absolute', left: 12, top: 13, color: 'var(--text-tertiary)' }}><IcoUser size={14}/></span>
                  <input placeholder="Nom d'utilisateur" aria-label="Nom d'utilisateur" value={username} autoComplete="username"
                    onChange={e => setUsername(e.target.value)} style={inputStyle(errors.username)} />
                </div>
                {errors.username && <p style={errStyle}>{errors.username}</p>}
              </div>
              <div>
                <div style={{ position: 'relative' }}>
                  <span style={{ position: 'absolute', left: 12, top: 13, color: 'var(--text-tertiary)' }}><IcoMail size={14}/></span>
                  <input placeholder="Email (optionnel)" aria-label="Email (optionnel)" type="email" value={email} autoComplete="email"
                    onChange={e => setEmail(e.target.value)} style={inputStyle(errors.email)} />
                </div>
                {errors.email && <p style={errStyle}>{errors.email}</p>}
              </div>
            </>
          ) : (
            <div>
              <div style={{ position: 'relative' }}>
                <span style={{ position: 'absolute', left: 12, top: 13, color: 'var(--text-tertiary)' }}><IcoUser size={14}/></span>
                <input placeholder="Nom d'utilisateur ou email" aria-label="Nom d'utilisateur ou email" value={identifier} autoComplete="username"
                  onChange={e => setIdentifier(e.target.value)} style={inputStyle(errors.identifier)} />
              </div>
              {errors.identifier && <p style={errStyle}>{errors.identifier}</p>}
            </div>
          )}
          <div>
            <div style={{ position: 'relative' }}>
              <span style={{ position: 'absolute', left: 12, top: 13, color: 'var(--text-tertiary)' }}><IcoLock size={14}/></span>
              <input type={showPwd ? 'text' : 'password'} placeholder="Mot de passe" aria-label="Mot de passe" value={password}
                autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
                onChange={e => setPassword(e.target.value)}
                style={{ ...inputStyle(errors.password), paddingRight: 40 }} />
              <button type="button" aria-label={showPwd ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                onClick={() => setShowPwd(s => !s)}
                style={{ position: 'absolute', right: 6, top: 7, padding: 6, color: 'var(--text-tertiary)' }}>
                <Svg size={16}>{showPwd
                  ? stroke('M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z', 1.5)
                  : <><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19M1 1l22 22" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" fill="none"/></>
                }</Svg>
              </button>
            </div>
            {errors.password && <p style={errStyle}>{errors.password}</p>}
          </div>
          <button type="submit" disabled={submitting} style={{
            marginTop: 6, minHeight: 46, borderRadius: 'var(--r-full)',
            background: submitting ? 'var(--bg-tertiary)' : 'var(--accent)',
            color: submitting ? 'var(--text-tertiary)' : 'var(--on-accent)',
            fontWeight: 600, fontSize: 'var(--fs-base)',
            transition: 'background var(--t-fast)', cursor: submitting ? 'wait' : 'pointer',
          }}
          onMouseEnter={e => { if (!submitting) e.currentTarget.style.background = 'var(--accent-hover)' }}
          onMouseLeave={e => { if (!submitting) e.currentTarget.style.background = 'var(--accent)' }}
          >
            {submitting ? 'Connexion…' : mode === 'login' ? 'Se connecter' : 'Créer un compte'}
          </button>
        </div>

        <p style={{ textAlign: 'center', marginTop: 20, fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)' }}>
          {mode === 'login' ? "Pas encore de compte ?" : "Déjà un compte ?"}
          <button type="button" onClick={() => { setErrors({}); onSwitch(); }} style={{ color: 'var(--accent)', fontWeight: 600, marginLeft: 4 }}>
            {mode === 'login' ? "S'inscrire" : 'Se connecter'}
          </button>
        </p>
      </form>
    </div>
  )
}
