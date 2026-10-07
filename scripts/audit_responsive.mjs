#!/usr/bin/env node
/**
 * Audit responsive de la PWA — vérifie que l'interface est complètement
 * responsive sur mobile, tablette et desktop.
 *
 * Pour chaque viewport, mesure 3 vues (accueil, connexion, inscription) :
 *  - défilement horizontal global (scrollWidth > largeur écran = NON responsive)
 *  - éléments débordant du viewport
 *  - texte rogné (débordement interne non scrollable)
 *  - cibles tactiles < 40 px
 *  - champs de saisie < 16 px (zoom iOS automatique)
 *  - conteneurs à défilement horizontal interne
 * Et capture une capture d'écran par vue/viewport.
 *
 * Usage :
 *   npm i -g playwright && npx playwright install chromium   (ou un install local)
 *   node scripts/audit_responsive.mjs [url]
 * Sortie : JSON synthétique + PNG dans le répertoire courant (ou AUDIT_OUT_DIR).
 */

import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

let pw;
try {
  pw = await import('playwright');
} catch {
  // Installation isolée hors dépôt (ne pas polluer les dépendances de la PWA)
  pw = await import('/tmp/pw-audit/node_modules/playwright/index.mjs');
}
const { chromium } = pw;

const BASE = process.argv[2] || 'http://127.0.0.1:41542';
const OUT = process.env.AUDIT_OUT_DIR || '.';
mkdirSync(OUT, { recursive: true });

const viewports = [
  { name: 'xs-320', w: 320, h: 568 },
  { name: 'sm-360', w: 360, h: 640 },
  { name: 'iphone-390', w: 390, h: 844 },
  { name: 'large-430', w: 430, h: 932 },
  { name: 'tablet-768', w: 768, h: 1024 },
  { name: 'laptop-1024', w: 1024, h: 768 },
  { name: 'desktop-1440', w: 1440, h: 900 },
];

/** Mesures communes à toutes les vues (exécutées dans la page). */
const measure = (page) =>
  page.evaluate(() => {
    const vw = window.innerWidth;
    const doc = document.documentElement;
    const hOverflow = Math.max(0, doc.scrollWidth - vw);

    const describe = (el) => {
      const cls =
        typeof el.className === 'string' && el.className
          ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.')
          : '';
      const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40);
      return {
        el: el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + cls,
        txt,
      };
    };
    const clippedBy = (el) => {
      let p = el.parentElement;
      const chain = [];
      while (p && p !== document.body) {
        const st = getComputedStyle(p);
        if ((st.overflowX === 'hidden' || st.overflowX === 'clip') && p.scrollWidth > p.clientWidth + 1) {
          const d = describe(p);
          chain.push(d.el + ` (clip ${p.scrollWidth}>${p.clientWidth})`);
        }
        p = p.parentElement;
      }
      return chain;
    };

    const offenders = [];
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) continue;
      if (r.right > vw + 1 || r.left < -1) {
        offenders.push({
          ...describe(el),
          left: Math.round(r.left),
          right: Math.round(r.right),
          clippedBy: clippedBy(el).slice(0, 2),
        });
      }
    }

    // Texte rogné (débordement interne non scrollable) sur éléments typographiques
    const clippedText = [];
    for (const el of document.querySelectorAll('h1, h2, h3, p, span, button, label, a')) {
      const st = getComputedStyle(el);
      if (st.overflowX === 'auto' || st.overflowX === 'scroll') continue;
      if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0) {
        clippedText.push({ ...describe(el), scrollW: el.scrollWidth, clientW: el.clientWidth });
      }
    }

    const small = [];
    for (const el of document.querySelectorAll('button, a[href], input, select, [role="button"]')) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      if (r.height < 40 || r.width < 40) {
        small.push({
          t: (el.textContent || el.placeholder || '').trim().slice(0, 26),
          w: Math.round(r.width),
          h: Math.round(r.height),
        });
      }
    }

    const tinyInputs = [];
    for (const el of document.querySelectorAll('input, textarea')) {
      const r = el.getBoundingClientRect();
      if (r.height === 0) continue;
      const fs = parseFloat(getComputedStyle(el).fontSize);
      if (fs < 16) tinyInputs.push({ fs, ph: (el.placeholder || '').slice(0, 24) });
    }

    const internalScrollers = [];
    for (const el of document.querySelectorAll('body *')) {
      if (el.scrollWidth > el.clientWidth + 4 && el.clientWidth > 0) {
        const cls =
          typeof el.className === 'string' && el.className
            ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.')
            : '';
        internalScrollers.push(el.tagName.toLowerCase() + cls);
      }
    }

    return {
      vw,
      scrollW: doc.scrollWidth,
      hOverflow,
      offenders: offenders.slice(0, 8),
      clippedText: clippedText.slice(0, 8),
      smallTargets: small.slice(0, 8),
      smallCount: small.length,
      tinyInputs,
      internalScrollers: internalScrollers.slice(0, 5),
      title: document.title,
    };
  });

const browser = await chromium.launch();
const results = [];

/* Le chat est désormais protégé : chaque contexte démarre sur l'écran de
   connexion. On mesure d'abord les vues publiques (connexion/inscription),
   puis on authentifie pour mesurer accueil/sidebar/conversation. */
let creds = { user: 'audit_responsive', pwd: 'Audit12345!' };
const onAuthPage = (page) => page.getByLabel('Mot de passe', { exact: true }).count().then((n) => n > 0);

