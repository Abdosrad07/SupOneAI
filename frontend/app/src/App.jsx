import { Capacitor } from '@capacitor/core'
import { useCallback, useEffect, useRef, useState } from 'react'
import { version as APP_VERSION } from '../package.json'
import { useChat, chatActionsRef } from './hooks/useChat'
import { useTheme } from './hooks/useTheme'
import { usePwaInstall } from './hooks/usePwaInstall'
import { useNativeKeyboard } from './hooks/useNativeKeyboard'
import { apiLogin, apiRegister, apiLogout, apiUpdateProfile, validateStoredAuth, getApiBase } from './api/client'
import { haptic } from './utils/haptics'
import { GLOBAL_STYLE, KEYFRAMES } from './components/designTokens'
import { INTERFACE_STYLE } from './components/interfaceStyles'
import AuthPage from './components/AuthPage'
import ServerSettings from './components/ServerSettings'
import { BrandLogo, StatusDot, IcoChevDown, IcoChevRight, IcoRefresh, IcoWifiOff } from './components/uiPrimitives'

const isNative = Capacitor.isNativePlatform()

const ASSISTANT_NAME = "SUP'ONE"
const SCHOOL_NAME = "SUP'PTIC"

/* ============================================================================
   Icônes — trait fin, tailles adaptées à l'interface.
   ========================================================================== */
function Icon({ name, size = 20 }) {
  let content

  switch (name) {
    case 'menu':
      content = <path d="M4 6h16M4 12h16M4 18h16" />
      break
    case 'school':
      content = <><path d="M3 21h18" /><path d="M5 21V10l7-5 7 5v11" /><path d="M9 21v-6h6v6M8 10h.01M12 10h.01M16 10h.01" /></>
      break
    case 'chat':
      content = <><path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l-2 2V11.5A8.5 8.5 0 0 1 10.5 3h2A8.5 8.5 0 0 1 21 11.5Z" /><path d="M8 11h.01M12 11h.01M16 11h.01" /></>
      break
    case 'user':
      content = <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>
      break
    case 'history':
      content = <><path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><path d="M3 3v5h5M12 7v5l3 2" /></>
      break
    case 'plus':
      content = <path d="M12 5v14M5 12h14" />
      break
    case 'copy':
      content = <><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" /></>
      break
    case 'thumbUp':
      content = <><path d="M7 10v11H3V10Z" /><path d="M7 19h9a2 2 0 0 0 2-1.6l1-7A2 2 0 0 0 17 8h-5l1-4a2 2 0 0 0-3.6-1.6L7 10" /></>
      break
    case 'thumbDown':
      content = <><path d="M7 14V3H3v11Z" /><path d="M7 5h9a2 2 0 0 1 2 1.6l1 7A2 2 0 0 1 17 16h-5l1 4a2 2 0 0 1-3.6 1.6L7 14" /></>
      break
    case 'sun':
      content = <><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>
      break
    case 'moon':
      content = <path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8Z" />
      break
    case 'logout':
      content = <><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="m16 17 5-5-5-5M21 12H9" /></>
      break
    case 'login':
      content = <><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" /><path d="m10 17 5-5-5-5M15 12H3" /></>
      break
    case 'close':
      content = <path d="m6 6 12 12M18 6 6 18" />
      break
    case 'send':
      content = <><path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" /></>
      break
    case 'shield':
      content = <><path d="M12 3 4 6v6c0 5 3 8 8 10 5-2 8-5 8-10V6Z" /><path d="m9 12 2 2 4-4" /></>
      break
    case 'bell':
      content = <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>
      break
    case 'check':
      content = <path d="m5 12 4 4L19 6" />
      break
    case 'code':
      content = <><path d="m8 8-4 4 4 4M16 8l4 4-4 4" /></>
      break
    default:
      content = null
  }

  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {content}
    </svg>
  )
}

/* ============================================================================
   Utilitaires
   ========================================================================== */
function renderMd(text) {
  if (!text) return null
  return text.split('\n').map((line, i) => {
    const parts = line.split(/\*\*(.*?)\*\*/g)
    const nodes = parts.map((p, j) => (j % 2 === 1 ? <strong key={j} style={{ fontWeight: 600 }}>{p}</strong> : p))
    return <p key={i} style={{ margin: i > 0 ? '4px 0 0' : 0, lineHeight: 1.65 }}>{nodes}</p>
  })
}

function initials(name) {
  const clean = String(name || '').trim()
  if (!clean) return '?'
  const words = clean.split(/\s+/).filter(Boolean)
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase()
  return (words[0][0] + words[1][0]).toUpperCase()
}

function formatHistoryTime(createdAt) {
  if (!createdAt) return ''
  const date = new Date(createdAt)
  if (Number.isNaN(date.getTime())) return ''
  const now = new Date()
  const sameDay = date.toDateString() === now.toDateString()
  return sameDay
    ? new Intl.DateTimeFormat('fr-FR', { hour: '2-digit', minute: '2-digit' }).format(date)
    : new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: '2-digit' }).format(date)
}

/* ============================================================================
   Avatar
   ========================================================================== */
