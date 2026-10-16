import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'

/**
 * ModalShell — socle commun des modales (À propos, Profil, Feedback).
 *
 * Garanties :
 * - Calque plein écran : le contenu derrière est assombri et flouté (le flou
 *   s'applique UNIQUEMENT à l'arrière-plan, jamais au panneau) et devient
 *   inerte — aucun clic ni aucun élément derrière n'est atteignable.
 * - role="dialog" aria-modal, focus initial sur le premier champ éditable,
 *   piège de focus (Tab), Échap pour fermer, restauration du focus à la
 *   fermeture (retour sur le bouton déclencheur).
 * - Fermeture explicite possible : croix fournie par le contenu de chaque
 *   modale (data-modal-close) + Échap + clic sur l'arrière-plan.
 */
export default function ModalShell({ open, onClose, maxWidth = 440, labelledBy, label, panelStyle, children }) {
  const panelRef = useRef(null)
  const openerRef = useRef(null)

  // Focus initial à l'ouverture + restauration à la fermeture
  useEffect(() => {
    if (!open) return undefined
    openerRef.current = document.activeElement
    const raf = requestAnimationFrame(() => {
      const panel = panelRef.current
      if (!panel) return
      const target =
        panel.querySelector('textarea:not([disabled]), input:not([disabled])') ||
        panel.querySelector('button:not([disabled])') ||
        panel
      target?.focus?.()
    })
    return () => {
      cancelAnimationFrame(raf)
      const prev = openerRef.current
      if (prev && typeof prev.focus === 'function' && document.contains(prev)) prev.focus()
    }
  }, [open])

  // Échap + piège de focus
  useEffect(() => {
    if (!open) return undefined
    const onKey = (e) => {
      if (e.key === 'Escape') {
        e.stopPropagation()
        onClose()
        return
      }
      if (e.key !== 'Tab') return
      const panel = panelRef.current
      if (!panel) return
      const nodes = Array.from(
        panel.querySelectorAll(
          'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )
      )
      if (nodes.length === 0) return
      const first = nodes[0]
      const last = nodes[nodes.length - 1]
      const active = document.activeElement
      if (e.shiftKey && (active === first || !panel.contains(active))) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && active === last) {
        e.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKey, true)
    return () => document.removeEventListener('keydown', onKey, true)
  }, [open, onClose])

  if (!open) return null

  /* Portal vers document.body : la modale est physiquement hors de la rangée
     d'actions du message — aucun conteneur parent (transform, animation, filtre)
     ne peut altérer son positionnement `fixed`, et le DOM reste sémantiquement
     séparé du contenu qu'elle recouvre. */
  return createPortal(
    <div
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}
      style={{
        position: 'fixed', inset: 0, zIndex: 200,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: 16,
        background: 'var(--overlay)',
        backdropFilter: 'blur(4px)',
        WebkitBackdropFilter: 'blur(4px)',
        animation: 'fadeIn .2s ease',
        overscrollBehavior: 'contain',
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        aria-label={label}
        tabIndex={-1}
        onMouseDown={(e) => e.stopPropagation()}
        style={{
          width: '100%', maxWidth, padding: 28,
          borderRadius: 'var(--r-lg)',
          background: 'var(--bg-secondary)',
          border: '1px solid var(--border-light)',
          boxShadow: 'var(--shadow-md)',
          position: 'relative',
          maxHeight: '86vh', overflowY: 'auto',
          animation: 'slideUp .25s cubic-bezier(0.16, 1, 0.3, 1)',
          ...panelStyle,
        }}
      >
        {children}
      </div>
    </div>,
    document.body,
  )
}
