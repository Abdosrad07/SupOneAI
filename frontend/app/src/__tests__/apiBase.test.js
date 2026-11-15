/**
 * apiBase.test.js — Résolution de l'URL du backend
 *
 * L'APK doit pouvoir être reconnecté à un backend sans rebuild : l'URL
 * enregistrée depuis l'app est prioritaire sur l'URL compilée.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import {
  DEFAULT_API_URL,
  getApiBase,
  getStoredApiUrl,
  setStoredApiUrl,
  probeApi,
} from '../api/client'

describe('résolution de l’URL du backend', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('n’utilise aucune URL tant qu’aucun backend n’est configuré', () => {
    // Aucun VITE_API_URL dans l'environnement de test, pas de surcharge.
    expect(DEFAULT_API_URL).toBe('')
    expect(getStoredApiUrl()).toBe('')
    expect(getApiBase()).toBe('')
  })

  it('donne la priorité à l’URL enregistrée et retire le slash final', () => {
    setStoredApiUrl('https://backend.exemple.com/')

    expect(getStoredApiUrl()).toBe('https://backend.exemple.com')
    expect(getApiBase()).toBe('https://backend.exemple.com')
  })

  it('revient à la configuration compilée après réinitialisation', () => {
    setStoredApiUrl('https://temporaire.exemple.com')
    setStoredApiUrl('')

    expect(getStoredApiUrl()).toBe('')
    expect(getApiBase()).toBe('')
  })

  it('probeApi signale un backend joignable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', faq_count: 42 }),
    }))

    const result = await probeApi('https://backend.exemple.com/')

    expect(result.ok).toBe(true)
    expect(result.base).toBe('https://backend.exemple.com')
    expect(fetch).toHaveBeenCalledWith(
      'https://backend.exemple.com/api/health/',
      expect.objectContaining({ cache: 'no-store' })
    )
  })

  it('probeApi signale un backend injoignable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('network')))

    const result = await probeApi('https://backend.exemple.com')

    expect(result.ok).toBe(false)
    expect(result.error).toBe('Serveur injoignable')
  })
})