function Avatar({ label, small = false, logo = false }) {
  if (logo) {
    return (
      <span className={small ? 'avatar avatar-small avatar-logo' : 'avatar avatar-logo'}>
        <BrandLogo size={small ? 31 : 56} />
      </span>
    )
  }
  return <span className={small ? 'avatar avatar-small' : 'avatar'}>{label}</span>
}

/* ============================================================================
   En-tête — [menu] titre / sous-titre [historique] [profil]
   ========================================================================== */
function AppHeader({ screen, user, onDrawer, onHistory, onProfile, onLogin }) {
  const isProfile = screen === 'profile'

  return (
    <header className="app-header">
      <button className="icon-button" type="button" aria-label="Ouvrir le menu" onClick={onDrawer}>
        <Icon name="menu" size={21} />
      </button>

      <div className="header-title">
        <strong>{isProfile ? 'Mon profil' : "SUP'ONE AI"}</strong>
        <span>
          {isProfile
            ? (user ? user.email || `Étudiant · ${SCHOOL_NAME}` : 'Invité')
            : `Assistant · ${SCHOOL_NAME}`}
        </span>
      </div>

      <div className="header-actions">
        {!isProfile && (
          <button className="icon-button" type="button" aria-label="Historique des questions" title="Historique" onClick={onHistory}>
            <Icon name="history" size={19} />
          </button>
        )}
        {user ? (
          <button className="avatar-button" type="button" aria-label="Ouvrir le profil" onClick={onProfile}>
            <Avatar label={initials(user.username)} small />
          </button>
        ) : (
          <button
            type="button"
            onClick={onLogin}
            style={{
              height: 34, padding: '0 13px', marginLeft: 2, flexShrink: 0,
              borderRadius: 'var(--r-full)', border: '1px solid var(--line-strong)',
              background: 'transparent', color: 'var(--ink)',
              fontSize: 10.5, fontWeight: 650,
            }}
          >
            Connexion
          </button>
        )}
      </div>
    </header>
  )
}

/* ============================================================================
   Tiroir — historique, profil, thème, aide, déconnexion
   ========================================================================== */
const STATUS_LABELS = {
  online: 'En ligne',
  degraded: 'Service partiel',
  offline: 'Hors ligne',
  checking: 'Connexion…',
}

function AppDrawer({
  open,
  user,
  history,
  serverStatus,
  faqCount,
  theme,
  onClose,
  onNew,
  onSelect,
  onProfile,
  onTheme,
  onShowAbout,
  onLogin,
  onLogout,
}) {
  if (!open) return null

  return (
    <>
      <button className="drawer-scrim open" type="button" aria-label="Fermer le menu" onClick={onClose} />
      <aside className="app-drawer open" aria-label="Menu et historique">
        <div className="drawer-header">
          <div className="drawer-brand">
            <BrandLogo size={30} />
            <div>
              <strong>SUP'ONE AI</strong>
              <span>Assistant {SCHOOL_NAME}</span>
            </div>
          </div>
          <button className="icon-button" type="button" aria-label="Fermer" onClick={onClose}>
            <Icon name="close" size={19} />
          </button>
        </div>

        <button className="new-chat-button" type="button" onClick={onNew}>
          <Icon name="plus" size={17} /> Nouvelle conversation
        </button>

        <div className="drawer-service">
          <StatusDot status={serverStatus} />
          <strong>{STATUS_LABELS[serverStatus] || '…'}</strong>
          {faqCount != null && serverStatus !== 'offline' && (
            <small>{Number(faqCount).toLocaleString('fr-FR')} FAQ</small>
          )}
        </div>

        <div className="drawer-history">
          <span className="drawer-label">Historique des questions</span>
          <div className="drawer-history-list">
            {!Array.isArray(history) || history.length === 0 ? (
              <p className="drawer-empty">Vos questions apparaîtront ici.</p>
            ) : (
              history.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="drawer-history-item"
                  onClick={() => { onSelect(item.id); onClose() }}
                >
                  <span>
                    <strong>{item.title || 'Sans titre'}</strong>
                    <small>{formatHistoryTime(item.createdAt)}</small>
                  </span>
                  <Icon name="chat" size={15} />
                </button>
              ))
            )}
          </div>
        </div>

        <div className="drawer-bottom">
          <button className="drawer-profile" type="button" onClick={onProfile}>
            <Avatar label={user ? initials(user.username) : '?'} small />
            <span>
              <strong>{user ? user.username : 'Invité'}</strong>
              <small>{user ? 'Voir mon profil' : 'Se connecter'}</small>
            </span>
            <Icon name={user ? 'user' : 'login'} size={16} />
          </button>

          <div className="drawer-theme">
            <span className="drawer-label">Thème</span>
            <div className="theme-options">
              <button type="button" className={theme === 'light' ? 'selected' : ''} aria-pressed={theme === 'light'} onClick={() => onTheme('light')}>
                <Icon name="sun" size={16} /> Clair
              </button>
              <button type="button" className={theme === 'dark' ? 'selected' : ''} aria-pressed={theme === 'dark'} onClick={() => onTheme('dark')}>
                <Icon name="moon" size={16} /> Sombre
              </button>
            </div>
          </div>

          <div className="drawer-links">
            <button className="drawer-link" type="button" onClick={() => { onShowAbout(); onClose() }}>
              <Icon name="shield" size={16} /> Aide
            </button>
          </div>

          {user ? (
            <button className="drawer-logout" type="button" onClick={onLogout}>
              <Icon name="logout" size={17} /> Se déconnecter
            </button>
          ) : (
            <button className="drawer-logout" type="button" onClick={() => { onClose(); onLogin() }} style={{ color: 'var(--ink)' }}>
              <Icon name="login" size={17} /> Se connecter
            </button>
          )}
        </div>
      </aside>
    </>
  )
}

