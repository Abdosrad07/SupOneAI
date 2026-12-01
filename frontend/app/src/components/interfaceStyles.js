/**
 * interfaceStyles.js — feuille de style de l'interface SUP'ONE AI.
 * Design sobre et monochrome : surfaces discrètes, bordures fines,
 * boutons principaux à la couleur du texte, grande respiration.
 * S'appuie sur les tokens globaux de ./designTokens.js (thèmes clair/sombre).
 */
export const INTERFACE_STYLE = `
  .supone-app {
    --canvas: var(--bg-primary);
    --surface: var(--bg-secondary);
    --surface-subtle: var(--bg-tertiary);
    --line: var(--border-light);
    --line-strong: var(--border);
    --ink: var(--text-primary);
    --ink-2: var(--text-secondary);
    --ink-3: var(--text-tertiary);
    --control: var(--text-primary);
    --on-control: var(--bg-secondary);
    --app-radius: 14px;
    width: 100%; height: 100vh; height: 100dvh;
    display: flex; justify-content: center;
    background: var(--canvas); color: var(--ink);
    font-family: var(--font);
    -webkit-font-smoothing: antialiased;
  }
  .supone-app button { color: inherit; cursor: pointer; }
  .supone-app button:disabled { cursor: default; opacity: .45; }
  .supone-app button:focus-visible,
  .supone-app textarea:focus-visible,
  .supone-app input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  .sr-only {
    position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
    overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
  }
  .app-window {
    position: relative; width: 100%; height: 100%;
    display: flex; overflow: hidden; background: var(--surface);
  }
  .app-main { position: relative; flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column; }
  .screen-body { flex: 1; min-height: 0; display: flex; }

  /* ── En-tête ─────────────────────────────────────────────────────────── */
  .app-header {
    min-height: 60px; flex: none;
    display: flex; align-items: center; gap: 8px;
    padding: 0 10px; padding-top: var(--safe-top);
    background: var(--surface); border-bottom: 1px solid var(--line);
    box-sizing: content-box;
  }
  .icon-button {
    width: 36px; height: 36px; flex: none;
    display: grid; place-items: center;
    border: 0; border-radius: 10px;
    background: transparent; color: var(--ink-2);
    transition: background var(--t-fast), color var(--t-fast);
  }
  .icon-button:hover { background: var(--surface-subtle); color: var(--ink); }
  .header-title { min-width: 0; flex: 1; display: flex; flex-direction: column; }
  .header-title strong {
    overflow: hidden; font-size: 15px; font-weight: 700;
    letter-spacing: -.02em; text-overflow: ellipsis; white-space: nowrap;
  }
  .header-title span {
    overflow: hidden; margin-top: 2px; color: var(--ink-3);
    font-size: 9.5px; text-overflow: ellipsis; white-space: nowrap;
  }
  .header-actions { margin-left: auto; display: flex; align-items: center; gap: 2px; flex: none; }
  .avatar-button { padding: 2px; border: 0; border-radius: 12px; background: transparent; }
  .avatar-button:hover { background: var(--surface-subtle); }

  .avatar {
    width: 56px; height: 56px; flex: none;
    display: grid; place-items: center; overflow: hidden;
    border-radius: 18px; background: var(--surface-subtle);
    color: var(--ink); font-size: 17px; font-weight: 700;
  }
  .avatar-small { width: 31px; height: 31px; border-radius: 10px; font-size: 10px; }
  .avatar-logo { background: transparent; }

  /* ── Tiroir ──────────────────────────────────────────────────────────── */
  .drawer-scrim {
    position: absolute; inset: 0; z-index: 40;
    border: 0; background: var(--overlay);
    opacity: 0; pointer-events: none;
    transition: opacity .18s ease;
  }
  .drawer-scrim.open { opacity: 1; pointer-events: auto; }
  .app-drawer {
    position: absolute; inset: 0 auto 0 0; z-index: 45;
    width: min(330px, 88%); display: flex; flex-direction: column;
    border-right: 1px solid var(--line); background: var(--surface);
    transform: translateX(-102%); transition: transform .2s ease;
  }
  .app-drawer.open { transform: translateX(0); box-shadow: var(--shadow-md); }
  .drawer-header {
    min-height: 72px; padding: 14px 14px 14px 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    border-bottom: 1px solid var(--line);
    padding-top: calc(14px + var(--safe-top));
  }
  .drawer-brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .drawer-brand strong { display: block; font-size: 14px; font-weight: 700; }
  .drawer-brand span { display: block; margin-top: 3px; color: var(--ink-3); font-size: 10px; }

  .new-chat-button {
    margin: 16px 14px 8px; padding: 12px;
    display: flex; align-items: center; justify-content: center; gap: 8px;
    border: 1px solid var(--line-strong); border-radius: 11px;
    background: transparent; color: var(--ink);
    font-size: 11.5px; font-weight: 650;
    transition: background var(--t-fast);
  }
  .new-chat-button:hover { background: var(--surface-subtle); }

  .drawer-service {
    margin: 0 14px 12px; padding: 10px 12px;
    display: flex; align-items: center; gap: 8px;
    border: 1px solid var(--line); border-radius: 11px;
    background: var(--canvas);
    font-size: 10px; color: var(--ink-2);
  }
  .drawer-service strong { font-size: 10.5px; font-weight: 650; color: var(--ink); }
  .drawer-service small { margin-left: auto; color: var(--ink-3); font-size: 10px; }

  .drawer-history { flex: 1; min-height: 0; padding: 8px 14px 14px; overflow-y: auto; }
  .drawer-label {
    display: block; margin: 0 8px 9px;
    color: var(--ink-3); font-size: 9px; font-weight: 650;
    letter-spacing: .04em; text-transform: uppercase;
  }
  .drawer-history-list { display: grid; gap: 3px; }
  .drawer-history-item {
    width: 100%; padding: 10px;
    display: flex; align-items: center; gap: 9px;
    border: 0; border-radius: 10px; background: transparent;
    text-align: left; transition: background var(--t-fast);
  }
  .drawer-history-item:hover { background: var(--surface-subtle); }
  .drawer-history-item > span { min-width: 0; display: flex; flex: 1; flex-direction: column; }
  .drawer-history-item strong {
    overflow: hidden; font-size: 11.5px; font-weight: 550;
    text-overflow: ellipsis; white-space: nowrap;
  }
  .drawer-history-item small { margin-top: 4px; color: var(--ink-3); font-size: 9px; }
  .drawer-history-item > svg { flex: none; color: var(--ink-3); }
  .drawer-empty { margin: 14px 8px; color: var(--ink-3); font-size: 11px; line-height: 1.55; }

  .drawer-bottom { padding: 10px 14px calc(14px + var(--safe-bottom)); border-top: 1px solid var(--line); }
  .drawer-profile {
    width: 100%; padding: 9px 8px;
    display: flex; align-items: center; gap: 9px;
    border: 0; border-radius: 10px; background: transparent;
    text-align: left; transition: background var(--t-fast);
  }
  .drawer-profile:hover { background: var(--surface-subtle); }
  .drawer-profile > span:nth-child(2) { min-width: 0; display: flex; flex: 1; flex-direction: column; }
  .drawer-profile strong {
    overflow: hidden; font-size: 11.5px; font-weight: 650;
    text-overflow: ellipsis; white-space: nowrap;
  }
  .drawer-profile small { margin-top: 2px; color: var(--ink-3); font-size: 9px; }
  .drawer-profile > svg { flex: none; color: var(--ink-3); }
  .drawer-theme { margin-top: 10px; }
  .theme-options { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .theme-options button {
    padding: 9px; display: flex; align-items: center; justify-content: center; gap: 6px;
    border: 1px solid var(--line); border-radius: 9px;
    background: transparent; color: var(--ink-2); font-size: 10px;
    transition: background var(--t-fast), border-color var(--t-fast);
  }
  .theme-options button.selected { border-color: var(--line-strong); background: var(--surface-subtle); color: var(--ink); }
  .drawer-links { margin-top: 10px; display: grid; gap: 2px; }
  .drawer-link {
    width: 100%; padding: 10px 9px;
    display: flex; align-items: center; gap: 9px;
    border: 0; border-radius: 9px; background: transparent;
    color: var(--ink-2); font-size: 11px; text-align: left;
    transition: background var(--t-fast);
  }
  .drawer-link:hover { background: var(--surface-subtle); color: var(--ink); }
  .drawer-logout {
    width: 100%; margin-top: 6px; padding: 11px 9px;
    display: flex; align-items: center; gap: 9px;
    border: 0; border-radius: 9px; background: transparent;
    color: var(--error); font-size: 11px;
  }
  .drawer-logout:hover { background: var(--error-bg); }

  /* ── Conversation ────────────────────────────────────────────────────── */
  .chat-content { flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column; }
  .message-list {
    flex: 1; min-height: 0; overflow-y: auto;
    padding: 20px 16px 12px;
    scrollbar-width: thin; scrollbar-color: var(--line-strong) transparent;
  }
  .conversation-inner { width: min(760px, 100%); margin: 0 auto; }
  .chat-date { width: fit-content; margin: 0 auto 22px; color: var(--ink-3); font-size: 9px; }
  .message-row { display: flex; align-items: flex-start; gap: 9px; margin-bottom: 24px; }
  .message-row > .avatar-small { margin-top: 1px; }
  .message-block { min-width: 0; max-width: 86%; display: flex; flex-direction: column; align-items: flex-start; }
  .message-author { margin-bottom: 6px; color: var(--ink-2); font-size: 10px; font-weight: 650; }
  .message-text { color: var(--ink); font-size: 14px; line-height: 1.7; white-space: pre-line; }
  .message-text p + p { margin-top: 4px; }
  .user-row { justify-content: flex-end; }
  .user-row .message-block { align-items: flex-end; }
  .user-bubble {
    padding: 12px 15px; border-radius: 17px;
    background: var(--surface-subtle); color: var(--ink);
    font-size: 13px; line-height: 1.6; white-space: pre-line;
  }
  .message-time { margin-top: 7px; color: var(--ink-3); font-size: 8.5px; }

  .feedback-area { width: 100%; margin-top: 7px; }
  .message-actions { display: flex; gap: 2px; }
  .message-actions button {
    width: 29px; height: 29px; display: grid; place-items: center;
    border: 0; border-radius: 8px; background: transparent;
    color: var(--ink-3); transition: background var(--t-fast), color var(--t-fast);
  }
  .message-actions button:hover { background: var(--surface-subtle); color: var(--ink-2); }
  .message-actions button.positive.active { background: var(--success-bg, rgba(88,166,131,.14)); color: var(--success); }
  .message-actions button.negative.active { background: var(--error-bg); color: var(--error); }
  .feedback-saved { margin-top: 5px; display: flex; align-items: center; gap: 4px; color: var(--success); font-size: 9px; }
  .feedback-form {
    width: min(380px, 100%); margin-top: 9px; padding: 12px;
    border: 1px solid var(--line); border-radius: 12px; background: var(--surface);
    animation: slideUp .2s ease;
  }
  .feedback-form label { display: block; margin-bottom: 8px; color: var(--ink-2); font-size: 10px; font-weight: 650; }
  .feedback-form textarea {
    width: 100%; min-height: 76px; padding: 10px; resize: vertical;
    border: 1px solid var(--line-strong); border-radius: 9px;
    outline: 0; background: var(--surface-subtle); color: var(--ink);
    font-size: 11px; line-height: 1.5; font-family: inherit;
  }
  .feedback-form textarea::placeholder { color: var(--ink-3); }
  .feedback-form-actions { margin-top: 9px; display: flex; justify-content: flex-end; gap: 6px; }
  .feedback-form-actions button {
    padding: 8px 11px; border: 1px solid var(--line); border-radius: 8px;
    background: transparent; color: var(--ink-2); font-size: 9.5px;
  }
  .feedback-form-actions button[type="submit"] { border-color: var(--control); background: var(--control); color: var(--on-control); }

  .typing-indicator { min-height: 24px; display: flex; align-items: center; gap: 8px; }
  .typing-dots { display: flex; align-items: center; gap: 4px; }
  .typing-dots i {
    width: 5px; height: 5px; border-radius: 50%;
    background: var(--ink-3); animation: typing 1s infinite ease-in-out;
  }
  .typing-dots i:nth-child(2) { animation-delay: .15s; }
  .typing-dots i:nth-child(3) { animation-delay: .3s; }
  .typing-label { color: var(--ink-3); font-size: 10px; }
  @keyframes typing {
    0%, 60%, 100% { transform: translateY(0); opacity: .4; }
    30% { transform: translateY(-3px); opacity: 1; }
  }
  .chat-anchor { height: 1px; }

  /* ── Accueil ─────────────────────────────────────────────────────────── */
  .welcome { width: min(760px, 100%); margin: 0 auto; padding: clamp(20px, 5vh, 44px) 4px 20px; animation: fadeIn .35s ease; }
  .welcome-logo { margin-bottom: 18px; }
  .welcome-greeting { font-size: 26px; font-weight: 700; letter-spacing: -.035em; line-height: 1.2; }
  .welcome-lead { margin-top: 8px; font-size: 15px; font-weight: 550; }
  .welcome-text { max-width: 430px; margin-top: 6px; color: var(--ink-2); font-size: 12.5px; line-height: 1.65; }
  .category-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 9px; margin-top: 26px; }
  .category-card {
    min-height: 64px; padding: 12px;
    display: flex; align-items: center; gap: 10px;
    border: 1px solid var(--line); border-radius: var(--app-radius);
    background: var(--surface); color: var(--ink);
    text-align: left; font-size: 11.5px; font-weight: 550; line-height: 1.35;
    transition: background var(--t-fast), border-color var(--t-fast);
    animation: slideUp .35s ease backwards;
  }
  .category-card:hover { background: var(--surface-subtle); border-color: var(--line-strong); }
  .category-icon {
    width: 34px; height: 34px; flex: none;
    display: grid; place-items: center; border-radius: 10px;
    background: var(--surface-subtle); color: var(--ink-2);
  }
  .faq-block { margin-top: 28px; }
  .faq-title {
    margin-bottom: 9px; color: var(--ink-3);
    font-size: 9px; font-weight: 650; letter-spacing: .04em; text-transform: uppercase;
  }
  .faq-list { display: flex; flex-direction: column; gap: 7px; }
  .faq-item {
    min-height: 44px; padding: 0 13px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    border: 1px solid var(--line); border-radius: 11px;
    background: var(--surface); color: var(--ink);
    font-size: 11.5px; text-align: left;
    transition: background var(--t-fast), border-color var(--t-fast);
  }
  .faq-item:hover { background: var(--surface-subtle); border-color: var(--line-strong); }
  .faq-item > span:last-child { color: var(--ink-3); flex: none; display: flex; }

  /* ── Composeur ───────────────────────────────────────────────────────── */
  .composer-area {
    flex: none; padding: 8px 12px calc(10px + var(--safe-bottom) + var(--keyboard-offset));
    background: var(--surface); border-top: 1px solid var(--line);
  }
  .composer-inner { width: min(760px, 100%); margin: 0 auto; }
  .composer {
    padding: 10px 10px 7px 14px;
    border: 1px solid var(--line-strong); border-radius: 18px;
    background: var(--surface); transition: border-color var(--t-fast);
  }
  .composer:focus-within { border-color: var(--accent); }
  .composer textarea {
    width: 100%; min-height: 40px; max-height: 140px;
    padding: 2px 0; resize: none; border: 0; outline: 0;
    background: transparent; color: var(--ink);
    font-size: 14px; line-height: 1.5; font-family: inherit;
  }
  .composer textarea::placeholder { color: var(--ink-3); }
  .composer-footer { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .composer-status { display: flex; align-items: center; gap: 6px; color: var(--ink-3); font-size: 9px; }
  .composer-status i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); }
  .composer-status i.offline { background: var(--error); }
  .composer-send {
    width: 34px; height: 34px; flex: none;
    display: grid; place-items: center;
    border: 1px solid transparent; border-radius: 11px;
    background: var(--accent); color: var(--on-accent);
    transition: background var(--t-fast), color var(--t-fast), border-color var(--t-fast);
  }
  .supone-app button.composer-send { color: var(--on-accent); }
  .composer-send:disabled {
    background: transparent; color: var(--ink-3); border-color: var(--line);
  }
  .supone-app button.composer-send:disabled { color: var(--ink-3); }
  .chat-disclaimer { margin: 7px 0 0; color: var(--ink-3); font-size: 8.5px; text-align: center; }

  /* ── Profil ──────────────────────────────────────────────────────────── */
  .profile-page { flex: 1; min-height: 0; overflow-y: auto; }
  .profile-inner { width: min(620px, 100%); margin: 0 auto; padding: 32px 20px calc(28px + var(--safe-bottom)); }
  .profile-hero { display: flex; flex-direction: column; align-items: center; text-align: center; }
  .profile-hero h1 { margin: 15px 0 0; font-size: 24px; letter-spacing: -.03em; }
  .profile-hero p { margin: 6px 0 0; color: var(--ink-2); font-size: 12px; }
  .profile-badge {
    margin-top: 10px; padding: 5px 8px; border-radius: 7px;
    background: var(--surface-subtle); color: var(--ink-3); font-size: 9px;
  }
  .profile-section { margin-top: 30px; }
  .profile-section h2 {
    margin: 0 0 8px; color: var(--ink-3);
    font-size: 9.5px; font-weight: 650; text-transform: uppercase; letter-spacing: .04em;
  }
  .setting-row { min-height: 64px; display: flex; align-items: center; gap: 11px; border-bottom: 1px solid var(--line); }
  .setting-icon { width: 32px; height: 32px; flex: none; display: grid; place-items: center; color: var(--ink-2); }
  .setting-row > div { min-width: 0; }
  .setting-row strong { display: block; font-size: 12px; font-weight: 600; }
  .setting-row small { display: block; margin-top: 3px; color: var(--ink-3); font-size: 9.5px; }
  .switch {
    width: 40px; height: 23px; flex: none; margin-left: auto;
    padding: 3px; border: 0; border-radius: 12px; background: var(--bg-active);
    transition: background var(--t-fast);
  }
  .switch span { display: block; width: 17px; height: 17px; border-radius: 50%; background: var(--surface); transition: transform .18s ease; }
  .switch.checked { background: var(--control); }
  .switch.checked span { transform: translateX(17px); }
  .privacy-row { display: flex; align-items: flex-start; gap: 10px; color: var(--ink-2); }
  .privacy-row svg { flex: none; margin-top: 2px; }
  .privacy-row p { margin: 0; font-size: 11px; line-height: 1.65; }
  .profile-edit {
    padding: 14px; display: grid; gap: 6px;
    border: 1px solid var(--line); border-radius: var(--app-radius);
    background: var(--surface);
  }
  .profile-edit label { margin-top: 4px; color: var(--ink-2); font-size: 10px; font-weight: 650; }
  .profile-edit input {
    width: 100%; min-height: 42px; padding: 9px 11px;
    border: 1px solid var(--line-strong); border-radius: 9px;
    background: var(--surface); color: var(--ink);
    font-size: 12.5px; font-family: inherit; outline: none;
  }
  .profile-edit input:focus { border-color: var(--accent); }
  .profile-error { margin: 2px 0 0; color: var(--error); font-size: 10.5px; }
  .profile-edit-actions { margin-top: 8px; display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
  .profile-edit-actions button {
    padding: 10px; border: 1px solid var(--line-strong); border-radius: 9px;
    background: transparent; color: var(--ink-2); font-size: 10.5px; font-weight: 650;
  }
  .profile-edit-actions button.primary {
    border-color: transparent; background: var(--control); color: var(--on-control);
  }
  .profile-actions { margin-top: 28px; display: grid; gap: 8px; }
  .profile-actions button {
    width: 100%; padding: 12px;
    display: flex; align-items: center; justify-content: center; gap: 8px;
    border: 1px solid var(--line-strong); border-radius: 11px;
    background: transparent; color: var(--ink);
    font-size: 11px; font-weight: 650;
    transition: background var(--t-fast);
  }
  .profile-actions button:hover { background: var(--surface-subtle); }
  .profile-actions button.danger { border-color: transparent; color: var(--error); }
  .profile-actions button.danger:hover { background: var(--error-bg); }
  .profile-actions button.primary { border-color: transparent; background: var(--control); color: var(--on-control); }
  .profile-footnote { margin: 18px 0 0; color: var(--ink-3); font-size: 9px; text-align: center; }

  /* ── Dialogue / déconnexion ──────────────────────────────────────────── */
  .dialog-backdrop {
    position: absolute; inset: 0; z-index: 60;
    display: grid; place-items: center; padding: 20px;
    background: var(--overlay); animation: fadeIn .18s ease;
  }
  .dialog-card {
    width: min(350px, 100%); padding: 24px;
    border: 1px solid var(--line); border-radius: 16px;
    background: var(--surface); box-shadow: var(--shadow-md);
    animation: slideUp .22s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .dialog-card h2 { margin: 0; font-size: 18px; letter-spacing: -.02em; }
  .dialog-card p { margin: 9px 0 22px; color: var(--ink-2); font-size: 11px; line-height: 1.6; }
  .dialog-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .dialog-actions button {
    padding: 11px; border: 1px solid var(--line-strong); border-radius: 10px;
    background: transparent; color: var(--ink-2); font-size: 10px;
  }
  .dialog-actions .danger-button { border-color: var(--error); background: var(--error); color: #fff; }

  .logged-out-screen {
    width: 100%; min-height: 100%; padding: 32px 24px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center;
  }
  .logged-out-logo {
    width: 68px; height: 68px; margin-bottom: 22px;
    display: grid; place-items: center; border-radius: 20px;
    background: var(--surface-subtle); color: var(--ink-2);
  }
  .logged-out-screen h1 { margin: 0; font-size: 27px; letter-spacing: -.035em; }
  .logged-out-screen p { margin: 10px 0 24px; color: var(--ink-2); font-size: 12px; }
  .logged-out-screen .profile-actions { width: min(280px, 100%); margin-top: 0; }

  .toast {
    position: absolute; left: 50%; bottom: calc(112px + var(--safe-bottom));
    z-index: 70; max-width: calc(100% - 32px);
    padding: 9px 14px; transform: translateX(-50%);
    border-radius: var(--r-full); background: var(--text-primary);
    color: var(--surface); font-size: 10.5px;
    box-shadow: var(--shadow-md);
    animation: slideUp .2s ease;
  }

  /* ── Grand écran : fenêtre centrée ───────────────────────────────────── */
  @media (min-width: 900px) {
    .supone-app { padding: 24px; }
    .app-window {
      height: calc(100dvh - 48px);
      border: 1px solid var(--line);
      border-radius: 20px;
      box-shadow: var(--shadow-md);
    }
    .app-drawer { border-radius: 20px 0 0 20px; }
    .app-header { min-height: 66px; padding-inline: 16px; }
    .message-list { padding: 28px 26px 16px; }
    .message-text { font-size: 14.5px; }
    .composer-area { padding-inline: 24px; padding-bottom: 14px; }
    .welcome { padding-top: 48px; }
  }
  @media (max-width: 360px) {
    .app-header { gap: 5px; padding-inline: 7px; }
    .category-grid { grid-template-columns: 1fr; }
    .message-list { padding-inline: 12px; }
    .composer-area { padding-inline: 9px; }
    .profile-inner { padding-inline: 16px; }
  }
`
