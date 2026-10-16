/**
 * ui.test.jsx — Scénarios UI/UX de la mission d'audit :
 *  1. menu de compte (Profil / Feedback / Déconnexion) sans déconnexion accidentelle
 *  2. déconnexion uniquement après confirmation explicite
 *  3. absence du bouton « Nouvelle conversation » dans l'en-tête (gardé en sidebar)
 *  4. rangée d'actions Utile → Pas utile → Copier, stable à l'ouverture du formulaire
 *  5. formulaire de feedback en modale centrée (fond flouté, fermeture propre)
 *  6. suppression de l'élément « Mon profil » redondant en bas de sidebar
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react'
import App from '../App'
import { apiLogout } from '../api/client'

// Partagés entre le mock de useChat et les assertions (hoistés avant vi.mock)
const { resetChat, sendFeedback, makeChat } = vi.hoisted(() => {
  const resetChat = vi.fn()
  const sendFeedback = vi.fn()
  const makeChat = () => ({
    messages: [
      { id: 'm1', role: 'user', content: 'Quand sont les prochains examens ?' },
      {
        id: 'm2', role: 'assistant', status: 'done', mode: 'faq',
        content: 'Les examens commencent le 3 mars.',
        faqId: 42, score: 0.91,
        userQuestion: 'Quand sont les prochains examens ?',
      },
    ],
    suggestions: [],
    isProcessing: false,
    online: true,
    serverStatus: 'online',
    gen3Available: true,
    pipelineLabel: 'Pipeline IA actif',
    healthInfo: { faq_count: 100 },
    toast: '',
    showWelcome: false,
    history: [{ id: 'thread-1', title: 'Quand sont les prochains examens ?' }],
    refreshHistory: () => {},
    loadThread: () => {},
    clearHistory: () => {},
    listRef: { current: null },
    sendMessage: () => {},
    resetChat,
    refreshHealth: () => {},
    sendFeedback,
    onListScroll: () => {},
    scrollToBottom: () => {},
    userScrolledRef: { current: false },
    showToastMsg: () => {},
    lastUserQuestion: () => {},
  })
  return { resetChat, sendFeedback, makeChat }
})

vi.mock('../hooks/useChat', () => ({
  useChat: () => makeChat(),
  chatActionsRef: { current: null },
}))
vi.mock('../api/client', () => ({
  validateStoredAuth: vi.fn(async () => ({ username: 'etudiant', email: 'etudiant@supone.cm' })),
  apiLogin: vi.fn(),
  apiRegister: vi.fn(),
  apiLogout: vi.fn(),
}))

vi.mock('../hooks/useTheme', () => ({
  useTheme: () => ({ theme: 'dark', toggleTheme: vi.fn(), isDark: true }),
}))

vi.mock('../hooks/usePwaInstall', () => ({
  usePwaInstall: () => ({ canInstall: false, showBanner: false, install: vi.fn(), dismiss: vi.fn() }),
}))

vi.mock('../hooks/useNativeKeyboard', () => ({ useNativeKeyboard: vi.fn() }))

beforeEach(() => {
  vi.clearAllMocks()
  sendFeedback.mockResolvedValue({ ok: true })
})

async function renderApp() {
  const utils = render(<App />)
  // attendre la validation du token (authChecked) pour afficher l'interface connectée
  await screen.findByRole('button', { name: 'Mon compte' })
  return utils
}

describe('Menu de compte (Profil / Feedback / Déconnexion)', () => {
  it('ouvre le menu sans jamais déconnecter', async () => {
    await renderApp()

    fireEvent.click(screen.getByRole('button', { name: 'Mon compte' }))

    const menu = screen.getByRole('menu', { name: 'Menu du compte' })
    expect(within(menu).getByRole('menuitem', { name: /Profil/ })).toBeTruthy()
    expect(within(menu).getByRole('menuitem', { name: /Feedback/ })).toBeTruthy()
    expect(within(menu).getByRole('menuitem', { name: /Déconnexion/ })).toBeTruthy()

    // Ouvrir le menu ne déclenche AUCUNE déconnexion
    expect(apiLogout).not.toHaveBeenCalled()
  })

  it('« Feedback » ouvre la modale de feedback globale', async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Mon compte' }))

    fireEvent.click(screen.getByRole('menuitem', { name: /Feedback/ }))

    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByText('Votre retour')).toBeTruthy()
    expect(apiLogout).not.toHaveBeenCalled()
  })

  it('dédéconnecte uniquement après confirmation explicite', async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Mon compte' }))
    fireEvent.click(screen.getByRole('menuitem', { name: /Déconnexion/ }))

    // Étape 1 : demande de confirmation, pas encore de déconnexion
    const confirm = await screen.findByRole('dialog')
    expect(within(confirm).getByText('Se déconnecter ?')).toBeTruthy()
    expect(apiLogout).not.toHaveBeenCalled()

    // Étape 2 : confirmation explicite dans la modale
    fireEvent.click(within(confirm).getByRole('button', { name: 'Déconnexion' }))
    expect(apiLogout).toHaveBeenCalledTimes(1)
  })

  it('« Annuler » ferme la confirmation sans déconnecter', async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Mon compte' }))
    fireEvent.click(screen.getByRole('menuitem', { name: /Déconnexion/ }))

    const confirm = await screen.findByRole('dialog')
    fireEvent.click(within(confirm).getByRole('button', { name: 'Annuler' }))

    expect(screen.queryByText('Se déconnecter ?')).toBeNull()
    expect(apiLogout).not.toHaveBeenCalled()
  })
})

describe('Bouton « Nouvelle conversation »', () => {
  it("n'est pas présent dans l'en-tête", async () => {
    await renderApp()
    expect(screen.queryByRole('button', { name: 'Nouvelle conversation' })).toBeNull()
  })

  it('reste accessible depuis la sidebar et démarre une nouvelle conversation', async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Menu' }))

    const btn = await screen.findByRole('button', { name: 'Nouvelle conversation' })
    fireEvent.click(btn)
    expect(resetChat).toHaveBeenCalledTimes(1)
  })
})

describe('Sidebar', () => {
  it("ne contient plus l'élément de profil redondant en bas", async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Menu' }))
    const sidebar = await screen.findByText('Discussions')
    expect(sidebar).toBeTruthy()
    expect(screen.queryByText('Mon profil')).toBeNull()
  })
})

describe('Actions du message : Utile → Pas utile → Copier', () => {
  const actionRow = () => {
    const copy = screen.getByRole('button', { name: 'Copier' })
    return copy.parentElement
  }

  it('place Copier immédiatement après Pas utile, dans la même rangée', async () => {
    await renderApp()
    const row = actionRow()
    const kids = Array.from(row.children).map(el => el.textContent.trim())
    expect(kids.slice(0, 3)).toEqual(['Utile', 'Pas utile', 'Copier'])
  })

  it("ouvre le formulaire en modale sans déplacer Copier", async () => {
    await renderApp()
    const rowBefore = actionRow()
    const copyBefore = screen.getByRole('button', { name: 'Copier' })

    fireEvent.click(screen.getByRole('button', { name: 'Pas utile' }))

    const dialog = await screen.findByRole('dialog')
    // modale centrée au-dessus du contenu, arrière-plan flouté (uniquement le fond)
    const backdrop = dialog.parentElement
    expect(backdrop.style.backdropFilter).toBe('blur(4px)')
    expect(dialog.getAttribute('aria-modal')).toBe('true')
    // le formulaire n'est PAS dans la rangée d'actions
    expect(rowBefore.contains(dialog)).toBe(false)
    // Copier n'a ni bougé de parent ni changé de position
    const copyAfter = screen.getByRole('button', { name: 'Copier' })
    expect(copyAfter).toBe(copyBefore)
    expect(actionRow()).toBe(rowBefore)
    const kids = Array.from(actionRow().children).map(el => el.textContent.trim())
    expect(kids.slice(0, 3)).toEqual(['Utile', 'Pas utile', 'Copier'])
  })

  it('fermeture explicite : la modale disparaît et la rangée reste intacte', async () => {
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Pas utile' }))
    const dialog = await screen.findByRole('dialog')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Annuler' }))

    expect(screen.queryByRole('dialog')).toBeNull()
    const kids = Array.from(actionRow().children).map(el => el.textContent.trim())
    expect(kids.slice(0, 3)).toEqual(['Utile', 'Pas utile', 'Copier'])
  })

  it('envoi réussi : ferme la modale et confirme le vote', async () => {
    sendFeedback.mockResolvedValueOnce({ ok: true })
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Pas utile' }))
    const dialog = await screen.findByRole('dialog')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Envoyer' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(sendFeedback).toHaveBeenCalledTimes(1)
    expect(sendFeedback.mock.calls[0][0]).toMatchObject({
      faqId: 42,
      feedbackType: 'negatif',
      question: 'Quand sont les prochains examens ?',
    })
    // le vote est enregistré : la rangée est toujours au même endroit
    const kids = Array.from(actionRow().children).map(el => el.textContent.trim())
    expect(kids.slice(0, 3)).toEqual(['Utile', 'Pas utile', 'Copier'])
  })

  it("erreur d'envoi : la modale reste ouverte avec un message d'erreur", async () => {
    sendFeedback.mockRejectedValueOnce(new Error('Réseau indisponible'))
    await renderApp()
    fireEvent.click(screen.getByRole('button', { name: 'Pas utile' }))
    const dialog = await screen.findByRole('dialog')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Envoyer' }))

    const alert = await within(dialog).findByRole('alert')
    expect(alert.textContent).toContain('Réseau indisponible')
    expect(screen.getByRole('dialog')).toBeTruthy()
  })
})