/* ============================================================================
   Accueil
   ========================================================================== */
const CATEGORIES = [
  { icon: 'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0zM12 14a7 7 0 0 0-7 7h14a7 7 0 0 0-7-7z', label: 'Inscriptions & Admissions', query: "Comment s'inscrire à SUP'PTIC ?" },
  { icon: 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253', label: 'Programmes & Filières', query: "Quelles filières propose SUP'PTIC ?" },
  { icon: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z', label: 'Examens & Résultats', query: 'Quand sont les prochains examens et les résultats ?' },
  { icon: 'M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z', label: 'Vie Étudiante', query: "Comment se passe la vie étudiante à SUP'PTIC ?" },
]

function Welcome({ suggestions, disabled, onSelect, user }) {
  const hour = new Date().getHours()
  const moment = hour >= 5 && hour < 21 ? 'Bonjour' : 'Bonsoir'
  const greeting = user ? `${moment}, ${user.username} 👋` : `${moment} 👋`

  const faqQuestions = suggestions?.length > 0
    ? suggestions.slice(0, 4)
    : [
        'Quels sont les frais de scolarité ?',
        'Quand commencent les inscriptions ?',
        'Comment consulter mes résultats ?',
      ]

  return (
    <div className="welcome">
      <div className="welcome-logo">
        <BrandLogo size={56} />
      </div>
      <h2 className="welcome-greeting">{greeting}</h2>
      <p className="welcome-lead">Comment puis-je vous aider ?</p>
      <p className="welcome-text">
        Posez vos questions sur {SCHOOL_NAME}, les formations et la vie étudiante.
      </p>

      <div className="category-grid">
        {CATEGORIES.map((cat, i) => (
          <button
            key={cat.label}
            className="category-card"
            type="button"
            disabled={disabled}
            onClick={() => onSelect(cat.query)}
            style={{ animationDelay: `${i * 60}ms` }}
          >
            <span className="category-icon">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d={cat.icon} />
              </svg>
            </span>
            <span>{cat.label}</span>
          </button>
        ))}
      </div>

      {faqQuestions.length > 0 && (
        <div className="faq-block">
          <h3 className="faq-title">Questions fréquentes</h3>
          <div className="faq-list">
            {faqQuestions.map((text, i) => (
              <button
                key={text}
                className="faq-item"
                type="button"
                disabled={disabled}
                onClick={() => onSelect(text)}
                style={{ animationDelay: `${(CATEGORIES.length + i) * 60}ms` }}
              >
                <span>{text}</span>
                <span><IcoChevRight /></span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

/* ============================================================================
   Feedback d'une réponse
   ========================================================================== */
function MessageFeedback({ message, onSubmit, onToast }) {
  const [vote, setVote] = useState(null)
  const [editorOpen, setEditorOpen] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
  const canRate = message.mode === 'faq' && message.faqId

  const send = async (type, comment = '') => {
    if (busy || vote || !canRate) return
    setBusy(true)
    try {
      await onSubmit({
        faqId: message.faqId,
        feedbackType: type,
        question: message.userQuestion,
        score: message.score,
        comment,
      })
      setVote(type)
      setEditorOpen(false)
      onToast?.(type === 'positif' ? 'Merci pour votre retour.' : 'Merci, votre retour nous aide à améliorer les réponses.')
    } catch {
      onToast?.("Impossible d'envoyer le retour")
    } finally {
      setBusy(false)
    }
  }

  const copy = async () => {
    let ok = false
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(message.content)
        ok = true
      }
    } catch {
      ok = false
    }

    if (!ok) {
      const area = document.createElement('textarea')
      area.value = message.content
      area.style.position = 'fixed'
      area.style.opacity = '0'
      document.body.appendChild(area)
      area.select()
      try { ok = document.execCommand('copy') } catch { ok = false }
      area.remove()
    }

    if (ok) {
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    }
    onToast?.(ok ? 'Réponse copiée.' : "La copie n'est pas disponible ici.")
  }

  return (
    <div className="feedback-area">
      <div className="message-actions">
        {canRate && (
          <>
            <button
              type="button"
              className={vote === 'positif' ? 'positive active' : ''}
              aria-label="Réponse utile"
              aria-pressed={vote === 'positif'}
              title="Réponse utile"
              disabled={busy || !!vote}
              onClick={() => send('positif')}
            >
              <Icon name="thumbUp" size={15} />
            </button>
            <button
              type="button"
              className={vote === 'negatif' ? 'negative active' : ''}
              aria-label="Réponse peu utile"
              aria-pressed={vote === 'negatif'}
              title="Réponse peu utile"
              disabled={busy || !!vote}
              onClick={() => { setEditorOpen(true); haptic('light') }}
            >
              <Icon name="thumbDown" size={15} />
            </button>
          </>
        )}
        <button type="button" aria-label="Copier la réponse" title={copied ? 'Copié' : 'Copier la réponse'} onClick={copy}>
          <Icon name={copied ? 'check' : 'copy'} size={15} />
        </button>
      </div>

      {vote === 'negatif' && !editorOpen && (
        <span className="feedback-saved"><Icon name="check" size={12} /> Retour envoyé</span>
      )}

      {editorOpen && !vote && (
        <form
          className="feedback-form"
          onSubmit={(event) => {
            event.preventDefault()
            send('negatif', note.trim())
          }}
        >
          <label htmlFor={`feedback-${message.id}`}>Qu'est-ce qui ne va pas ?</label>
          <textarea
            id={`feedback-${message.id}`}
            value={note}
            onChange={(event) => setNote(event.target.value)}
            rows={3}
            maxLength={500}
            placeholder="Décrivez le problème rencontré…"
          />
          <div className="feedback-form-actions">
            <button type="button" onClick={() => setEditorOpen(false)}>Annuler</button>
            <button type="submit" disabled={busy}>Envoyer</button>
          </div>
        </form>
      )}
    </div>
  )
}

/* ============================================================================
   Messages
   ========================================================================== */
function BotMessage({ message, onSubmitFeedback, onToast }) {
  const loading = message.status === 'loading'
  const streaming = message.status === 'streaming'
  const done = message.status === 'done'

  if (message.status === 'error') {
    return (
      <div className="message-row">
        <Avatar logo small />
        <div className="message-block" style={{ maxWidth: '92%' }}>
          <span className="message-author">{ASSISTANT_NAME}</span>
          <div className="feedback-form" style={{ marginTop: 0 }}>
            <p style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 12, fontWeight: 650 }}>
              <span aria-hidden style={{ color: 'var(--error)' }}>⚠</span> Connexion impossible
            </p>
            <p style={{ marginTop: 5, color: 'var(--ink-2)', fontSize: 11.5, lineHeight: 1.6 }}>{message.content}</p>
            {message.userQuestion && (
              <button
                type="button"
                onClick={() => chatActionsRef.current?.sendMessage(message.userQuestion)}
                style={{
                  display: 'inline-flex', alignItems: 'center', gap: 6, marginTop: 10,
                  minHeight: 34, padding: '0 12px', borderRadius: 'var(--r-full)',
                  border: '1px solid var(--line-strong)', background: 'transparent',
                  color: 'var(--ink)', fontSize: 10.5, fontWeight: 650,
                }}
              >
                <IcoRefresh /> Réessayer
              </button>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="message-row">
      <Avatar logo small />
      <div className="message-block">
        <span className="message-author">{ASSISTANT_NAME}</span>
        {loading ? (
          <div className="typing-indicator" aria-label={`${ASSISTANT_NAME} écrit`}>
            <span className="typing-dots"><i /><i /><i /></span>
            {message.statusLabel && <span className="typing-label">{message.statusLabel}</span>}
          </div>
        ) : (
          <div className="message-text">
            {renderMd(message.content)}
            {streaming && (
              <span style={{
                display: 'inline-block', width: 2, height: '1em', marginLeft: 2,
                background: 'var(--accent)', verticalAlign: 'text-bottom',
                animation: 'blink .8s step-end infinite',
              }} />
            )}
          </div>
        )}
        {done && message.time && <span className="message-time">{message.time}</span>}
        {done && message.content && (
          <MessageFeedback message={message} onSubmit={onSubmitFeedback} onToast={onToast} />
        )}
      </div>
    </div>
  )
}

function AssistantScreen({
  messages,
  showWelcome,
  suggestions,
  isProcessing,
  sendMessage,
  messageListRef,
  onScroll,
  onSubmitFeedback,
  onToast,
  serverStatus,
  faqCount,
  user,
}) {
  const offline = serverStatus === 'offline'

  return (
    <div className="chat-content">
      <main
        ref={messageListRef}
        onScroll={onScroll}
        className="message-list"
        aria-live="polite"
        aria-label="Conversation"
      >
        {showWelcome ? (
          <Welcome
            suggestions={suggestions}
            disabled={isProcessing}
            onSelect={sendMessage}
            user={user}
          />
        ) : (
          <div className="conversation-inner">
            <div className="chat-date">Aujourd'hui</div>
            {messages.map((message) => (
              message.role === 'user' ? (
                <div key={message.id} className="message-row user-row">
                  <div className="message-block">
                    <div className="user-bubble">{message.content}</div>
                    {message.time && <span className="message-time">{message.time}</span>}
                  </div>
                </div>
              ) : (
                <BotMessage
                  key={message.id}
                  message={message}
                  onSubmitFeedback={onSubmitFeedback}
                  onToast={onToast}
                />
              )
            ))}
            <div className="chat-anchor" aria-hidden="true" />
          </div>
        )}
      </main>
      <Composer
        disabled={isProcessing || offline}
        onSend={sendMessage}
        online={!offline}
        faqCount={faqCount}
      />
    </div>
  )
}

/* ============================================================================
   Composeur
   ========================================================================== */
function Composer({ disabled, onSend, online, faqCount }) {
  const [value, setValue] = useState('')
  const ref = useRef(null)
  const MAX = 500

  const autoResize = useCallback(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`
  }, [])

  const submit = useCallback(() => {
    const text = value.trim()
    if (!text || disabled) return
    haptic('light')
    onSend(text)
    setValue('')
    if (ref.current) ref.current.style.height = 'auto'
  }, [value, disabled, onSend])

  const onKey = (event) => {
    // Sur mobile natif, Enter insère un saut de ligne (le bouton envoie).
    if (event.key === 'Enter' && !event.shiftKey && !isNative) {
      event.preventDefault()
      submit()
    }
  }

  const canSend = value.trim().length > 0 && !disabled

  return (
    <div className="composer-area">
      <div className="composer-inner">
        <form
          className="composer"
          onSubmit={(event) => { event.preventDefault(); submit() }}
        >
          <label className="sr-only" htmlFor="supone-question">Votre question</label>
          <textarea
            id="supone-question"
            ref={ref}
            value={value}
            onChange={(event) => { setValue(event.target.value.slice(0, MAX)); autoResize() }}
            onKeyDown={onKey}
            placeholder="Posez votre question…"
            disabled={disabled}
            rows={1}
            autoComplete="off"
            enterKeyHint={isNative ? 'enter' : 'send'}
          />
          <div className="composer-footer">
            <span className="composer-status">
              <i className={online ? '' : 'offline'} />
              {online
                ? `IA · ${faqCount != null ? Number(faqCount).toLocaleString('fr-FR') + ' FAQ' : 'en ligne'}`
                : 'Serveur hors ligne'}
            </span>
            <button className="composer-send" type="submit" disabled={!canSend} aria-label="Envoyer le message">
              <Icon name="send" size={17} />
            </button>
          </div>
        </form>
        <p className="chat-disclaimer">SUP'ONE peut faire des erreurs. Vérifiez les informations importantes.</p>
      </div>
    </div>
  )
}

/* ============================================================================
   Profil
   ========================================================================== */
function ProfileScreen({ user, notificationsEnabled, onToggleNotifications, onAssistant, onLogin, onLogout, onSaveProfile }) {
  const [editing, setEditing] = useState(false)
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const startEdit = () => {
    setUsername(user?.username || '')
    setEmail(user?.email || '')
    setError('')
    setEditing(true)
  }

  const save = async (event) => {
    event.preventDefault()
    if (saving) return
    const name = username.trim()
    const mail = email.trim()
    if (name.length < 3) { setError('Le nom doit contenir au moins 3 caractères.'); return }
    if (mail && !/^\S+@\S+\.\S+$/.test(mail)) { setError('Adresse email invalide.'); return }

    setSaving(true)
    setError('')
    try {
      await onSaveProfile({ username: name, email: mail })
      setEditing(false)
    } catch (e) {
      setError(e.message || "La mise à jour n'a pas pu être enregistrée.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="profile-page">
      <div className="profile-inner">
        <section className="profile-hero">
          <Avatar label={user ? initials(user.username) : '?'} />
          <h1>{user ? user.username : 'Invité'}</h1>
          <p>{user ? (user.email || `Étudiant · ${SCHOOL_NAME}`) : `Vous utilisez SUP'ONE AI sans compte`}</p>
          <span className="profile-badge">{user ? `Étudiant · ${SCHOOL_NAME}` : 'Accès invité'}</span>
        </section>

        {user && editing && (
          <section className="profile-section">
            <h2>Mon compte</h2>
            <form className="profile-edit" onSubmit={save}>
              <label htmlFor="profile-name">Nom</label>
              <input
                id="profile-name"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="name"
                maxLength={60}
              />
              <label htmlFor="profile-email">Email</label>
              <input
                id="profile-email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                placeholder="vous@exemple.com"
                maxLength={120}
              />
              {error && <p className="profile-error" role="alert">{error}</p>}
              <div className="profile-edit-actions">
                <button type="button" disabled={saving} onClick={() => { setEditing(false); setError('') }}>Annuler</button>
                <button type="submit" className="primary" disabled={saving}>
                  {saving ? 'Enregistrement…' : 'Enregistrer'}
                </button>
              </div>
            </form>
          </section>
        )}

        <section className="profile-section">
          <h2>Préférences</h2>
          <div className="setting-row">
            <span className="setting-icon"><Icon name="bell" size={19} /></span>
            <div><strong>Notifications de l'école</strong><small>Annonces, devoirs et résultats</small></div>
            <button
              className={notificationsEnabled ? 'switch checked' : 'switch'}
              type="button"
              role="switch"
              aria-checked={notificationsEnabled}
              aria-label="Notifications de l'école"
              onClick={onToggleNotifications}
            ><span /></button>
          </div>
          <div className="setting-row">
            <span className="setting-icon"><Icon name="chat" size={19} /></span>
            <div><strong>Langue</strong><small>Français</small></div>
          </div>
        </section>

        <section className="profile-section privacy-section">
          <h2>Confidentialité</h2>
          <div className="privacy-row">
            <Icon name="shield" size={21} />
            <p>Vos données scolaires restent accessibles uniquement depuis votre compte.</p>
          </div>
        </section>

        <div className="profile-actions">
          {user ? (
            <>
              {!editing && (
                <button type="button" onClick={startEdit}>
                  <Icon name="user" size={17} /> Modifier le profil
                </button>
              )}
              <button type="button" className="danger" onClick={onLogout}>
                <Icon name="logout" size={17} /> Se déconnecter
              </button>
            </>
          ) : (
            <button type="button" className="primary" onClick={() => onLogin('login')}>
              <Icon name="login" size={17} /> Se connecter
            </button>
          )}
          <button type="button" onClick={onAssistant}>
            <Icon name="chat" size={17} /> Revenir à l'assistant
          </button>
        </div>
        <p className="profile-footnote">SUP'ONE AI · {SCHOOL_NAME} · v{APP_VERSION}</p>
      </div>
    </div>
  )
}

/* ============================================================================
   Déconnexion / état déconnecté
   ========================================================================== */
function LogoutDialog({ onCancel, onConfirm }) {
  return (
    <div className="dialog-backdrop" onClick={onCancel}>
      <section className="dialog-card" role="dialog" aria-modal="true" aria-labelledby="logout-title" onClick={(event) => event.stopPropagation()}>
        <h2 id="logout-title">Se déconnecter ?</h2>
        <p>Vous pourrez vous reconnecter pour retrouver vos conversations.</p>
        <div className="dialog-actions">
          <button type="button" onClick={onCancel}>Annuler</button>
          <button className="danger-button" type="button" onClick={onConfirm}>Se déconnecter</button>
        </div>
      </section>
    </div>
  )
}

function LoggedOutScreen({ onLogin, onContinue }) {
  return (
    <div className="logged-out-screen">
      <span className="logged-out-logo"><Icon name="school" size={32} /></span>
      <h1>À bientôt !</h1>
      <p>Vous êtes déconnecté de votre espace {SCHOOL_NAME}.</p>
      <div className="profile-actions">
        <button type="button" className="primary" onClick={onLogin}>
          <Icon name="login" size={17} /> Se reconnecter
        </button>
        <button type="button" onClick={onContinue}>
          <Icon name="chat" size={17} /> Continuer sans compte
        </button>
      </div>
    </div>
  )
}

/* ============================================================================
   Utilitaires d'écran
   ========================================================================== */
function Toast({ message }) {
  if (!message) return null
  return <div className="toast" role="status">{message}</div>
}

function ScrollFab({ visible, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label="Descendre"
      style={{
        position: 'absolute',
        bottom: `calc(96px + var(--safe-bottom) + var(--keyboard-offset))`,
        right: isNative ? 'max(12px, env(safe-area-inset-right))' : 16,
        width: 36, height: 36, borderRadius: '50%',
        background: 'var(--surface)', border: '1px solid var(--line)',
        color: 'var(--ink-2)', display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: 'var(--shadow-sm)', zIndex: 10,
        opacity: visible ? 1 : 0,
        transform: visible ? 'translateY(0)' : 'translateY(8px)',
        transition: 'opacity var(--t-base), transform var(--t-base)',
        pointerEvents: visible ? 'auto' : 'none',
      }}
    >
      <IcoChevDown />
    </button>
  )
}

function LoadingScreen() {
  return (
    <div style={{
      flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
      gap: 16, animation: 'fadeIn .4s ease',
    }}>
      <div style={{ width: 40, height: 40, overflow: 'hidden', borderRadius: '50%', boxShadow: 'var(--shadow-sm)', animation: 'pulse 1.5s ease infinite' }}>
        <BrandLogo size={40} />
      </div>
      <p style={{ fontSize: 12, color: 'var(--ink-2)', fontWeight: 500 }}>Chargement...</p>
    </div>
  )
}

function InstallBanner({ onInstall, onDismiss }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 12,
      margin: '10px auto 0', padding: '10px 12px 10px 14px',
      maxWidth: 'var(--thread-max)', width: 'calc(100% - 32px)',
      background: 'var(--surface)', border: '1px solid var(--line)',
      borderRadius: 'var(--r-md)', animation: 'slideDown .25s ease', flexShrink: 0,
    }}>
      <div style={{ width: 36, height: 36, borderRadius: '50%', overflow: 'hidden', flexShrink: 0 }}>
        <BrandLogo size={36} />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 12, fontWeight: 600 }}>Installer SUP'ONE AI</p>
        <p style={{ fontSize: 11, color: 'var(--ink-2)', marginTop: 1 }}>Accès rapide depuis l'écran d'accueil</p>
      </div>
      <button onClick={onInstall} style={{ minHeight: 34, padding: '0 14px', background: 'var(--control)', color: 'var(--on-control)', borderRadius: 'var(--r-full)', fontSize: 11, fontWeight: 600, flexShrink: 0 }}>Installer</button>
      <button onClick={onDismiss} aria-label="Fermer" style={{ color: 'var(--ink-3)', padding: 6, fontSize: 16, lineHeight: 1 }}>&times;</button>
    </div>
  )
}

function OfflineBanner({ onRetry, retrying }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 10,
      margin: '10px auto 0', padding: '10px 12px 10px 14px',
      maxWidth: 'var(--thread-max)', width: 'calc(100% - 32px)',
      background: 'var(--error-bg)', border: '1px solid var(--error-border)',
      borderRadius: 'var(--r-md)', animation: 'slideDown .25s ease', flexShrink: 0,
    }}>
      <span style={{ color: 'var(--error)', flexShrink: 0 }}><IcoWifiOff /></span>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 12, fontWeight: 600 }}>Connexion impossible</p>
        <p style={{ fontSize: 11, color: 'var(--ink-2)', marginTop: 1 }}>Vérifiez votre connexion internet puis réessayez</p>
      </div>
      <button onClick={onRetry} disabled={retrying} style={{
        minHeight: 36, padding: '0 14px', borderRadius: 'var(--r-full)', flexShrink: 0,
        background: 'transparent', border: '1px solid var(--error-border)',
        color: 'var(--error)', fontSize: 11, fontWeight: 600,
        opacity: retrying ? 0.6 : 1,
      }}>
        {retrying ? '…' : 'Réessayer'}
      </button>
    </div>
  )
}

