import { useState } from 'react'
import ModalShell from './ModalShell'
import { Svg, stroke, IcoThumbUp, IcoThumbDown } from './uiPrimitives'

/**
 * FeedbackModal — formulaire « Pas utile » rendu dans une MODALE CENTRÉE.
 *
 * Avant : le formulaire s'insérait dans la rangée d'actions du message,
 * déplaçant le bouton « Copier » et laissant le contenu derrière visible et
 * cliquable. Maintenant :
 * - le formulaire vit dans une modale au-dessus du contenu (ModalShell :
 *   arrière-plan assombri/flouté, interactions derrière bloquées, focus piégé,
 *   Échap, fermeture explicite) ;
 * - la rangée Utile → Pas utile → Copier ne bouge plus jamais ;
 * - succès → fermeture + toast ; échec → message d'erreur DANS la modale qui
 *   reste ouverte (l'utilisateur peut réessayer ou fermer explicitement).
 *
 * Deux contextes :
 * - `context` (flux message) : type figé à « negatif », question/rappel en lecture ;
 * - global (menu de compte) : type à choisir + question éditable (pré-remplie).
 */
export default function FeedbackModal({ open, onClose, context, initialQuestion, onSubmit, onVoted, onToast }) {
  const [comment, setComment] = useState('')
  // Initialisé au montage (le composant est monté à chaque ouverture)
  const [question, setQuestion] = useState(initialQuestion || '')
  const [type, setType] = useState(null)
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  // État propre à chaque ouverture : les appelants montent ce composant UNIQUEMENT
  // quand la modale est ouverte (« {open && <FeedbackModal/>} »), donc le state
  // repart de zéro à chaque ouverture sans effet de réinitialisation.
  const submit = async () => {
    if (submitting) return
    const chosen = context ? 'negatif' : type
    if (!chosen) {
      setError('Choisissez « Utile » ou « Pas utile ».')
      return
    }
    const q = (context ? context.question : question).trim()
    if (!q) {
      setError('Indiquez la question à laquelle ce retour se rapporte.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await onSubmit({
        faqId: context?.faqId ?? null,
        feedbackType: chosen,
        question: q,
        score: context?.score,
        comment: comment.trim(),
      })
      if (context) onVoted?.(chosen)
      onToast?.(chosen === 'positif' ? 'Merci !' : 'Merci, votre retour nous aide à améliorer.')
      onClose()
    } catch (e) {
      setError(e?.message || "Impossible d'envoyer le feedback. Vérifiez votre connexion puis réessayez.")
    } finally {
      setSubmitting(false)
    }
  }

  const typeBtn = (value, Icon, label) => {
    const active = type === value
    return (
      <button
        type="button"
        aria-pressed={active}
        onClick={() => { setType(value); setError(null) }}
        style={{
          display: 'inline-flex', alignItems: 'center', gap: 6,
          minHeight: 38, padding: '0 14px', borderRadius: 'var(--r-full)',
          fontSize: 'var(--fs-sm)', fontWeight: 600,
          border: `1px solid ${active ? 'var(--accent-border)' : 'var(--border)'}`,
          background: active ? 'var(--accent-bg)' : 'transparent',
          color: active ? 'var(--accent)' : 'var(--text-secondary)',
          transition: 'background var(--t-fast), color var(--t-fast), border-color var(--t-fast)',
        }}
      >
        <Icon /> {label}
      </button>
    )
  }

  return (
    <ModalShell open={open} onClose={onClose} maxWidth={460} labelledBy="feedback-title">
      <button
        type="button" data-modal-close aria-label="Fermer" onClick={onClose}
        style={{
          position: 'absolute', top: 12, right: 12,
          width: 28, height: 28, borderRadius: 6,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--text-tertiary)', background: 'transparent',
        }}
        onMouseEnter={e => { e.currentTarget.style.background = 'var(--bg-hover)' }}
        onMouseLeave={e => { e.currentTarget.style.background = 'transparent' }}
      >
        <Svg size={14}>{stroke('M18 6L6 18M6 6l12 12', 1.5)}</Svg>
      </button>

      <h2 id="feedback-title" style={{ fontSize: 'var(--fs-lg)', fontWeight: 700, paddingRight: 30 }}>
        Votre retour
      </h2>
      <p style={{ fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)', marginTop: 6, lineHeight: 1.55 }}>
        Votre aide améliore les réponses de SUP'ONE pour tous les étudiants.
      </p>

      {context ? (
        <p style={{
          fontSize: 'var(--fs-xs)', color: 'var(--text-tertiary)', marginTop: 14,
          padding: '8px 10px', borderRadius: 'var(--r-sm)',
          background: 'var(--bg-primary)', border: '1px solid var(--border-light)',
          overflowWrap: 'break-word',
        }}>
          Question : {context.question}
        </p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 16 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {typeBtn('positif', IcoThumbUp, 'Utile')}
            {typeBtn('negatif', IcoThumbDown, 'Pas utile')}
          </div>
          <input
            value={question}
            onChange={e => { setQuestion(e.target.value); setError(null) }}
            placeholder="Question concernée (ex : Quelles sont les filières ?)"
            aria-label="Question concernée"
            maxLength={300}
            style={{
              width: '100%', minHeight: 42, padding: '9px 12px',
              borderRadius: 'var(--r-sm)', border: '1px solid var(--border)',
              background: 'var(--bg-input)', color: 'var(--text-primary)',
              fontSize: 16, outline: 'none',
            }}
          />
        </div>
      )}

      <textarea
        value={comment}
        onChange={e => { setComment(e.target.value); setError(null) }}
        placeholder="Dites-nous ce qui pourrait être amélioré… (optionnel)"
        rows={3} maxLength={500}
        aria-label="Commentaire"
        style={{
          width: '100%', marginTop: 12, padding: '10px 12px',
          borderRadius: 'var(--r-sm)', border: '1px solid var(--border)',
          background: 'var(--bg-input)', color: 'var(--text-primary)',
          fontSize: 16, resize: 'none', outline: 'none',
          fontFamily: 'inherit', lineHeight: 1.5, display: 'block',
        }}
      />

      {error && (
        <p role="alert" style={{
          marginTop: 10, padding: '8px 10px', borderRadius: 'var(--r-sm)',
          background: 'var(--error-bg)', border: '1px solid var(--error-border)',
          fontSize: 'var(--fs-xs)', color: 'var(--error)', lineHeight: 1.5,
        }}>
          {error}
        </p>
      )}

      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 16 }}>
        <button
          type="button" onClick={onClose} disabled={submitting}
          style={{
            minHeight: 38, padding: '0 14px', borderRadius: 'var(--r-sm)',
            fontSize: 'var(--fs-sm)', color: 'var(--text-secondary)',
            opacity: submitting ? 0.5 : 1,
          }}
        >
          Annuler
        </button>
        <button
          type="button" onClick={submit} disabled={submitting}
          style={{
            minHeight: 38, padding: '0 16px', borderRadius: 'var(--r-sm)',
            fontSize: 'var(--fs-sm)', fontWeight: 600,
            background: submitting ? 'var(--bg-tertiary)' : 'var(--accent)',
            color: submitting ? 'var(--text-tertiary)' : 'var(--on-accent)',
            transition: 'background var(--t-fast)',
          }}
        >
          {submitting ? 'Envoi…' : 'Envoyer'}
        </button>
      </div>
    </ModalShell>
  )
}