async function loginOrRegister(page) {
  await page.getByLabel("Nom d'utilisateur ou email").fill(creds.user);
  await page.getByLabel('Mot de passe', { exact: true }).fill(creds.pwd);
  await page.locator('button[type=submit]').click();
  await page.waitForTimeout(1500);
  if ((await page.getByLabel('Message').count()) > 0) return; // connexion OK
  // Identifiants inconnus → création d'un compte jeton via le formulaire
  await page.locator('form p button').click(); // bascule « S'inscrire »
  await page.waitForTimeout(300);
  creds = { user: 'audit_' + Date.now().toString(36), pwd: 'Audit12345!' };
  await page.getByLabel("Nom d'utilisateur").fill(creds.user);
  await page.getByLabel('Mot de passe', { exact: true }).fill(creds.pwd);
  await page.locator('button[type=submit]').click();
  await page.waitForTimeout(2500);
  if ((await page.getByLabel('Message').count()) === 0) {
    throw new Error('connexion/inscription impossible');
  }
}

for (const vp of viewports) {
  const ctx = await browser.newContext({
    viewport: { width: vp.w, height: vp.h },
    deviceScaleFactor: 1,
    isMobile: vp.w < 768,
    hasTouch: vp.w < 768,
  });
  const page = await ctx.newPage();
  let loadErr = null;
  try {
    await page.goto(BASE, { waitUntil: 'networkidle', timeout: 30000 });
  } catch (e) {
    loadErr = String(e).slice(0, 120);
  }
  await page.waitForTimeout(900);

  // Vues publiques : l'app arrive d'abord sur la page de connexion
  if (await onAuthPage(page)) {
    try {
      // Vue : connexion (écran d'entrée)
      let audit = await measure(page);
      await page.screenshot({ path: resolve(OUT, `responsive-${vp.name}-connexion.png`) });
      results.push({ viewport: `${vp.w}x${vp.h}`, view: 'connexion', loadErr, ...audit });

      // Vue : inscription (bascule « S'inscrire »)
      await page.locator('form p button').click({ timeout: 5000 });
      await page.waitForTimeout(500);
      audit = await measure(page);
      await page.screenshot({ path: resolve(OUT, `responsive-${vp.name}-inscription.png`) });
      results.push({ viewport: `${vp.w}x${vp.h}`, view: 'inscription', loadErr: null, ...audit });

      // Retour connexion puis authentification réelle
      await page.locator('form p button').click({ timeout: 5000 });
      await page.waitForTimeout(300);
      await loginOrRegister(page);
      await page.waitForTimeout(600);
    } catch (e) {
      results.push({ viewport: `${vp.w}x${vp.h}`, view: 'auth', loadErr: 'auth impossible: ' + String(e).slice(0, 100), hOverflow: 0, offenders: [], clippedText: [], smallTargets: [], smallCount: 0, tinyInputs: [], internalScrollers: [] });
    }
  }

  // Vue 1 : accueil (welcome + composer, après connexion)
  let audit = await measure(page);
  await page.screenshot({ path: resolve(OUT, `responsive-${vp.name}-accueil.png`) });
  results.push({ viewport: `${vp.w}x${vp.h}`, view: 'accueil', loadErr, ...audit });

  // Vue 2 : sidebar ouverte (menu), puis fermeture par l'overlay
  try {
    await page.getByRole('button', { name: 'Menu' }).click({ timeout: 5000 });
    await page.waitForTimeout(500);
    audit = await measure(page);
    await page.screenshot({ path: resolve(OUT, `responsive-${vp.name}-sidebar.png`) });
    results.push({ viewport: `${vp.w}x${vp.h}`, view: 'sidebar', loadErr: null, ...audit });
    await page.mouse.click(vp.w - 10, Math.floor(vp.h / 2));
    await page.waitForTimeout(400);
  } catch (e) {
    results.push({ viewport: `${vp.w}x${vp.h}`, view: 'sidebar', loadErr: 'sidebar impossible: ' + String(e).slice(0, 100), hOverflow: 0, offenders: [], clippedText: [], smallTargets: [], smallCount: 0, tinyInputs: [], internalScrollers: [] });
  }

  // Vue 3 : fil de conversation (envoi d'un message réel au backend)
  try {
    await page.getByLabel('Message').fill('Bonjour', { timeout: 5000 });
    await page.getByRole('button', { name: 'Envoyer' }).click({ timeout: 5000 });
    await page.waitForTimeout(3500);
    audit = await measure(page);
    await page.screenshot({ path: resolve(OUT, `responsive-${vp.name}-conversation.png`) });
    results.push({ viewport: `${vp.w}x${vp.h}`, view: 'conversation', loadErr: null, ...audit });
  } catch (e) {
    results.push({ viewport: `${vp.w}x${vp.h}`, view: 'conversation', loadErr: 'envoi impossible: ' + String(e).slice(0, 100), hOverflow: 0, offenders: [], clippedText: [], smallTargets: [], smallCount: 0, tinyInputs: [], internalScrollers: [] });
  }

  // Vues connexion/inscription déjà capturées au début (écran d'entrée)
  await ctx.close();
}

await browser.close();

let failures = 0;
for (const r of results) {
  if (r.hOverflow > 1 || r.loadErr) failures++;
  // Texte rogné = défaut responsive même si le document ne défile pas
  if ((r.clippedText || []).length > 0) failures++;
}
console.log(
  JSON.stringify(
    {
      results,
      viewportsWithHorizontalScroll: results.filter((r) => r.hOverflow > 1).length,
      viewportsWithClippedText: results.filter((r) => (r.clippedText || []).length > 0).length,
      viewportsWithTinyInputs: results.filter((r) => (r.tinyInputs || []).length > 0).length,
      navFailures: results.filter((r) => r.loadErr).length,
    },
    null,
    1,
  ),
);
process.exit(failures > 0 ? 1 : 0);
