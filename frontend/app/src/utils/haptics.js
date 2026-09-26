/**
 * Retour haptique léger (Android natif via @capacitor/haptics).
 * N'est jamais bloquant : web et erreurs sont ignorés silencieusement.
 */
import { Capacitor } from '@capacitor/core'

let Haptics = null
if (Capacitor.isNativePlatform()) {
  // Import dynamique : évite de charger le plugin en web
  import('@capacitor/haptics')
    .then((m) => { Haptics = m.Haptics })
    .catch(() => {})
}

export function haptic(style = 'light') {
  if (!Haptics) return
  const styles = { light: 'LIGHT', medium: 'MEDIUM', heavy: 'HEAVY' }
  try {
    Haptics.impact({ style: styles[style] || 'LIGHT' })
  } catch {
    /* jamais bloquant */
  }
}
