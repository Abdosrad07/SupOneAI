import { Capacitor } from '@capacitor/core'
import { StatusBar, Style } from '@capacitor/status-bar'

// Aligné sur le design system SUP'ONE AI (components/designTokens.js) :
// le dark n'est plus bleu nuit mais ardoise profonde ; le light est teinté.
const STATUS_COLORS = {
  dark: { bar: '#121826', style: Style.Dark },
  light: { bar: '#f2f5fa', style: Style.Light },
}

/** Barre de statut Android synchronisée avec le thème de l'app. */
export async function syncNativeStatusBar(theme) {
  if (!Capacitor.isNativePlatform()) return
  const t = theme === 'light' ? 'light' : 'dark'
  const { bar, style } = STATUS_COLORS[t]
  try {
    await StatusBar.setStyle({ style })
    await StatusBar.setBackgroundColor({ color: bar })
  } catch {
    /* plugin indisponible en web */
  }
}
