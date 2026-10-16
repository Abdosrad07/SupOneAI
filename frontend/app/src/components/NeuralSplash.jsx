import { useEffect, useRef, useState } from 'react'
import { BrandLogo } from './uiPrimitives'

/* ============================================================================
   PAGE DE TRANSITION — animation 3D de neurones
   Affichée à l'ouverture (APK comme web) entre le lancement et l'accueil.
   Réseau de neurones en projection perspective : rotation lente, impulsions
   circulant le long des synapses. Même palette que le logo SUP'PTIC
   (marine profond, cyan institutionnel, ambre du neurone central).
   ========================================================================== */

const SHOW_MS = 2600   // durée d'affichage avant le fondu
const FADE_MS = 450    // durée du fondu de sortie
const NODE_COUNT = 68
const FOV = 620

function buildNetwork() {
  const nodes = []
  // Deux couches : cœur sphérique + halo extérieur → volume perceptible
  for (let i = 0; i < NODE_COUNT; i++) {
    const shell = i % 3 === 0 ? 190 : 120
    const u = Math.random() * 2 - 1
    const th = Math.random() * Math.PI * 2
    const s = Math.sqrt(1 - u * u)
    nodes.push({
      x: shell * s * Math.cos(th),
      y: shell * s * Math.sin(th) * 0.78,
      z: shell * u,
      amber: false,
    })
  }
  nodes[Math.floor(NODE_COUNT / 2)].amber = true

  const edges = []
  for (let i = 0; i < NODE_COUNT; i++) {
    for (let j = i + 1; j < NODE_COUNT; j++) {
      const dx = nodes[i].x - nodes[j].x
      const dy = nodes[i].y - nodes[j].y
      const dz = nodes[i].z - nodes[j].z
      if (dx * dx + dy * dy + dz * dz < 105 * 105) edges.push([i, j])
    }
  }
  // Impulsions : points lumineux circulant sur des synapses aléatoires
  const pulses = edges
    .map((e, k) => (k % 3 === 0 ? { e, t: Math.random(), v: 0.25 + Math.random() * 0.45 } : null))
    .filter(Boolean)
  return { nodes, edges, pulses }
}

