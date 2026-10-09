import { Capacitor } from '@capacitor/core'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useChat, chatActionsRef } from './hooks/useChat'
import { useTheme } from './hooks/useTheme'
import { usePwaInstall } from './hooks/usePwaInstall'
import { useNativeKeyboard } from './hooks/useNativeKeyboard'
import { apiLogin, apiRegister, apiLogout, validateStoredAuth } from './api/client'
import { haptic } from './utils/haptics'
import { GLOBAL_STYLE, KEYFRAMES } from './components/designTokens'
import AuthPage from './components/AuthPage'
import NeuralSplash from './components/NeuralSplash'
import { Svg, stroke, IcoMenu, IcoSun, IcoMoon, IcoHistory, IcoPlus, IcoRefresh, IcoWifiOff, IcoChevDown, IcoChevRight, IcoSend, IcoCopy, IcoCheck, IcoThumbUp, IcoThumbDown, BrandLogo, StatusDot, SubtlePill } from './components/uiPrimitives'

const isNative = Capacitor.isNativePlatform()

/* Le design system (tokens + keyframes) vit dans ./components/designTokens.js,
   les primitives (icônes, logo, pilules) dans ./components/uiPrimitives.jsx et
   l'écran de connexion dans ./components/AuthPage.jsx. */

function renderMd(text) {
  if (!text) return null
  return text.split('\n').map((line, i) => {
    const parts = line.split(/\*\*(.*?)\*\*/g)
    const nodes = parts.map((p, j) => j % 2 === 1 ? <strong key={j} style={{ fontWeight: 600 }}>{p}</strong> : p)
    return <p key={i} style={{ margin: i > 0 ? '4px 0 0' : 0, lineHeight: 1.65 }}>{nodes}</p>
  })
}

/** Vrai si l'utilisateur est remonté d'au moins 150 px dans le fil :
    le bouton « descendre » devient alors utile (état mis à jour par
    useChat.onListScroll avant chaque appel). */
const shouldShowScrollFab = (el, userScrolledAway) =>
  Boolean(el) && Boolean(userScrolledAway) && el.scrollHeight - el.scrollTop - el.clientHeight > 150

function SidebarButton({ children, onClick, label, active, danger }) {
  const [hov, setHov] = useState(false)
  return (
    <button
      type="button" onClick={onClick} aria-label={label} title={label}
      onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}
      style={{
        width: 40, height: 40, borderRadius: 'var(--r-sm)',
        background: active ? 'var(--bg-tertiary)' : hov ? 'var(--bg-hover)' : 'transparent',
        transition: 'background var(--t-fast), color var(--t-fast)',
        flexShrink: 0,
      }}
    >{children}</button>
  )
}

/* ============================================================================
   HEADER — moderne et épuré : [menu] (logo) SUP'ONE AI .... [+] [déconnexion]
   Les deux actions du chat sont côte à côte, sur une même ligne, en icônes
   40×40 sans bordure circulaire : le « + » reprend l'esprit du bouton de
   nouvelle conversation de ChatGPT, la déconnexion reste clairement identifiée.
   Le mode nuit vit dans le menu hamburger, le statut serveur dans la sidebar.
   ========================================================================== */
function Header({ onToggleSidebar, user, onAuthClick, onLogout, onNewChat, subtleIcons }) {
  const [hovered, setHovered] = useState(null)

  /* Bouton d'action ghost : 40×40, survol subtil, aligné, jamais de cercle épais */
  const actionStyle = (kind, hoverBg) => ({
    width: 40, height: 40, padding: 0,
    display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
    borderRadius: 10, flexShrink: 0,
    background: hovered === kind ? hoverBg : 'transparent',
    color: hovered === kind ? (kind === 'logout' ? 'var(--error)' : 'var(--accent)') : 'var(--text-secondary)',
    transition: 'background var(--t-fast), color var(--t-fast)',
  })

  return (
    <header style={{
      display: 'flex', alignItems: 'center', gap: 6, height: 56,
      padding: '0 12px', paddingTop: 'var(--safe-top)',
      background: 'var(--bg-secondary)', borderBottom: '1px solid var(--border-light)',
      boxShadow: '0 1px 2px rgba(8,12,22,.04)',
      flexShrink: 0, zIndex: 10,
    }}>
      <SidebarButton onClick={onToggleSidebar} label="Menu">
        <IcoMenu />
      </SidebarButton>

      {/* Marque : priorité visuelle — jamais coupée, jamais surchargée */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 9, flex: 1, minWidth: 0, marginLeft: 2 }}>
        <span className="header-logo"><BrandLogo size={26} /></span>
        <h1 style={{
          fontSize: 'var(--fs-lg)', fontWeight: 700, color: 'var(--text-primary)',
          letterSpacing: '-0.01em', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
          flexShrink: 1, minWidth: 0,
        }}>
          SUP'ONE AI
        </h1>
        {subtleIcons}
      </div>

      {/* Actions du chat, côte à côte sur une même ligne */}
      {user ? (
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexShrink: 0 }}>
          <button
            type="button" onClick={onNewChat}
            aria-label="Nouvelle conversation" title="Nouvelle conversation"
            onMouseEnter={() => setHovered('new')} onMouseLeave={() => setHovered(null)}
            style={actionStyle('new', 'var(--accent-bg)')}
          >
            <IcoPlus size={18} />
          </button>
          <button
            type="button" onClick={onLogout}
            aria-label="Déconnexion" title="Se déconnecter"
            onMouseEnter={() => setHovered('logout')} onMouseLeave={() => setHovered(null)}
            style={actionStyle('logout', 'var(--error-bg)')}
          >
            <Svg size={16}>{stroke('M18.36 6.64a9 9 0 1 1-12.73 0M12 2v10', 1.5)}</Svg>
          </button>
        </div>
      ) : (
        <button
          type="button" onClick={onAuthClick}
          style={{
            height: 40, padding: '0 16px',
            display: 'inline-flex', alignItems: 'center',
            borderRadius: 'var(--r-full)', flexShrink: 0,
            background: 'var(--accent-bg)', color: 'var(--accent)',
            fontSize: 'var(--fs-sm)', fontWeight: 600,
            transition: 'background var(--t-fast), color var(--t-fast)',
          }}
          onMouseEnter={e => e.currentTarget.style.background = 'var(--accent-border)'}
          onMouseLeave={e => e.currentTarget.style.background = 'var(--accent-bg)'}
        >
          Connexion
        </button>
      )}
    </header>
  )
}