function DegradedBanner() {
  return (
    <div style={{
      padding: '7px 16px', textAlign: 'center', fontSize: 11, fontWeight: 500,
      color: 'var(--warning)', background: 'var(--warning-bg)',
      borderBottom: '1px solid var(--warning-border)', flexShrink: 0,
    }}>
      Base FAQ en cours d'indexation
    </div>
  )
}

function AboutModal({ open, onClose }) {
  if (!open) return null
  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 200, display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'var(--overlay)', animation: 'fadeIn .2s ease', padding: 20,
    }}>
      <div style={{
        width: '100%', maxWidth: 440, padding: 28, borderRadius: 'var(--r-lg)',
        background: 'var(--surface)', border: '1px solid var(--line)',
        boxShadow: 'var(--shadow-md)', position: 'relative',
        animation: 'slideUp .25s cubic-bezier(0.16, 1, 0.3, 1)',
      }}>
        <button onClick={onClose} aria-label="Fermer" style={{
          position: 'absolute', top: 12, right: 12,
          width: 28, height: 28, borderRadius: 6,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--ink-3)', background: 'transparent',
        }}>
          <Icon name="close" size={15} />
        </button>
        <div style={{ textAlign: 'center', marginBottom: 20 }}>
          <div style={{ width: 40, height: 40, borderRadius: '50%', marginBottom: 14, overflow: 'hidden', display: 'inline-block', boxShadow: 'var(--shadow-sm)' }}>
            <BrandLogo size={40} />
          </div>
          <h2 style={{ fontSize: 17, fontWeight: 700 }}>SUP'ONE AI</h2>
        </div>
        <p style={{ fontSize: 12, color: 'var(--ink-2)', lineHeight: 1.6, marginBottom: 12 }}>
          Assistant virtuel intelligent pour {SCHOOL_NAME}. Développé par l'équipe SUP'ONE.
        </p>
        <p style={{ fontSize: 12, color: 'var(--ink-2)', lineHeight: 1.6, marginBottom: 12 }}>
          {renderMd(`**Version :** ${APP_VERSION}`)}
        </p>
        <p style={{ fontSize: 12, color: 'var(--ink-2)', lineHeight: 1.6 }}>
          Plus d'infos : <a href="https://e-supptic.cm/" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent)', textDecoration: 'none' }}>e-supptic.cm</a>
        </p>
      </div>
    </div>
  )
}

