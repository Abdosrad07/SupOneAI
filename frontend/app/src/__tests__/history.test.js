/**
 * history.test.js — Scénario d'acceptation A de l'audit UI/UX :
 *
 * 1. Envoyer plusieurs messages dans une conversation → UNE SEULE entrée
 *    dans l'historique, portant le titre du premier message.
 * 2. Le titre existant reste stable quand les messages suivants arrivent.
 * 3. « Nouvelle conversation » crée bien une nouvelle entrée.
 * 4. Recharger une conversation puis envoyer un message y ajoute un message
 *    SANS créer d'entrée supplémentaire.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act, cleanup } from '@testing-library/react'
import { useChat } from '../hooks/useChat'
import { ask } from '../api/client'

vi.mock('../api/client', () => ({
  ask: vi.fn(),
  fetchHealth: vi.fn().mockResolvedValue({
    status: 'online',
    gen3: { available: false },
    phase1: 'ready',
    faq_count: 1,
  }),
  fetchHistory: vi.fn().mockResolvedValue([]),
  fetchThreadMessages: vi.fn(),
  getSuggestions: vi.fn().mockResolvedValue([]),
  deleteHistory: vi.fn(),
  submitFeedback: vi.fn(),
  resolveServerStatus: vi.fn().mockReturnValue('online'),
}))

const HISTORY_KEY = 'supone-history'
const readStore = () => JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]')

const FAQ_ANSWER = {
  mode: 'faq',
  text: "Les examens commencent le 12 mars.",
  question: 'Quand sont les prochains examens ?',
  category: 'Examens',
  score: 0.91,
  faqId: 42,
}

describe('A — Historique : une entrée par conversation, titre stable', () => {
  beforeEach(() => {
    cleanup()
    localStorage.clear()
    ask.mockReset()
    ask.mockResolvedValue(FAQ_ANSWER)
  })

  it('deux messages successifs créent une SEULE entrée dont le titre ne change pas', async () => {
    const { result } = renderHook(() => useChat())

    await act(async () => {
      await result.current.sendMessage('Quand sont les prochains examens ?')
    })
    await act(async () => {
      await result.current.sendMessage('Bonjour')
    })

    // État mémoire
    expect(result.current.history).toHaveLength(1)
    expect(result.current.history[0].title).toBe('Quand sont les prochains examens ?')

    // Persistance : une entrée, messages appendés dans la même conversation
    const stored = readStore()
    expect(stored).toHaveLength(1)
    expect(stored[0].title).toBe('Quand sont les prochains examens ?')
    expect(stored[0].messages).toHaveLength(4) // 2 questions + 2 réponses
    expect(stored[0].messages.filter((m) => m.role === 'user').map((m) => m.content)).toEqual([
      'Quand sont les prochains examens ?',
      'Bonjour',
    ])
    expect(ask).toHaveBeenCalledTimes(2)
  })

  it('« Nouvelle conversation » crée une deuxième entrée avec son propre titre', async () => {
    const { result } = renderHook(() => useChat())

    await act(async () => {
      await result.current.sendMessage('Quelles sont les filières ?')
    })
    act(() => result.current.resetChat())
    await act(async () => {
      await result.current.sendMessage('Combien coûtent les frais ?')
    })

    const stored = readStore()
    expect(stored).toHaveLength(2)
    const titles = stored.map((e) => e.title)
    expect(titles).toContain('Quelles sont les filières ?')
    expect(titles).toContain('Combien coûtent les frais ?')
    expect(result.current.history).toHaveLength(2)
  })

  it('reprendre une conversation existante n’ajoute pas d’entrée', async () => {
    const { result } = renderHook(() => useChat())

    await act(async () => {
      await result.current.sendMessage('Quelles sont les filières ?')
    })
    const convA = readStore()[0].id
    act(() => result.current.resetChat())
    await act(async () => {
      await result.current.sendMessage('Combien coûtent les frais ?')
    })

    // Rechargement de la première conversation (clic dans la sidebar)
    await act(async () => {
      await result.current.loadThread(convA)
    })
    await act(async () => {
      await result.current.sendMessage('Et en quelle année ?')
    })

    const stored = readStore()
    expect(stored).toHaveLength(2) // toujours 2 conversations, pas 3
    const entryA = stored.find((e) => e.id === convA)
    expect(entryA).toBeTruthy()
    expect(entryA.title).toBe('Quelles sont les filières ?')
    expect(entryA.messages).toHaveLength(4) // Q1 + R1 + Q3 + R3 (append)
    expect(result.current.messages.map((m) => m.content)).toContain('Et en quelle année ?')
  })
})