export default function NeuralSplash({ onDone }) {
  const canvasRef = useRef(null)
  const [fading, setFading] = useState(false)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    // jsdom (tests) ne fournit pas de contexte 2D : on laisse le rendu vide.
    if (!ctx) return
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const { nodes, edges, pulses } = buildNetwork()

    let raf = 0
    let w = 0
    let h = 0
    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      w = window.innerWidth
      h = window.innerHeight
      canvas.width = w * dpr
      canvas.height = h * dpr
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }
    resize()
    window.addEventListener('resize', resize)

    const project = (n, cy, sy, cp, sp) => {
      // rotation Y puis X, puis projection perspective
      const x1 = n.x * cy + n.z * sy
      const z1 = -n.x * sy + n.z * cy
      const y2 = n.y * cp - z1 * sp
      const z2 = n.y * sp + z1 * cp
      const k = FOV / (FOV + z2)
      return { sx: w / 2 + x1 * k, sy: h / 2 + y2 * k, k, z: z2 }
    }

    const start = performance.now()
    const draw = (now) => {
      const t = (now - start) / 1000
      const yaw = reduce ? 0.6 : t * 0.35
      const pitch = reduce ? 0.25 : Math.sin(t * 0.45) * 0.35
      const cy = Math.cos(yaw), sy = Math.sin(yaw)
      const cp = Math.cos(pitch), sp = Math.sin(pitch)

      // Fond marine profond (identique à l'image du logo)
      const g = ctx.createRadialGradient(w / 2, h * 0.42, 40, w / 2, h * 0.42, Math.max(w, h) * 0.75)
      g.addColorStop(0, '#16294f')
      g.addColorStop(1, '#0a1020')
      ctx.fillStyle = g
      ctx.fillRect(0, 0, w, h)

      const pts = nodes.map((n) => project(n, cy, sy, cp, sp))

      // Synapses
      ctx.lineWidth = 1
      for (const [i, j] of edges) {
        const a = pts[i], b = pts[j]
        const depth = (a.k + b.k) / 2
        const alpha = Math.max(0, Math.min(0.55, (depth - 0.65) * 1.4))
        if (alpha <= 0.02) continue
        ctx.strokeStyle = `rgba(90, 169, 240, ${alpha.toFixed(3)})`
        ctx.beginPath()
        ctx.moveTo(a.sx, a.sy)
        ctx.lineTo(b.sx, b.sy)
        ctx.stroke()
      }

      // Impulsions le long des synapses
      for (const p of pulses) {
        if (!reduce) p.t = (p.t + p.v * 0.016) % 1
        const [i, j] = p.e
        const a = pts[i], b = pts[j]
        const px = a.sx + (b.sx - a.sx) * p.t
        const py = a.sy + (b.sy - a.sy) * p.t
        const r = 2.4 * ((a.k + b.k) / 2)
        ctx.fillStyle = 'rgba(70, 220, 250, 0.9)'
        ctx.beginPath()
        ctx.arc(px, py, Math.max(1.2, r), 0, Math.PI * 2)
        ctx.fill()
      }

      // Neurones (tri derrière → devant pour la profondeur)
      const order = pts.map((p, i) => i).sort((i, j) => pts[j].z - pts[i].z)
      for (const i of order) {
        const p = pts[i]
        const n = nodes[i]
        const alpha = Math.max(0.15, Math.min(1, (p.k - 0.7) * 1.8))
        const r = Math.max(1.5, (n.amber ? 4.4 : 3.1) * p.k)
        ctx.fillStyle = n.amber
          ? `rgba(246, 196, 69, ${alpha.toFixed(3)})`
          : `rgba(58, 212, 244, ${alpha.toFixed(3)})`
        ctx.beginPath()
        ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2)
        ctx.fill()
        if (n.amber) {
          ctx.fillStyle = `rgba(246, 196, 69, ${(alpha * 0.25).toFixed(3)})`
          ctx.beginPath()
          ctx.arc(p.sx, p.sy, r * 3, 0, Math.PI * 2)
          ctx.fill()
        }
      }

      if (!reduce) raf = requestAnimationFrame(draw)
    }
    raf = requestAnimationFrame(draw)

    const t1 = setTimeout(() => setFading(true), SHOW_MS)
    return () => {
      cancelAnimationFrame(raf)
      clearTimeout(t1)
      window.removeEventListener('resize', resize)
    }
  }, [])

  useEffect(() => {
    if (!fading) return
    const t = setTimeout(() => onDone?.(), FADE_MS)
    return () => clearTimeout(t)
  }, [fading, onDone])

  return (
    <div
      aria-hidden
      style={{
        position: 'fixed', inset: 0, zIndex: 300,
        display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center', gap: 18,
        opacity: fading ? 0 : 1,
        transition: `opacity ${FADE_MS}ms ease`,
        pointerEvents: fading ? 'none' : 'auto',
      }}
    >
      <canvas ref={canvasRef} style={{ position: 'absolute', inset: 0 }} />
      <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, animation: 'fadeIn .8s ease' }}>
        <BrandLogo size={76} />
        <span style={{
          fontSize: 'var(--fs-xl)', fontWeight: 700, color: '#ffffff',
          letterSpacing: '0.02em', whiteSpace: 'nowrap',
        }}>
          SUP'ONE AI
        </span>
        <span style={{
          fontSize: 'var(--fs-xs)', fontWeight: 600, color: '#38d6f6',
          letterSpacing: '0.22em', textTransform: 'uppercase', whiteSpace: 'nowrap',
        }}>
          Chatbot institutionnel
        </span>
      </div>
    </div>
  )
}
