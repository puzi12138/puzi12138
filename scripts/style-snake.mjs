// Run after Platane/snk/svg-only has written its default SVG to dist/snake.svg.
// Keep the contribution levels, route and keyframes produced by snk.
import { readFileSync, writeFileSync } from 'node:fs'

const raw = readFileSync(process.argv[2] ?? 'dist/snake.svg', 'utf8')
const bounds = raw.match(/viewBox="(-?\d+) (-?\d+) (\d+) (\d+)"/)
if (!bounds || !raw.includes('<style>:root{') || !raw.includes('class="s s0"')
    || !raw.includes('@keyframes s0') || !raw.includes('class="c')) {
  throw new Error('Expected an animated Platane/snk contribution calendar')
}

const [, x, y, width, height] = bounds.map(Number)
const levels = ['#213352', '#26536a', '#237e85', '#3cbaa7', '#91f4ce']
const theme = [
  '--cb:transparent', '--cs:#ffad65', '--ce:' + levels[0],
  ...levels.map((color, i) => '--c' + i + ':' + color),
].join(';')

// The head pattern travels with the first segment. No remote images or fonts.
const art = `
<defs><pattern id="face" width="1" height="1" viewBox="0 0 14 14">
  <path fill="#ffe293" d="M0 0h14v14H0z"/>
  <path fill="#352342" d="M3 4h2v3H3zm6 0h2v3H9z"/>
  <path fill="#ff9e57" d="M1 8h3v2H1zm9 0h3v2h-3z"/>
</pattern></defs>
<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="#0d192f"/>
<rect y="${height + y - 16}" width="${width + 2 * x}" height="5" fill="#182a46"/>`
const details = `
.s{rx:2px;ry:2px}
.s.s0{fill:url(#face) #ffe293}
.s.s2{fill:#fa8b55}
.s.s3{fill:#e56754}
.u{height:5px}
@media(prefers-reduced-motion:reduce){.c,.s,.u{animation:none!important}}`

const styled = raw
  .replace(/:root\{[^}]*\}/, ':root{' + theme + '}')
  .replace('</style>', details + '</style>' + art)
  // 72 ms per grid step instead of the action's 100 ms default.
  .replace(/\b(\d+)ms\b/g, (_, ms) => Math.round(Number(ms) * 0.72) + 'ms')

writeFileSync(new URL('../assets/snake.svg', import.meta.url), styled)
