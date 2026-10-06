#!/usr/bin/env node
/**
 * Génère les icônes Android de l'APK à partir de frontend/app/src/assets/apk-logo.svg
 * (reproduction vectorielle du logo SUP'PTIC fourni par l'équipe).
 *
 * Sorties (dossiers mipmap-<densité>) :
 *  - ic_launcher.png + ic_launcher_round.png  (logo complet, fond marin)
 *  - ic_launcher_foreground.png               (contenu seul, mis à
 *    l'échelle 62 % pour rester dans la zone sûre de l'icône adaptative)
 *
 * Usage : node scripts/render_apk_icons.mjs
 * Nécessite playwright (import local /tmp/pw-audit en secours, comme audit_responsive.mjs).
 */

import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

let pw;
try {
  pw = await import('playwright');
} catch {
  pw = await import('/tmp/pw-audit/node_modules/playwright/index.mjs');
}
const { chromium } = pw;

const ROOT = resolve(import.meta.dirname, '..');
const SVG = readFileSync(resolve(ROOT, 'frontend/app/src/assets/apk-logo.svg'), 'utf8');
const RES = resolve(ROOT, 'frontend/app/android/app/src/main/res');

/** [dossier mipmap, taille icône legacy, taille foreground adaptative] */
const DENSITIES = [
  ['mipmap-mdpi', 48, 108],
  ['mipmap-hdpi', 72, 162],
  ['mipmap-xhdpi', 96, 216],
  ['mipmap-xxhdpi', 144, 324],
  ['mipmap-xxxhdpi', 192, 432],
];

/** Variante sans le fond (icône adaptative : le fond vient de colors.xml) */
const svgForeground = SVG.replace(/<rect id="logo-(bg|glow)"[^>]*\/>\n?/g, '');

const pageFor = async (browser, size, innerHtml) => {
  const page = await browser.newPage({ viewport: { width: size, height: size } });
  await page.setContent(`<!doctype html><html><head><meta charset="utf-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800&display=swap');
  html, body { margin: 0; padding: 0; background: transparent; }
  #outer { width: ${size}px; height: ${size}px; overflow: hidden; }
  #inner { width: 100%; height: 100%; }
  #inner svg { width: 100%; height: 100%; display: block; }
</style></head>
<body><div id="outer"><div id="inner">${innerHtml}</div></div></body></html>`, { waitUntil: 'networkidle' });
  await page.evaluate(async () => {
    await document.fonts.load('800 100px Montserrat');
    await document.fonts.load('700 40px Montserrat');
    await document.fonts.ready;
  });
  await page.waitForTimeout(250);
  return page;
};

const browser = await chromium.launch();
let count = 0;

for (const [dir, legacySize, fgSize] of DENSITIES) {
  mkdirSync(resolve(RES, dir), { recursive: true });

  // 1. Logo complet → ic_launcher + ic_launcher_round
  const pFull = await pageFor(browser, legacySize, SVG);
  const bufFull = await pFull.locator('#outer').screenshot({ omitBackground: true });
  writeFileSync(resolve(RES, dir, 'ic_launcher.png'), bufFull);
  writeFileSync(resolve(RES, dir, 'ic_launcher_round.png'), bufFull);
  await pFull.close();
  count += 2;

  // 2. Contenu seul à 62 % (zone sûre de l'icône adaptative 72/108 dp)
  const pFg = await pageFor(
    browser,
    fgSize,
    `<div style="width:62%;height:62%;margin:19% 0 0 19%;">${svgForeground}</div>`,
  );
  const bufFg = await pFg.locator('#outer').screenshot({ omitBackground: true });
  writeFileSync(resolve(RES, dir, 'ic_launcher_foreground.png'), bufFg);
  await pFg.close();
  count += 1;

  console.log(`${dir}: ic_launcher ${legacySize}x${legacySize}, foreground ${fgSize}x${fgSize}`);
}

await browser.close();
console.log(`OK — ${count} PNG écrits dans ${RES}`);