/* ============================================================================
   Application
   ========================================================================== */
export default function App() {
  const chat = useChat()
  const pwa = usePwaInstall()
  const { theme, toggleTheme } = useTheme()
  const [screen, setScreen] = useState('chat')
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [logoutOpen, setLogoutOpen] = useState(false)
  const [loggedOut, setLoggedOut] = useState(false)
  const [showScrollFab, setShowScrollFab] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [user, setUser] = useState(null)
  const [authView, setAuthView] = useState(null)
  const [authError, setAuthError] = useState(null)
  const [showAbout, setShowAbout] = useState(false)
  // APK compilé sans VITE_API_URL : on ouvre directement la configuration du backend
  const [showServer, setShowServer] = useState(() => isNative && !getApiBase())
  const [isAuthenticating, setIsAuthenticating] = useState(false)
  const [notificationsEnabled, setNotificationsEnabled] = useState(() => {
    try { return localStorage.getItem('supone-notifications') !== '0' } catch { return true }
  })
  const { refreshHistory } = chat

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      // Validation réelle du token stocké auprès du backend (/api/auth/me/)
      const validUser = await validateStoredAuth()
      if (cancelled) return
      if (validUser) {
        setUser(validUser)
        refreshHistory()
      }
    })()
    return () => { cancelled = true }
  }, [refreshHistory])

  useEffect(() => {
    try { localStorage.setItem('supone-notifications', notificationsEnabled ? '1' : '0') } catch { /* ignore */ }
  }, [notificationsEnabled])

  useNativeKeyboard()

  const handleLogin = async (credentials, mode) => {
    setIsAuthenticating(true)
    setAuthError(null)
    try {
      const userData = mode === 'signup'
        ? await apiRegister(credentials)
        : await apiLogin(credentials)
      setUser(userData)
      setAuthView(null)
      setLoggedOut(false)
      setScreen('chat')
      chat.showToastMsg(`Bienvenue ${userData.username} !`)
      chat.refreshHistory()
    } catch (e) {
      setAuthError(e.message || 'Une erreur est survenue')
    } finally {
      setIsAuthenticating(false)
    }
  }

  const handleLogout = () => {
    apiLogout()
    setUser(null)
    chat.resetChat()
    setLogoutOpen(false)
    setDrawerOpen(false)
    setLoggedOut(true)
    setScreen('chat')
  }

  const handleSaveProfile = async ({ username, email }) => {
    const saved = await apiUpdateProfile({ username, email })
    setUser(saved)
    chat.showToastMsg('Profil mis à jour')
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    const status = await chat.refreshHealth()
    setRefreshing(false)
    if (status === 'online') chat.showToastMsg('Connexion restaurée')
  }

  const handleScroll = () => {
    chat.onListScroll()
    const el = chat.listRef.current
    if (!el) return
    setShowScrollFab(el.scrollHeight - el.scrollTop - el.clientHeight > 120)
  }

  const handleInstall = async () => {
    const ok = await pwa.install()
    if (ok) chat.showToastMsg('Installée !')
  }

  const setTheme = (next) => {
    if (next !== theme) toggleTheme()
  }

  const openLogin = (mode = 'login') => {
    setAuthError(null)
    setAuthView(mode)
    setLoggedOut(false)
  }

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: GLOBAL_STYLE + INTERFACE_STYLE + KEYFRAMES }} />
      <div className="supone-app" data-theme={theme}>
        <div className="app-window">
          <AppDrawer
            open={drawerOpen}
            user={user}
            history={chat.history || []}
            serverStatus={chat.serverStatus}
            faqCount={chat.healthInfo?.faq_count}
            theme={theme}
            onClose={() => setDrawerOpen(false)}
            onNew={() => { chat.resetChat(); setScreen('chat'); setDrawerOpen(false); setLoggedOut(false) }}
            onSelect={chat.loadThread}
            onProfile={() => { setScreen('profile'); setDrawerOpen(false) }}
            onTheme={setTheme}
            onShowAbout={() => setShowAbout(true)}
            onLogin={() => openLogin('login')}
            onLogout={() => { setDrawerOpen(false); setLogoutOpen(true) }}
          />

          <section className="app-main">
            <AppHeader
              screen={screen}
              user={user}
              onDrawer={() => setDrawerOpen(true)}
              onHistory={() => setDrawerOpen(true)}
              onProfile={() => setScreen('profile')}
              onLogin={() => openLogin('login')}
            />

            {pwa.showBanner && <InstallBanner onInstall={handleInstall} onDismiss={pwa.dismiss} />}
            {chat.serverStatus === 'offline' && (
              <OfflineBanner onRetry={handleRefresh} retrying={refreshing} />
            )}
            {chat.serverStatus === 'degraded' && <DegradedBanner />}

            {isAuthenticating ? (
              <LoadingScreen />
            ) : authView ? (
              <AuthPage
                mode={authView}
                submitting={isAuthenticating}
                serverError={authError}
                onSwitch={() => { setAuthError(null); setAuthView(authView === 'login' ? 'signup' : 'login') }}
                onLogin={handleLogin}
              />
            ) : loggedOut ? (
              <LoggedOutScreen
                onLogin={() => openLogin('login')}
                onContinue={() => { setLoggedOut(false); setScreen('chat') }}
              />
            ) : screen === 'profile' ? (
              <ProfileScreen
                user={user}
                notificationsEnabled={notificationsEnabled}
                onToggleNotifications={() => setNotificationsEnabled((previous) => !previous)}
                onAssistant={() => setScreen('chat')}
                onLogin={openLogin}
                onLogout={() => setLogoutOpen(true)}
                onSaveProfile={handleSaveProfile}
              />
            ) : (
              <>
                <AssistantScreen
                  messages={chat.messages}
                  showWelcome={chat.showWelcome}
                  suggestions={chat.suggestions}
                  isProcessing={chat.isProcessing}
                  sendMessage={chat.sendMessage}
                  messageListRef={chat.listRef}
                  onScroll={handleScroll}
                  onSubmitFeedback={chat.sendFeedback}
                  onToast={chat.showToastMsg}
                  serverStatus={chat.serverStatus}
                  faqCount={chat.healthInfo?.faq_count}
                  user={user}
                />
                <ScrollFab visible={showScrollFab} onClick={() => { chat.scrollToBottom(); setShowScrollFab(false) }} />
              </>
            )}
          </section>

          {logoutOpen && (
            <LogoutDialog
              onCancel={() => setLogoutOpen(false)}
              onConfirm={handleLogout}
            />
          )}
          <Toast message={chat.toast} />
        </div>

        <AboutModal open={showAbout} onClose={() => setShowAbout(false)} />
        <ServerSettings open={showServer} onClose={() => setShowServer(false)} />
      </div>
    </>
  )
}
