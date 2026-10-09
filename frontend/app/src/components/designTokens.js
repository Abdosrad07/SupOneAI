/**
 * designTokens.js — Design system SUP'ONE AI (source unique des tokens).
 * Consommé par App.jsx via <style dangerouslySetInnerHTML>.
 * Dark : ardoise profonde → surfaces → composants (jamais de noir absolu,
 * pas de bleu électrique). Light : fond légèrement teinté, surfaces blanches.
 */

export const GLOBAL_STYLE = `
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    /* ── Typographie ── */
    --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    --fs-xs: 12px;
    --fs-sm: 13px;
    --fs-base: 15px;
    --fs-lg: 16px;
    --fs-xl: 20px;
    --fs-2xl: 26px;

    /* ── Structure ── */
    --thread-max: 768px;
    --sidebar-w: 280px;
    --safe-top: env(safe-area-inset-top, 0px);
    --safe-bottom: env(safe-area-inset-bottom, 0px);
    --keyboard-offset: 0px;

    /* ── Rayons ── */
    --r-sm: 8px;
    --r-md: 14px;
    --r-lg: 20px;
    --r-full: 999px;
    --radius: 12px;

    /* ── Transitions — sobres, uniquement fonctionnelles ── */
    --t-fast: 140ms ease;
    --t-base: 240ms ease;
  }

  /* ── Dark : ardoise profonde → surfaces → composants. Pas de noir absolu,
        pas de bleu électrique : bleu institutionnel adouci pour les actions. ── */
  :root, [data-theme="dark"] {
    --bg-primary: #121826;
    --bg-secondary: #1a2233;
    --bg-tertiary: #242e44;
    --bg-hover: #2b3650;
    --bg-active: #333e5c;
    --bg-input: #1d2536;

    --border: #333d52;
    --border-light: #27304a;

    --text-primary: #eef1f7;
    --text-secondary: #a7b3c9;
    --text-tertiary: #72809c;
    --text-placeholder: #5c6a88;

    --accent: #5680d0;
    --accent-strong: #1a3a84;
    --accent-hover: #6b93dc;
    --accent-bg: rgba(86,128,208,.14);
    --accent-border: rgba(86,128,208,.45);
    --on-accent: #ffffff;

    --error: #e07f7c;
    --error-bg: rgba(195,74,72,.13);
    --error-border: rgba(195,74,72,.38);
    --warning: #d9a558;
    --warning-bg: rgba(217,165,88,.12);
    --warning-border: rgba(217,165,88,.32);
    --success: #58a683;

    --shadow-sm: 0 1px 2px rgba(8,12,22,.35);
    --shadow-md: 0 8px 24px rgba(8,12,22,.45);
    --overlay: rgba(10,14,24,.62);
    --scrollbar: rgba(140,160,200,.18);

    --user-bubble: var(--accent-strong);
    --assistant-bubble: transparent;
    --code-bg: #0f141f;
  }

  /* ── Light : propre, respirant, fond légèrement teinté, surfaces blanches ── */
  [data-theme="light"] {
    --bg-primary: #f2f5fa;
    --bg-secondary: #ffffff;
    --bg-tertiary: #e7ecf5;
    --bg-hover: #dfe6f1;
    --bg-active: #d3ddec;
    --bg-input: #ffffff;

    --border: #c9d4e4;
    --border-light: #dde3ee;

    --text-primary: #1c2740;
    --text-secondary: #4a5b7d;
    --text-tertiary: #6f80a0;
    --text-placeholder: #94a2bd;

    --accent: #2a4a9e;
    --accent-strong: #1a3a84;
    --accent-hover: #1f3f8d;
    --accent-bg: rgba(26,58,132,.07);
    --accent-border: rgba(26,58,132,.38);
    --on-accent: #ffffff;

    --error: #b3423f;
    --error-bg: rgba(179,66,63,.08);
    --error-border: rgba(179,66,63,.32);
    --warning: #96691f;
    --warning-bg: rgba(150,105,31,.09);
    --warning-border: rgba(150,105,31,.3);
    --success: #2e7d5b;

    --shadow-sm: 0 1px 2px rgba(16,28,55,.05);
    --shadow-md: 0 8px 22px rgba(16,28,55,.1);
    --overlay: rgba(20,30,55,.38);
    --scrollbar: rgba(26,58,132,.14);

    --user-bubble: var(--accent-strong);
    --assistant-bubble: transparent;
    --code-bg: #e9edf5;
  }

  html, body, #root { width: 100%; height: 100%; height: 100dvh; }
  body {
    font-family: var(--font);
    font-size: var(--fs-base);
    background: var(--bg-primary);
    color: var(--text-primary);
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    overflow: hidden;
  }
  h1, h2, h3 { line-height: 1.25; letter-spacing: -0.015em; }
  button { cursor: pointer; border: none; background: none; font-family: inherit; color: inherit; }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  input, textarea { font-family: inherit; }
  input:focus, textarea:focus { border-color: var(--accent-border); }
  ::selection { background: var(--accent-bg); }
  input:-webkit-autofill { -webkit-text-fill-color: var(--text-primary); transition: background-color 99999s ease-in-out 0s; }

  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--scrollbar); border-radius: var(--r-full); }
  ::-webkit-scrollbar-thumb:hover { background: var(--text-tertiary); }

  /* Informations secondaires du header : masquées tant qu'il ne reste pas
     assez de place pour que le titre (≈ 90 px) soit toujours entier. */
  .header-subtle { display: none; }
  @media (min-width: 520px) { .header-subtle { display: inline-flex; } }
  /* Très petits écrans : le logo cède la place au titre (jamais rogné) */
  @media (max-width: 359px) { .header-logo { display: none; } }

  /* Sidebar : hauteur dynamique (fallback 100vh) — s'adapte à la hauteur
     réellement visible dans le navigateur, sans être masquée par la barre de
     statut, les zones système ou les commandes de navigation du téléphone. */
  .app-sidebar { height: 100vh; height: 100dvh; }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation-duration: .01ms !important; transition-duration: .01ms !important; }
  }
`

export const KEYFRAMES = `
  @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
  @keyframes slideUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
  @keyframes slideDown { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: translateY(0); } }
  @keyframes slideRight { from { opacity: 0; transform: translateX(-16px); } to { opacity: 1; transform: translateX(0); } }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .5; } }
  @keyframes blink { 50% { opacity: 0; } }
  @keyframes bounce { 0%, 80%, 100% { transform: scale(.6); opacity: .4; } 40% { transform: scale(1); opacity: 1; } }
`
