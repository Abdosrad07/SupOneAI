import { Capacitor } from '@capacitor/core'
import { Keyboard } from '@capacitor/keyboard'
import { useEffect } from 'react'

/**
 * Calcule --keyboard-offset et fait évoluer l'état de référence.
 *
 * Deux modes existent selon l'appareil :
 *  - le clavier redimensionne déjà le layout (adjustResize Android /
 *    interactive-widget=resizes-content) : 100dvh se réduit tout seul, il ne
 *    faut AUCUNE compensation, sinon le composer est poussé deux fois : la
 *    discussion disparaît et un grand vide blanc reste sous le composer
 *    (bug Android constaté sur v1.3.1) ;
 *  - le clavier recouvre la page sans la redimensionner : on pousse le composer
 *    de la hauteur du clavier via --keyboard-offset.
 *
 * `closedLayout` (hauteur du layout clavier fermé) est suivi de façon robuste :
 *  - clavier fermé → on garde la plus grande hauteur observée (une fermeture
 *    encore animée ne réhausse jamais la référence vers le bas → pas de
 *    « référence périmée » qui déclenche une compensation à tort) ;
 *  - rotation (largeur qui change) → re-base sur la hauteur courante.
 *
 * @param {{closedLayout:number, lastWidth:number, layout:number, visible:number,
 *          width:number, kbHeight:number, native:boolean}} state
 * @returns {{off:number, closedLayout:number, lastWidth:number}}
 */
export function calculKeyboardOffset(state) {
  let { closedLayout, lastWidth } = state
  const { layout, visible, width, kbHeight, native } = state

  if (width !== lastWidth) {
    // Rotation : nouvelle géométrie, on re-base la référence.
    lastWidth = width
    closedLayout = kbHeight > 0 ? layout + kbHeight : layout
  } else if (kbHeight === 0) {
    // Clavier fermé : la hauteur ne peut que grandir (fermeture animée).
    closedLayout = Math.max(closedLayout, layout)
  }

  // Le layout s'est-il déjà réduit suite au clavier ? Alors compensation 0.
  const alreadyResized = closedLayout - layout > 100

  // Décalage réel entre layout et zone visible (PWA/iOS/overlay partiel).
  let off = Math.max(0, layout - visible)
  // Natif, clavier qui recouvre la page sans la redimensionner :
  // pousse le composer de la hauteur du clavier.
  if (native && kbHeight > 0 && !alreadyResized) off = Math.max(off, kbHeight)

  return { off, closedLayout, lastWidth }
}

/**
 * Ajuste le composer quand le clavier virtuel s'ouvre (comportement ChatGPT :
 * la discussion reste visible au-dessus du composer, collé au clavier).
 */
export function useNativeKeyboard() {
  useEffect(() => {
    const root = document.documentElement
    const native = Capacitor.isNativePlatform()
    let kbHeight = 0
    // Hauteur du layout quand le clavier est fermé (référence de comparaison).
    let closedLayout = root.clientHeight
    let lastWidth = window.innerWidth

    const apply = () => {
      const layout = root.clientHeight
      const visible = window.visualViewport?.height ?? layout
      const res = calculKeyboardOffset({
        closedLayout, lastWidth, layout, visible,
        width: window.innerWidth, kbHeight, native,
      })
      closedLayout = res.closedLayout
      lastWidth = res.lastWidth
      root.style.setProperty('--keyboard-offset', `${res.off}px`)
      root.classList.toggle('keyboard-open', res.off > 0)
    }

    // Recalcule après tout changement de viewport (clavier, rotation, zoom).
    const onViewport = () => apply()
    window.visualViewport?.addEventListener('resize', onViewport)
    window.addEventListener('resize', onViewport)

    let showSub = null
    let hideSub = null
    if (native) {
      const onShow = (info) => {
        kbHeight = info?.keyboardHeight ?? 0
        // Laisser le layout se stabiliser avant de mesurer.
        requestAnimationFrame(() => {
          apply()
          setTimeout(apply, 80)
        })
      }
      const onHide = () => {
        kbHeight = 0
        apply()
        // Le layout peut encore être réduit pendant l'animation de fermeture :
        // on re-vérifie une fois stabilisé pour garder la référence correcte.
        setTimeout(apply, 150)
      }
      showSub = Keyboard.addListener('keyboardWillShow', onShow)
      hideSub = Keyboard.addListener('keyboardDidHide', onHide)
    }

    return () => {
      showSub?.then((h) => h.remove())
      hideSub?.then((h) => h.remove())
      window.visualViewport?.removeEventListener('resize', onViewport)
      window.removeEventListener('resize', onViewport)
      root.style.setProperty('--keyboard-offset', '0px')
      root.classList.remove('keyboard-open')
    }
  }, [])
}