function Sidebar({ open, onClose, history, onSelect, onShowAbout, onProfileClick, onNewChat, serverStatus, faqCount, isDark, onToggleTheme }) {
  const [isLoading, setIsLoading] = useState(true)
  const statusLabels = { online: 'En ligne', degraded: 'Service partiel', offline: 'Hors ligne', checking: 'Connexion...' }

  useEffect(() => {
    if (open) {
      if (Array.isArray(history)) {
        const t = setTimeout(() => setIsLoading(false), 300)
        return () => clearTimeout(t)
      }
    } else {
      setIsLoading(true)
    }
  }, [open, history])

  if (!open) return null

  return (
    <aside className="app-sidebar" style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 'auto', zIndex: 100, display: 'flex' }}>
      <div style={{
        width: 'var(--sidebar-w)', background: 'var(--bg-secondary)',
        borderRight: '1px solid var(--border-light)',
        display: 'flex', flexDirection: 'column',
        /* Zones sûres : la barre de statut ne masque pas le titre,
           les commandes du téléphone ne masquent pas le pied de sidebar. */
        paddingTop: 'var(--safe-top)',
        animation: 'slideRight .25s cubic-bezier(0.16, 1, 0.3, 1)',
        zIndex: 102,
      }}>
        <div style={{ padding: '14px 14px 14px 16px', flexShrink: 0, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 'var(--fs-base)', fontWeight: 600, color: 'var(--text-primary)', minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>Discussions</span>
          <SidebarButton onClick={onClose} label="Fermer le menu">
            <Svg size={16}>{stroke('M18 6L6 18M6 6l12 12', 1.5)}</Svg>
          </SidebarButton>
        </div>

        <div style={{ padding: '0 14px 14px', flexShrink: 0 }}>
          <button
            onClick={() => { onNewChat(); onClose(); }}
            style={{
              display: 'flex', alignItems: 'center', gap: 8, width: '100%',
              padding: '10px 12px', borderRadius: 8,
              border: '1px solid var(--border)',
              color: 'var(--text-primary)', fontSize: 'var(--fs-sm)',
              background: 'transparent', transition: 'background var(--t-fast)',
            }}
            onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
            onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
          >
          <IcoPlus /> Nouvelle conversation
        </button>
        </div>

        {/* État du service : visible dans la navigation, pas dans le header */}
        <div style={{ margin: '0 14px 12px', padding: '10px 12px', flexShrink: 0, borderRadius: 'var(--r-md)', background: 'var(--bg-primary)', border: '1px solid var(--border-light)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <StatusDot status={serverStatus} />
            <span style={{ fontSize: 'var(--fs-xs)', fontWeight: 600, color: 'var(--text-primary)' }}>
              {statusLabels[serverStatus] || '…'}
            </span>
            {faqCount != null && serverStatus !== 'offline' && (
              <span style={{ marginLeft: 'auto', display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 11.5, color: 'var(--text-tertiary)' }}>
                <IcoHistory size={13} /> {faqCount.toLocaleString('fr-FR')} FAQ
              </span>
            )}
          </div>
        </div>

        {/* Liste centrale : défile indépendamment des éléments fixes du haut et du bas */}
        <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', padding: '0 8px' }}>
          {isLoading ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4, padding: '8px 6px' }}>
              {[1,2,3,4,5].map(i => (
                <div key={i} style={{ height: 36, borderRadius: 6, background: 'var(--bg-tertiary)', animation: 'pulse 1.5s ease infinite', animationDelay: `${i*100}ms` }} />
              ))}
            </div>
          ) : history && history.length > 0 ? (
            history.map(item => (
              <button key={item.id} onClick={() => { onSelect(item.id); onClose(); }} style={{
                width: '100%', margin: '2px 0', padding: '8px 10px', borderRadius: 6,
                textAlign: 'left', fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
                background: 'transparent', transition: 'background var(--t-fast)',
                display: 'flex', alignItems: 'center', gap: 8,
              }}
              onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
              onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
              >
                <Svg size={14}>{stroke('M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z', 1.5)}</Svg>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{item.title || 'Sans titre'}</span>
              </button>
            ))
          ) : (
            <p style={{ padding: '32px 12px', textAlign: 'center', color: 'var(--text-tertiary)', fontSize: 'var(--fs-sm)' }}>Aucune conversation</p>
          )}
        </div>

        <div style={{ padding: '12px 14px', paddingBottom: 'calc(12px + var(--safe-bottom))', flexShrink: 0, borderTop: '1px solid var(--border-light)', display: 'flex', flexDirection: 'column', gap: 4 }}>
          {onProfileClick && (
            <button onClick={() => { onProfileClick(); onClose(); }} style={{
              display: 'flex', alignItems: 'center', gap: 8, width: '100%',
              padding: '8px 10px', borderRadius: 6, fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
              background: 'transparent', transition: 'background var(--t-fast)',
            }}
            onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
            onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
            >
              <Svg size={14}>{stroke('M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 1.5)}</Svg>
              Mon profil
            </button>
          )}
          <button onClick={onToggleTheme} style={{
            display: 'flex', alignItems: 'center', gap: 8, width: '100%',
            padding: '8px 10px', borderRadius: 6, fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
            background: 'transparent', transition: 'background var(--t-fast)',
          }}
          onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
          onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
          >
            <span style={{ display: 'inline-flex', width: 14, justifyContent: 'center' }}>
              {isDark ? <IcoSun /> : <IcoMoon />}
            </span>
            {isDark ? 'Mode clair' : 'Mode sombre'}
          </button>
          <button onClick={() => { onShowAbout(); onClose(); }} style={{
            display: 'flex', alignItems: 'center', gap: 8, width: '100%',
            padding: '8px 10px', borderRadius: 6, fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
            background: 'transparent', transition: 'background var(--t-fast)',
          }}
          onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
          onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
          >
            <Svg size={14}>{stroke('M12 22c5.523 0 10-4.477 10-10S17.523 2 12 2 2 6.477 2 12s4.477 10 10 10zM12 16v-4M12 8h.01', 1.5)}</Svg>
            Aide
          </button>
        </div>
      </div>
      <div onClick={onClose} style={{ flex: 1, background: 'var(--overlay)', animation: 'fadeIn .2s ease', zIndex: 101 }} />
    </aside>
  )
}

function Welcome({ suggestions, disabled, onSelect, user }) {
  const [greeting, setGreeting] = useState('')

  useEffect(() => {
    const hour = new Date().getHours()
    const t = hour >= 5 && hour < 21 ? 'Bonjour' : 'Bonsoir'
    setGreeting(user ? `${t}, ${user.username} 👋` : `${t} 👋`)
  }, [user])

  if (!greeting) return null

  /* Les questions fréquentes sont le principal élément interactif de l'accueil */
  const faqQuestions = suggestions?.length > 0
    ? suggestions.slice(0, 4)
    : [
        "Comment m'inscrire à SUP'ONE ?",
        "Quels programmes propose SUP'ONE ?",
        'Comment contacter le secrétariat ?',
        'Quelles sont les dates des examens ?',
      ]

  return (
    <div style={{ flex: 1, animation: 'fadeIn .4s ease' }}>
      <div style={{ maxWidth: 560, margin: '0 auto', padding: 'clamp(28px, 7vh, 56px) 20px 24px' }}>
        {/* Salutation */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
          <div style={{ marginBottom: 22 }}>
            <BrandLogo size={56} />
          </div>
          <h2 style={{ fontSize: 'var(--fs-2xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {greeting}
          </h2>
          <p style={{ fontSize: 'var(--fs-lg)', fontWeight: 500, color: 'var(--text-primary)', marginTop: 8 }}>
            Comment puis-je vous aider ?
          </p>
          <p style={{ fontSize: 'var(--fs-base)', color: 'var(--text-secondary)', lineHeight: 1.6, marginTop: 6, maxWidth: 420 }}>
            Posez vos questions sur SUP'PTIC, les formations et la vie étudiante.
          </p>
        </div>

        {/* Questions fréquentes : cartes sobres, espacées, tactiles */}
        {faqQuestions.length > 0 && (
          <div style={{ marginTop: 26 }}>
            <h3 style={{
              fontSize: 'var(--fs-xs)', fontWeight: 600, color: 'var(--text-tertiary)',
              textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 10,
            }}>
              Questions fréquentes
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {faqQuestions.map((text, i) => (
                <button
                  key={text} type="button" disabled={disabled} onClick={() => onSelect(text)}
                  style={{
                    display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10,
                    minHeight: 48, padding: '0 14px', textAlign: 'left',
                    background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
                    borderRadius: 'var(--r-md)', color: 'var(--text-primary)',
                    fontSize: 'var(--fs-sm)', opacity: disabled ? 0.5 : 1,
                    cursor: disabled ? 'not-allowed' : 'pointer',
                    transition: 'background var(--t-fast), border-color var(--t-fast)',
                    animation: `slideUp .35s ease ${i * 60}ms backwards`,
                  }}
                  onMouseEnter={e => { if (!disabled) { e.currentTarget.style.background = 'var(--bg-hover)'; e.currentTarget.style.borderColor = 'var(--accent-border)'; e.currentTarget.style.color = 'var(--accent)' } }}
                  onMouseLeave={e => { e.currentTarget.style.background = 'var(--bg-secondary)'; e.currentTarget.style.borderColor = 'var(--border-light)'; e.currentTarget.style.color = 'var(--text-primary)' }}
                >
                  <span style={{ flex: 1 }}>{text}</span>
                  <span style={{ color: 'var(--text-tertiary)', flexShrink: 0 }}><IcoChevRight /></span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function TypingDots({ label }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--text-secondary)', fontSize: 'var(--fs-sm)' }}>
      <span style={{ display: 'flex', gap: 4 }}>
        {[0, 1, 2].map(i => (
          <span key={i} style={{
            width: 6, height: 6, borderRadius: '50%', display: 'inline-block',
            background: 'var(--text-tertiary)',
            animation: `bounce 1.2s ${i * 0.15}s ease-in-out infinite`,
          }} />
        ))}
      </span>
      <span>{label || 'Réflexion…'}</span>
    </div>
  )
}

function FeedbackBar({ faqId, userQuestion, score, onSubmitFeedback, onToast }) {
  const [vote, setVote] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [comment, setComment] = useState('')

  if (!userQuestion) return null

  const send = async (type, extra = '') => {
    if (submitting || vote) return
    setSubmitting(true)
    try {
      await onSubmitFeedback({ faqId, feedbackType: type, question: userQuestion, score, comment: extra })
      setVote(type)
      onToast?.(type === 'positif' ? 'Merci !' : 'Merci, votre retour nous aide à améliorer.')
      setShowForm(false)
    } catch {
      onToast?.("Impossible d'envoyer le feedback")
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 4, flexWrap: 'wrap' }}>
      {[
        { type: 'positif', Icon: IcoThumbUp, label: 'Utile' },
        { type: 'negatif', Icon: IcoThumbDown, label: 'Pas utile' },
      ].map(({ type, Icon, label }) => (
        <FbBtn key={type} active={vote === type} onClick={() => {
          if (type === 'negatif' && !vote) { setShowForm(true); return }
          send(type)
        }} disabled={submitting || !!vote} label={label}>
          <Icon /> {label}
        </FbBtn>
      ))}
      {showForm && !vote && (
        <div style={{
          width: '100%', marginTop: 8, padding: '12px',
          background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
          borderRadius: 8, animation: 'slideUp .2s ease',
        }}>
          <textarea
            value={comment} onChange={e => setComment(e.target.value)}
            placeholder="Dites-nous ce qui pourrait être amélioré…" rows={2} maxLength={500}
            style={{
              width: '100%', padding: '8px 10px', borderRadius: 6,
              border: '1px solid var(--border)', background: 'var(--bg-input)',
              color: 'var(--text-primary)', fontSize: 16, resize: 'none',
              outline: 'none', fontFamily: 'inherit',
            }}
          />
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 6, marginTop: 8 }}>
            <button onClick={() => setShowForm(false)} style={{ fontSize: 'var(--fs-xs)', color: 'var(--text-secondary)', padding: '8px 12px', borderRadius: 6 }}>Annuler</button>
            <button onClick={() => send('negatif', comment.trim())} disabled={submitting} style={{ fontSize: 'var(--fs-xs)', fontWeight: 600, color: 'var(--on-accent)', background: 'var(--accent)', padding: '8px 14px', borderRadius: 6 }}>Envoyer</button>
          </div>
        </div>
      )}
    </div>
  )
}

function FbBtn({ children, onClick, active, disabled }) {
  const [hov, setHov] = useState(false)
  return (
    <button onClick={onClick} disabled={disabled}
      onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}
      style={{
        display: 'inline-flex', alignItems: 'center', gap: 5, padding: '4px 8px', borderRadius: 6,
        fontSize: 12, color: active ? 'var(--accent)' : 'var(--text-tertiary)',
        background: active ? 'var(--accent-bg)' : hov ? 'var(--bg-tertiary)' : 'transparent',
        transition: 'background var(--t-fast), color var(--t-fast)',
        opacity: disabled && !active ? 0.4 : 1,
      }}
    >{children}</button>
  )
}

function MessageBubble({ message, onCopy, onSubmitFeedback, onToast }) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    if (!message.content) return
    try {
      await navigator.clipboard.writeText(message.content)
      setCopied(true)
      onCopy?.()
      setTimeout(() => setCopied(false), 2000)
    } catch {}
  }

  if (message.role === 'user') {
    return (
      <div style={{
        display: 'flex', justifyContent: 'flex-end', width: '100%',
        paddingLeft: isNative ? '6%' : '16%',
        animation: 'slideUp .2s ease',
      }}>
        <div style={{
          background: 'var(--user-bubble)', color: '#ffffff',
          padding: '10px 15px', borderRadius: '18px 18px 4px 18px',
          fontSize: 'var(--fs-base)', lineHeight: 1.6, maxWidth: '85%',
          boxShadow: 'var(--shadow-sm)',
        }}>
          {renderMd(message.content)}
        </div>
      </div>
    )
  }

  /* Erreur douce : visible mais sobre — la conversation reste lisible */
  if (message.status === 'error') {
    return (
      <div style={{ display: 'flex', justifyContent: 'flex-start', padding: '6px 0', animation: 'slideUp .2s ease' }}>
        <div style={{
          maxWidth: '88%',
          background: 'var(--error-bg)', border: '1px solid var(--error-border)',
          borderRadius: '4px 18px 18px 18px', padding: '12px 15px',
        }}>
          <p style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 'var(--fs-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>
            <span aria-hidden style={{ color: 'var(--error)' }}>⚠</span> Connexion impossible
          </p>
          <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', lineHeight: 1.55, marginTop: 4 }}>
            {message.content}
          </p>
          {message.userQuestion && (
            <button
              type="button"
              onClick={() => chatActionsRef.current?.sendMessage(message.userQuestion)}
              style={{
                display: 'inline-flex', alignItems: 'center', gap: 6, marginTop: 10,
                minHeight: 36, padding: '0 14px', borderRadius: 'var(--r-full)', fontSize: 'var(--fs-xs)', fontWeight: 600,
                background: 'transparent', border: '1px solid var(--error-border)', color: 'var(--error)',
                transition: 'background var(--t-fast)',
              }}
              onMouseEnter={e => e.currentTarget.style.background = 'var(--error-bg)'}
              onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
            >
              <IcoRefresh /> Réessayer
            </button>
          )}
        </div>
      </div>
    )
  }

  const loading = message.status === 'loading'
  const streaming = message.status === 'streaming'
  const done = message.status === 'done'

  return (
    <div style={{
      display: 'flex', gap: 12, alignItems: 'flex-start',
      animation: 'slideUp .2s ease', padding: '8px 0',
    }}>
      <div style={{
        width: 28, height: 28, borderRadius: '50%', flexShrink: 0, overflow: 'hidden',
        marginTop: 2, boxShadow: '0 1px 3px rgba(0,0,0,.2)',
      }}>
        <BrandLogo size={28} />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: 'var(--fs-base)', color: 'var(--text-primary)', lineHeight: 1.7 }}>
          {loading && <TypingDots label={message.statusLabel} />}
          {(streaming || done) && message.content && (
            <>
              {renderMd(message.content)}
              {streaming && (
                <span style={{
                  display: 'inline-block', width: 2, height: '1em', marginLeft: 2,
                  background: 'var(--accent)', verticalAlign: 'text-bottom',
                  animation: 'blink .8s step-end infinite',
                }} />
              )}
            </>
          )}

          {message.mode === 'low' && (
            <div style={{
              marginTop: 14, padding: '14px',
              background: 'var(--bg-secondary)', borderRadius: 8,
              border: '1px solid var(--border-light)',
              fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
              animation: 'slideUp .25s ease',
            }}>
              <p style={{ fontWeight: 600, color: 'var(--text-primary)', marginBottom: 8, fontSize: 'var(--fs-xs)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                Suggestions
              </p>
              <ul style={{ paddingLeft: 18, lineHeight: 1.8, listStyleType: 'disc' }}>
                <li>Précisez votre demande (ex : « frais de scolarité ITT »)</li>
                <li>Reformulez avec d'autres mots</li>
                <li>Contactez le secrétariat : <a href="mailto:support@e-supptic.cm" style={{ color: 'var(--accent)', textDecoration: 'none' }}>support@e-supptic.cm</a></li>
              </ul>
            </div>
          )}
        </div>

        {/* Feedback uniquement sur les réponses FAQ : l'API exige une FAQ résolvable */}
        {done && message.content && message.mode === 'faq' && (
          <FeedbackBar
            faqId={message.faqId}
            userQuestion={message.userQuestion}
            score={message.score}
            onSubmitFeedback={onSubmitFeedback}
            onToast={onToast}
          />
        )}

        {done && message.content && (
          <div style={{ display: 'flex', alignItems: 'center', marginTop: 6 }}>
            <button
              type="button" onClick={handleCopy} aria-label="Copier"
              style={{
                display: 'inline-flex', alignItems: 'center', gap: 4, padding: '4px 8px',
                borderRadius: 6, fontSize: 12,
                color: copied ? 'var(--accent)' : 'var(--text-tertiary)',
                background: copied ? 'var(--accent-bg)' : 'transparent',
                transition: 'background var(--t-fast), color var(--t-fast)',
              }}
              onMouseEnter={e => { if (!copied) e.currentTarget.style.background = 'var(--bg-tertiary)'; }}
              onMouseLeave={e => { if (!copied) e.currentTarget.style.background = 'transparent'; }}
            >
              {copied ? <><IcoCheck /> Copie</> : <><IcoCopy /> Copier</>}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

function Composer({ disabled, onSend, compact }) {
  const [value, setValue] = useState('')
  const ref = useRef(null)
  const MAX = 500

  const autoResize = useCallback(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }, [])

  const submit = useCallback(() => {
    const text = value.trim()
    if (!text || disabled) return
    haptic('light')
    onSend(text)
    setValue('')
    if (ref.current) ref.current.style.height = 'auto'
  }, [value, disabled, onSend])

  const onKey = e => {
    // Sur mobile natif, Enter insère un saut de ligne (le bouton envoie) ;
    // sur web, Enter envoie et Shift+Enter ajoute une ligne.
    if (e.key === 'Enter' && !e.shiftKey && !isNative) { e.preventDefault(); submit() }
  }

  const canSend = value.length > 0 && !disabled

  return (
    <div style={{
      flexShrink: 0, background: 'var(--bg-primary)',
      borderTop: compact ? 'none' : '1px solid var(--border-light)',
      paddingBottom: `calc(var(--safe-bottom) + var(--keyboard-offset))`,
    }}>
      <div style={{ maxWidth: 'var(--thread-max)', margin: '0 auto', padding: compact ? '8px 12px' : '12px 16px 16px' }}>
        <div style={{
          display: 'flex', alignItems: 'flex-end', gap: 8,
          background: 'var(--bg-input)', border: '1px solid var(--border)',
          borderRadius: 'var(--r-full)', padding: '5px 5px 5px 16px',
          transition: 'border-color var(--t-fast)',
        }}
        onFocusCapture={e => e.currentTarget.style.borderColor = 'var(--accent-border)'}
        onBlurCapture={e => e.currentTarget.style.borderColor = 'var(--border)'}
        >
          <textarea
            ref={ref} value={value}
            onChange={e => { setValue(e.target.value.slice(0, MAX)); autoResize() }}
            onKeyDown={onKey}
            placeholder="Envoyez un message..."
            disabled={disabled} rows={1} aria-label="Message" autoComplete="off"
            enterKeyHint={isNative ? 'enter' : 'send'}
            style={{
              flex: 1, border: 'none', background: 'transparent', color: 'var(--text-primary)',
              /* ≥ 16 px : évite le zoom automatique iOS sur la saisie */
              fontSize: 16, outline: 'none', resize: 'none', lineHeight: 1.5,
              maxHeight: 160, padding: '8px 0', fontFamily: 'inherit',
              opacity: disabled ? 0.5 : 1,
            }}
          />
          <button
            type="button" onClick={submit} disabled={!canSend} aria-label="Envoyer"
            style={{
              width: 38, height: 38, borderRadius: '50%', flexShrink: 0, marginBottom: 1,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: canSend ? 'var(--accent)' : 'var(--bg-tertiary)',
              color: canSend ? 'var(--on-accent)' : 'var(--text-tertiary)',
              transition: 'background var(--t-fast), color var(--t-fast)',
            }}
          >
            <IcoSend />
          </button>
        </div>
        <p style={{ fontSize: 11.5, color: 'var(--text-tertiary)', textAlign: 'center', marginTop: 8 }}>
          SUP'ONE peut faire des erreurs. Vérifiez les informations importantes.
        </p>
      </div>
    </div>
  )
}

function Toast({ message }) {
  return (
    <div role="status" style={{
      position: 'fixed', bottom: 88, left: '50%',
      transform: `translateX(-50%) translateY(${message ? 0 : 60}px)`,
      background: 'var(--text-primary)', color: 'var(--bg-primary)',
      padding: '9px 18px', borderRadius: 'var(--r-full)',
      fontSize: 'var(--fs-sm)', fontWeight: 500, zIndex: 100,
      boxShadow: 'var(--shadow-md)',
      opacity: message ? 1 : 0,
      transition: 'transform .3s cubic-bezier(0.16, 1, 0.3, 1), opacity .3s ease',
      pointerEvents: 'none', whiteSpace: 'nowrap',
      maxWidth: '90vw', overflow: 'hidden', textOverflow: 'ellipsis',
    }}>
      {message || '\u00A0'}
    </div>
  )
}

function ScrollFab({ visible, onClick }) {
  /* Centré dans la zone de messages (conteneur parent positionné), juste
     au-dessus de la zone de saisie : ne recouvre jamais le bouton d'envoi ni
     le champ de texte, quelle que soit la largeur d'écran. */
  return (
    <button
      type="button" onClick={onClick}
      aria-label="Descendre en bas de la conversation" title="Descendre en bas de la conversation"
      style={{
        position: 'absolute',
        left: '50%', bottom: 12,
        width: 36, height: 36, borderRadius: '50%',
        background: 'var(--bg-secondary)', border: '1px solid var(--border)',
        color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: 'var(--shadow-sm)', zIndex: 10,
        opacity: visible ? 1 : 0,
        transform: visible ? 'translate(-50%, 0)' : 'translate(-50%, 8px)',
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
      <div style={{ textAlign: 'center' }}>
        <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', fontWeight: 500 }}>Chargement...</p>
      </div>
    </div>
  )
}

/* AuthPage vit dans ./components/AuthPage.jsx (même design system). */

function InstallBanner({ onInstall, onDismiss }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 12,
      margin: '10px auto 0', padding: '10px 12px 10px 14px',
      maxWidth: 'var(--thread-max)', width: 'calc(100% - 32px)',
      background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
      borderRadius: 'var(--r-md)', animation: 'slideDown .25s ease',
    }}>
      <div style={{ width: 36, height: 36, borderRadius: '50%', overflow: 'hidden', flexShrink: 0 }}>
        <BrandLogo size={36} />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 'var(--fs-sm)', fontWeight: 600 }}>Installer SUP'ONE AI</p>
        <p style={{ fontSize: 'var(--fs-xs)', color: 'var(--text-secondary)', marginTop: 1 }}>Accès rapide depuis l'écran d'accueil</p>
      </div>
      <button onClick={onInstall} style={{ minHeight: 34, padding: '0 14px', background: 'var(--accent)', color: 'var(--on-accent)', borderRadius: 'var(--r-full)', fontSize: 'var(--fs-xs)', fontWeight: 600, flexShrink: 0 }}>Installer</button>
      <button onClick={onDismiss} aria-label="Fermer" style={{ color: 'var(--text-tertiary)', padding: 6, fontSize: 16, lineHeight: 1 }}>&times;</button>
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
      borderRadius: 'var(--r-md)', animation: 'slideDown .25s ease',
    }}>
      <span style={{ color: 'var(--error)', flexShrink: 0 }}><IcoWifiOff /></span>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 'var(--fs-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>Connexion impossible</p>
        <p style={{ fontSize: 'var(--fs-xs)', color: 'var(--text-secondary)', marginTop: 1 }}>Vérifiez votre connexion internet puis réessayez</p>
      </div>
      <button onClick={onRetry} disabled={retrying} style={{
        minHeight: 36, padding: '0 14px', borderRadius: 'var(--r-full)', flexShrink: 0,
        background: 'transparent', border: '1px solid var(--error-border)',
        color: 'var(--error)', fontSize: 'var(--fs-xs)', fontWeight: 600,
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
      padding: '7px 16px', textAlign: 'center', fontSize: 'var(--fs-xs)', fontWeight: 500,
      color: 'var(--warning)', background: 'var(--warning-bg)',
      borderBottom: '1px solid var(--warning-border)',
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
      background: 'var(--overlay)', animation: 'fadeIn .2s ease',
    }}>
      <div style={{
        width: '100%', maxWidth: 440, padding: 28, borderRadius: 'var(--r-lg)',
        background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
        boxShadow: 'var(--shadow-md)', position: 'relative',
        animation: 'slideUp .25s cubic-bezier(0.16, 1, 0.3, 1)',
      }}>
        <button onClick={onClose} style={{
          position: 'absolute', top: 12, right: 12,
          width: 28, height: 28, borderRadius: 6,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--text-tertiary)', background: 'transparent',
        }}
        onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
        onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
        >
          <Svg size={14}>{stroke('M18 6L6 18M6 6l12 12', 1.5)}</Svg>
        </button>
        <div style={{ textAlign: 'center', marginBottom: 20 }}>
          <div style={{
            width: 40, height: 40, borderRadius: '50%', marginBottom: 14, overflow: 'hidden',
            display: 'inline-block', boxShadow: 'var(--shadow-sm)',
          }}>
            <BrandLogo size={40} />
          </div>
          <h2 style={{ fontSize: 'var(--fs-lg)', fontWeight: 700 }}>SUP'ONE AI</h2>
        </div>
        <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: 12 }}>
          Assistant virtuel intelligent pour SUP'PTIC. Développé par l'équipe SUP'ONE.
        </p>
        <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: 12 }}>
          {renderMd("**Version :** 2.0")}
        </p>
        <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
          Plus d'infos : <a href="https://e-supptic.cm/" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent)', textDecoration: 'none' }}>e-supptic.cm</a>
        </p>
      </div>
    </div>
  )
}

