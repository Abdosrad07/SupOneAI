/**
 * Tests de la compensation clavier — reproduisent les scénarios Android :
 *  - layout déjà redimensionné (adjustResize / resizes-content) : offset 0,
 *    sinon double compensation → composer plaqué sous le header + vide blanc
 *    sous le composer + discussion masquée (bug du screenshot v1.3.1) ;
 *  - clavier qui recouvre sans redimensionner : offset = hauteur du clavier ;
 *  - fermeture animée puis réouverture rapide : la référence ne descend pas.
 */
import { describe, it, expect } from 'vitest'
import { calculKeyboardOffset } from '../hooks/useNativeKeyboard'

const base = {
  closedLayout: 800, // hauteur écran, clavier fermé
  lastWidth: 390,
  layout: 800,
  visible: 800,
  width: 390,
  kbHeight: 0,
  native: true,
}

describe('calculKeyboardOffset', () => {
  it('clavier fermé : offset 0', () => {
    const r = calculKeyboardOffset(base)
    expect(r.off).toBe(0)
    expect(r.closedLayout).toBe(800)
  })

  it('natif, layout DÉJÀ redimensionné (adjustResize) : AUCUNE compensation', () => {
    // Le screenshot v1.3.1 : layout réduit à 500 ET offset 300 → composer
    // plaqué sous le header, discussion effacée, vide blanc en dessous.
    const r = calculKeyboardOffset({
      ...base, layout: 500, visible: 500, kbHeight: 300,
    })
    expect(r.off).toBe(0)
  })

  it('natif, clavier en overlay (layout non réduit) : offset = hauteur clavier', () => {
    const r = calculKeyboardOffset({
      ...base, visible: 500, kbHeight: 300,
    })
    expect(r.off).toBe(300)
  })

  it('natif, overlay sans visualViewport exploitable : offset = hauteur clavier', () => {
    const r = calculKeyboardOffset({
      ...base, kbHeight: 300, // visible reste == layout
    })
    expect(r.off).toBe(300)
  })

  it('fermeture animée (layout encore réduit, clavier déjà caché) : offset 0, référence conservée', () => {
    const r = calculKeyboardOffset({
      ...base, layout: 500, visible: 500, kbHeight: 0,
    })
    expect(r.off).toBe(0)
    // La référence ne descend JAMAIS : c'est ce qui provoquait le bug au
    // clavier suivant (référence périmée → compensation appliquée à tort).
    expect(r.closedLayout).toBe(800)
  })

  it('réouverture rapide après fermeture non stabilisée : pas de double compensation', () => {
    // closedLayout a été maintenu à 800 par l'état précédent.
    const r = calculKeyboardOffset({
      ...base, closedLayout: 800, layout: 500, visible: 500, kbHeight: 300,
    })
    expect(r.off).toBe(0)
  })

  it('PWA (non natif) : seuls comptent layout vs zone visible', () => {
    expect(calculKeyboardOffset({ ...base, native: false }).off).toBe(0)
    expect(calculKeyboardOffset({ ...base, native: false, visible: 650 }).off).toBe(150)
  })

  it('rotation clavier fermé : re-base de la référence (même si plus courte)', () => {
    const r = calculKeyboardOffset({
      ...base, width: 844, layout: 390, visible: 390,
    })
    expect(r.closedLayout).toBe(390)
    expect(r.lastWidth).toBe(844)
  })

  it('rotation clavier ouvert : référence = layout + hauteur clavier', () => {
    const r = calculKeyboardOffset({
      ...base, width: 844, layout: 120, visible: 120, kbHeight: 300,
    })
    expect(r.closedLayout).toBe(420)
  })
})
