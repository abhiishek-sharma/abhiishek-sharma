import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { runInNewContext } from 'node:vm';

const [dataFile, outputDirectory] = process.argv.slice(2);
const data = JSON.parse(await readFile(dataFile, 'utf8'));
const template = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
const dataTag = /(<script id="activity-data" type="application\/json">)[\s\S]*?(<\/script>)/;
const geometry = template.match(/<script id="pillar-geometry">([\s\S]*?)<\/script>/)?.[1];

if (!geometry || !dataTag.test(template)) {
  throw new Error('The graph template is missing its geometry or data element.');
}

// Reuse the same projection, colors and animation timing as the interactive view.
const { raised, flat, duration, stagger } = runInNewContext(`${geometry}
  ({
    raised: renderGeometry(days, 900, 194, defaultView, 1),
    flat: renderGeometry(days, 900, 194, defaultView, 0),
    duration: growthDuration,
    stagger: growthStagger,
  });`, { days: data.days });
const startingPoints = new Map(flat.map(face => [face.key, face.points]));

function pointList(points) {
  return points.map(point => point.map(value => value.toFixed(2)).join(',')).join(' ');
}

function polygon(face, animate) {
  const end = pointList(face.points);
  const start = pointList(startingPoints.get(face.key));
  if (!animate || !face.day.count || start === end) {
    return `<polygon fill="${face.color}" points="${end}"/>`;
  }
  const delay = Math.round(face.delay * duration);
  const length = Math.round((1 - stagger) * duration);
  return `<polygon fill="${face.color}" points="${start}"><animate attributeName="points" values="${start};${end}" begin="${delay}ms" dur="${length}ms" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" fill="freeze"/></polygon>`;
}

const formatDate = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeZone: 'UTC' });
const range = [data.days[0], data.days.at(-1)]
  .map(day => formatDate.format(new Date(day.date))).join(' – ');
const total = data.total.toLocaleString('en');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 270" role="img" aria-labelledby="title desc">
<title id="title">Contribution skyline · ${total} contributions</title>
<desc id="desc">One blue pillar per day. ${range}.</desc>
<defs><radialGradient id="surface" cx="72%" cy="33%" r="85%"><stop offset="0%" stop-color="#142b49"/><stop offset="100%" stop-color="#0d151f"/></radialGradient></defs>
<style>
  .still { display: none; }
  @media (prefers-reduced-motion: reduce) { .animated { display: none; } .still { display: inline; } }
</style>
<rect x="1" y="1" width="898" height="268" rx="18" fill="url(#surface)" stroke="#253343"/>
<g font-family="system-ui, sans-serif">
  <text x="28" y="40" font-size="23" font-weight="700" fill="#e6edf3">Contribution skyline</text>
  <text x="28" y="63" font-size="13" fill="#a3afbe">${range}</text>
  <text x="872" y="45" text-anchor="end" font-size="17" font-weight="600" fill="#add7ff">${total} contributions</text>
</g>
<g transform="translate(0 72)">
  <g class="animated">
${raised.map(face => polygon(face, true)).join('\n')}
  </g>
  <g class="still">
${raised.map(face => polygon(face, false)).join('\n')}
  </g>
</g>
</svg>
`;
const activity = JSON.stringify(data).replaceAll('<', '\\u003c');
const html = template.replace(dataTag, (_match, start, end) => start + activity + end);
await mkdir(outputDirectory, { recursive: true });
await Promise.all([
  writeFile(join(outputDirectory, 'index.html'), html),
  writeFile(join(outputDirectory, 'contributions.svg'), svg),
]);
console.log(`Published assets built from ${data.days.length} days and ${total} public-calendar contributions.`);