function ProfileModal({ open, onClose, user, onLogout, onSave }) {
  const [editing, setEditing] = useState(false)
  const [username, setUsername] = useState(user?.username ?? '')
  const [email, setEmail] = useState(user?.email ?? '')

  useEffect(() => {
    if (user) { setUsername(user.username); setEmail(user.email); setEditing(false) }
  }, [user, open])

  if (!open || !user) return null

  const save = () => {
    const updated = { ...user, username: username.trim() || user.username, email: email.trim() || user.email }
    try { localStorage.setItem('supone-user', JSON.stringify(updated)) } catch {}
    onSave?.(updated)
    onClose()
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 200, display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'var(--overlay)', animation: 'fadeIn .2s ease',
    }}>
      <div style={{
        width: '100%', maxWidth: 360, padding: 28, borderRadius: 'var(--r-lg)',
        background: 'var(--bg-secondary)', border: '1px solid var(--border-light)',
        position: 'relative', animation: 'slideUp .25s cubic-bezier(0.16, 1, 0.3, 1)', textAlign: 'center',
      }}>
        <button onClick={onClose} style={{
          position: 'absolute', top: 12, right: 12,
          width: 28, height: 28, borderRadius: 6,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--text-tertiary)',
        }}
        onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
        onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
        >
          <Svg size={14}>{stroke('M18 6L6 18M6 6l12 12', 1.5)}</Svg>
        </button>
        <div style={{
          width: 64, height: 64, borderRadius: '50%',
          background: 'var(--accent-bg)', border: '1px solid var(--accent-border)',
          color: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 24, fontWeight: 600, margin: '0 auto 16px',
        }}>
          {username.charAt(0).toUpperCase()}
        </div>
        {!editing ? (
          <>
            <h2 style={{ fontSize: 'var(--fs-lg)', fontWeight: 600 }}>{user.username}</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--fs-sm)', marginTop: 4, marginBottom: 20, overflowWrap: 'break-word' }}>{user.email}</p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <button onClick={() => setEditing(true)} style={{ minHeight: 42, borderRadius: 'var(--r-sm)', background: 'var(--bg-tertiary)', border: '1px solid var(--border-light)', fontWeight: 500, fontSize: 'var(--fs-sm)', color: 'var(--text-primary)' }}>Modifier le profil</button>
              <button onClick={() => { onLogout(); onClose(); }} style={{ minHeight: 42, borderRadius: 'var(--r-sm)', background: 'var(--error-bg)', color: 'var(--error)', fontWeight: 500, fontSize: 'var(--fs-sm)' }}>Déconnexion</button>
            </div>
          </>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <input value={username} onChange={e => setUsername(e.target.value)} placeholder="Nom" aria-label="Nom" style={{ minHeight: 42, padding: '9px 12px', borderRadius: 'var(--r-sm)', border: '1px solid var(--border)', background: 'var(--bg-input)', color: 'var(--text-primary)', fontSize: 16 }} />
            <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Email" aria-label="Email" type="email" style={{ minHeight: 42, padding: '9px 12px', borderRadius: 'var(--r-sm)', border: '1px solid var(--border)', background: 'var(--bg-input)', color: 'var(--text-primary)', fontSize: 16 }} />
            <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end', marginTop: 4 }}>
              <button onClick={() => setEditing(false)} style={{ minHeight: 38, padding: '0 14px', borderRadius: 'var(--r-sm)', fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)' }}>Annuler</button>
              <button onClick={save} style={{ minHeight: 38, padding: '0 16px', borderRadius: 'var(--r-sm)', background: 'var(--accent)', color: 'var(--on-accent)', fontSize: 'var(--fs-sm)', fontWeight: 600 }}>Enregistrer</button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default function App() {
  const chat = useChat()
  const pwa = usePwaInstall()
  const { isDark, toggleTheme } = useTheme()
  const [showScrollFab, setShowScrollFab] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [user, setUser] = useState(null)
  const [authView, setAuthView] = useState(null)
  const [authError, setAuthError] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [showAbout, setShowAbout] = useState(false)
  const [showProfile, setShowProfile] = useState(false)
  const [isAuthenticating, setIsAuthenticating] = useState(false)
  /* Vrai une fois le token stocké validé (évite d'afficher l'écran de
     connexion à un utilisateur déjà connecté, sans clignotement). */
  const [authChecked, setAuthChecked] = useState(false)
  /* Page de transition (neurones 3D) : visible à chaque ouverture */
  const [splashDone, setSplashDone] = useState(false)
  const handleSplashDone = useCallback(() => setSplashDone(true), [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      // Validation réelle du token stocké auprès du backend (/api/auth/me/)
      try {
        const validUser = await validateStoredAuth()
        if (cancelled) return
        if (validUser) {
          setUser(validUser)
          chat.refreshHistory()
        }
      } finally {
        if (!cancelled) setAuthChecked(true)
      }
    })()
    return () => { cancelled = true }
  }, [])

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
    setAuthView('login')
    setAuthError(null)
    setSidebarOpen(false)
    chat.resetChat()
  }

  const handleRefresh = useCallback(async () => {
    setRefreshing(true)
    await chat.refreshHealth()
    setRefreshing(false)
    if (chat.online) chat.showToastMsg('Connexion restaurée')
  }, [chat])

  /* Bouton « descendre » (esprit ChatGPT) : visible uniquement quand
     l'utilisateur est remonté d'au moins 150 px dans la conversation et
     masqué dès qu'il est proche du bas. Ne recouvre jamais le bouton
     d'envoi : il vit dans le conteneur des messages, au-dessus de la saisie. */
  const handleScroll = () => {
    chat.onListScroll()
    setShowScrollFab(shouldShowScrollFab(chat.listRef.current, chat.userScrolledRef.current))
  }

  // Les nouveaux messages qui arrivent pendant que l'utilisateur consulte
  // l'historique allongent le fil : recalcul différé (setTimeout) pour ne pas
  // appeler setState de façon synchrone dans un effet.
  useEffect(() => {
    const id = setTimeout(
      () => setShowScrollFab(shouldShowScrollFab(chat.listRef.current, chat.userScrolledRef.current)),
      0
    )
    return () => clearTimeout(id)
  }, [chat])

  // Changements de taille : fenêtre, clavier virtuel (visualViewport) et
  // redimensionnement de la zone de saisie (ResizeObserver sur le fil).
  useEffect(() => {
    const sync = () => setShowScrollFab(shouldShowScrollFab(chat.listRef.current, chat.userScrolledRef.current))
    window.addEventListener('resize', sync)
    window.visualViewport?.addEventListener('resize', sync)
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(sync) : null
    if (ro && chat.listRef.current) ro.observe(chat.listRef.current)
    return () => {
      window.removeEventListener('resize', sync)
      window.visualViewport?.removeEventListener('resize', sync)
      ro?.disconnect()
    }
  }, [chat])

  const handleInstall = async () => {
    const ok = await pwa.install()
    if (ok) chat.showToastMsg('Installée !')
  }

  const theme = isDark ? 'dark' : 'light'

  /* Pipeline courant : pilule discrète dans le header, masquée sur petits écrans */
  const SUBTLE_STATUS = {
    'Pipeline IA actif': { text: 'IA avancée', tone: 'accent' },
    'FAQ intelligente': { text: 'FAQ intelligente', tone: 'neutral' },
    'Indexation requise': { text: 'Indexation…', tone: 'warning' },
    'Base vide': { text: 'Base vide', tone: 'warning' },
    'Hors ligne': null,
  }
  const subtle = SUBTLE_STATUS[chat.pipelineLabel]
  const subtleIcons = chat.serverStatus !== 'offline' && subtle
    ? <SubtlePill text={subtle.text} tone={subtle.tone} />
    : null

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: GLOBAL_STYLE + KEYFRAMES }} />
      <div data-theme={theme} style={{
        width: '100%', height: '100vh', height: '100dvh',
        display: 'flex', flexDirection: 'column',
        background: 'var(--bg-primary)', overflow: 'hidden',
      }}>
        <Sidebar
          open={sidebarOpen} onClose={() => setSidebarOpen(false)}
          history={isAuthenticating ? null : (chat.history || [])}
          onSelect={chat.loadThread}
          onShowAbout={() => setShowAbout(true)}
          onProfileClick={() => setShowProfile(true)}
          onNewChat={chat.resetChat}
          serverStatus={chat.serverStatus}
          faqCount={chat.healthInfo?.faq_count}
          isDark={isDark}
          onToggleTheme={toggleTheme}
        />

        {pwa.showBanner && <InstallBanner onInstall={handleInstall} onDismiss={pwa.dismiss} />}
        {!splashDone && <NeuralSplash onDone={handleSplashDone} />}
        {chat.serverStatus === 'offline' && <OfflineBanner onRetry={handleRefresh} retrying={refreshing} />}
        {chat.serverStatus === 'degraded' && <DegradedBanner />}

        <Header
          onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
          user={user}
          onAuthClick={() => setAuthView('login')}
          onLogout={handleLogout}
          onNewChat={chat.resetChat}
          subtleIcons={subtleIcons}
        />

        {!authChecked ? (
          <LoadingScreen />
        ) : !user ? (
          /* Écran d'entrée : connexion d'abord, inscription si besoin */
          <AuthPage
            mode={authView === 'signup' ? 'signup' : 'login'}
            submitting={isAuthenticating}
            serverError={authError}
            onSwitch={() => { setAuthError(null); setAuthView(authView === 'signup' ? 'login' : 'signup') }}
            onLogin={handleLogin}
          />
        ) : (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0, animation: 'fadeIn .3s ease', position: 'relative' }}>
            {/* Fil de discussion : le conteneur porte la largeur du fil et sert
                de repère de positionnement au bouton « descendre », qui reste
                ainsi centré dans la zone de messages, au-dessus de la saisie. */}
            <div style={{
              position: 'relative', flex: 1, minHeight: 0,
              display: 'flex', flexDirection: 'column',
              width: '100%', maxWidth: isNative ? '100%' : 'var(--thread-max)',
              margin: '0 auto',
            }}>
              <main
                ref={chat.listRef}
                onScroll={handleScroll}
                onFocusCapture={e => chat.scrollToBottom()}
                aria-live="polite"
                aria-label="Conversation"
                style={{
                  flex: 1, minHeight: 0, overflowY: 'auto',
                  padding: isNative ? '12px max(10px,env(safe-area-inset-right)) 6px max(10px,env(safe-area-inset-left))' : '16px 16px 8px',
                  display: 'flex', flexDirection: 'column',
                  scrollBehavior: 'smooth',
                }}
              >
                {chat.showWelcome ? (
                  <Welcome suggestions={chat.suggestions} disabled={chat.isProcessing} onSelect={chat.sendMessage} user={user} />
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    {chat.messages.map(msg => (
                      <MessageBubble
                        key={msg.id} message={msg}
                        onCopy={() => chat.showToastMsg('Copie')}
                        onSubmitFeedback={chat.sendFeedback}
                        onToast={chat.showToastMsg}
                      />
                    ))}
                  </div>
                )}
              </main>

              <ScrollFab visible={showScrollFab} onClick={() => { chat.scrollToBottom(); setShowScrollFab(false) }} />
            </div>

            <Composer
              disabled={chat.isProcessing || chat.serverStatus === 'offline'}
              onSend={chat.sendMessage}
              compact={isNative}
            />
          </div>
        )}

        <Toast message={chat.toast} />
        <AboutModal open={showAbout} onClose={() => setShowAbout(false)} />
        <ProfileModal open={showProfile} onClose={() => setShowProfile(false)} user={user} onLogout={handleLogout} onSave={(u) => { setUser(u); chat.showToastMsg('Profil mis à jour'); }} />
      </div>
    </>
  )
}
