// Pagina ALARO în Chromium, cu rulări trecute prin generator (genereaza.py). node test.cjs <dosarul cu site-urile> <index.html>
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright-core');
const [BAZA, PAG] = process.argv.slice(2), ML = path.join(path.dirname(require.resolve('maplibre-gl/package.json')), 'dist');
const R = '2026122400'; let radacina, inlocuit = null, cereri = [];
const srv = http.createServer((q, r) => {
  const u = new URL(q.url, 'http://x'), p = decodeURIComponent(u.pathname); cereri.push(p + u.search);
  let f = p === '/' ? PAG : path.join(radacina, p);
  if (inlocuit) f = inlocuit(p, u.search) || f;
  if (f === 503 || !fs.existsSync(f)) { r.writeHead(f === 503 ? 503 : 404); return r.end(); }
  r.writeHead(200, { 'content-type': f.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/javascript' }); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => srv.listen(0, ok)); const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  async function deschide(site, q = '') {
    radacina = path.join(BAZA, site); cereri = []; const pg = await b.newPage({ viewport: { width: 1100, height: 750 } }); pg.erori = []; pg.on('pageerror', e => pg.erori.push(e.message));
    await pg.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => { const m = r.request().url().match(/maplibre-gl@[^/]+\/dist\/(.+)$/); return m ? r.fulfill({ path: path.join(ML, m[1]), contentType: m[1].endsWith('.css') ? 'text/css' : 'text/javascript' }) : r.abort(); });
    await pg.goto(url + q); await pg.waitForTimeout(700); return pg;
  }
  // [media, valoarea într-un punct] pentru fiecare acumulare, produs și oră; seriile meteogramei
  const citeste = pg => pg.evaluate(`(async()=>{const o={};const m=f=>{let s=0;for(const x of f)s+=x;return [s/f.length,f[200*W+300]]};
    for(const h of HOURS){const i=HOURS.indexOf(h);for(const [k,n] of [['pr','pr'],['sn','sn'],['sc','sc'],['fz','fz'],['cr','cr']]){o[n+'|pas|'+h]=m((await accumulate(i,k,PINT[i][1]-PINT[i][0])).f)}}
    for(const h of [6,12,24,30])for(const N of [6,12,24,'tot'])for(const k of ['pr','sn','sc','fz']){const a=await accumulate(HOURS.indexOf(h),k,N);o[k+'|'+N+'|'+h]=a.err?a.err:m(a.f)}
    document.getElementById('pint').value='6';idx=HOURS.indexOf(24);const t=await fieldFor(VARS.find(v=>v.acc==='pt'),idx);o['fel|6|24']=[0,0,...[0,1,2,3].map(c=>t.f.filter(x=>x===c).length)];
    const d=await loadHour(12);o['ora12']=[...m(d.pr),...m(d.sn),d.p1,d.p2];
    await openMeteogram(26,45);o.mg=mgData?{pr:mgData.pr,sn:mgData.sn,cr:mgData.cr}:document.getElementById('mgsub').textContent;
    const z=await dailyField('p24',HOURS.indexOf(20));o.zi=z.err||m(z.f);o.cum=CUMR;o.pint=PINT;return o})()`);
  const apropiat = (x, y, tol, ce) => { let mx = 0; for (const k of Object.keys(x)) { if (['cum', 'pint', 'fel|6|24'].includes(k)) continue; const f = v => typeof v === 'string' ? v : v.pr ? [...v.pr, ...v.sn, ...v.cr] : v, p = f(x[k]), q = f(y[k]); if (typeof p === 'string' || typeof q === 'string') { assert.strictEqual(p, q, ce + ' ' + k); continue; } p.forEach((v, n) => { const d = Math.abs(v - q[n]); mx = Math.max(mx, d); assert(d <= tol, `${ce} ${k}[${n}]: ${v} față de ${q[n]}`); }); } return mx; };
  const D = {}, ad = JSON.parse(fs.readFileSync(path.join(BAZA, 'orar7', 'adevar.json'))), suma = (a, z) => ad.ORE.slice(a, z).reduce((x, y) => x + y, 0) * ad.forma;
  let n = 0; const bine = t => { n++; console.log('ok ' + n + ' ' + t); };
  for (const s of ['cumul7', 'orar7', 'cumul6', 'orar6', 'mixt7', 'pasi7', 'pasi6']) {
    const pg = await deschide(s); assert.strictEqual(await pg.evaluate('typeof PINT'), 'object', s + ': ' + pg.erori + await pg.evaluate('document.body.innerText.slice(0,120)'));
    if (s.startsWith('pasi')) D[s] = await pg.evaluate(`(async()=>{const o={pint:PINT,cum:CUMR};for(const h of HOURS)for(const N of [6,12,'tot']){const a=await accumulate(HOURS.indexOf(h),'pr',N);let q=0;if(a.f)for(const x of a.f)q+=x;o[N+'|'+h]=a.err||q/a.f.length}return o})()`);
    else D[s] = await citeste(pg);
    if (s === 'cumul6') assert.match(await pg.textContent('#pnote'), /formatul vechi/); if (s === 'cumul7') assert.doesNotMatch(await pg.textContent('#pnote'), /formatul vechi/);
    assert.deepStrictEqual(pg.erori.filter(e => !/WebGL|fetch|Failed|map/i.test(e)), [], s); await pg.close(); bine(s + ': pagina se încarcă, hărțile, acumulările și meteograma se citesc');
  }
  // 1. adevărul: media pe zonă (relieful păstrează cantitatea pe zonă)
  for (const s of ['cumul7', 'orar7', 'orar6']) for (const [N, h, a] of [[6, 12, 6], [12, 24, 12], [24, 24, 0], ['tot', 30, 0], [6, 30, 24]]) { const v = D[s][`pr|${N}|${h}`][0], w = suma(a, h); assert(Math.abs(v - w) <= .06 * w + .05, `${s} ${N} h până la +${h}: ${v} față de ${w}`); }
  // rularea veche: totalul e exact; o fereastră din mijloc e aproximativă (relieful a mutat și ploaia căzută deja, iar vântul de probă se rotește complet)
  for (const [N, h, a, tol] of [['tot', 30, 0, .06], [24, 24, 0, .06], [6, 12, 6, .3], [12, 24, 12, .5], [6, 30, 24, .5]]) { const v = D.cumul6[`pr|${N}|${h}`][0], w = suma(a, h); assert(Math.abs(v - w) <= tol * w + .05, `cumul6 ${N} h până la +${h}: ${v} față de ${w}`); }
  bine('acumulările de 6, 12, 24 h și totalul corespund ploii date (medie pe zonă)');
  for (const s of ['pasi7', 'pasi6']) for (const h of [12, 18, 24, 30]) { const w = suma(h - 6, h); assert(Math.abs(D[s]['6|' + h] - w) <= (s === 'pasi7' ? .06 : .5) * w + .05, `${s} ${h}: ${D[s]['6|' + h]} față de ${w}`); assert.deepStrictEqual(D[s].pint[1], [6, 12]); }
  bine('cumul din 6 în 6 ore, ambele formate');
  // 2. cumulul trecut pe ore la sursă = aceeași ploaie dată deja pe ore
  bine('formatul 7 din cumul = formatul 7 din intervale orare; diferența maximă ' + apropiat(D.cumul7, D.orar7, .26, 'cumul7/orar7').toFixed(3)); bine('intervale orare: formatul 7 = formatul 6, exact; ' + apropiat(D.orar7, D.orar6, 1e-5, 'orar7/orar6'));
  assert.deepStrictEqual([D.cumul6.cum, D.cumul7.cum, D.orar6.cum], [true, false, false]); assert.deepStrictEqual(D.cumul6.pint, D.cumul7.pint);
  // 3. aceeași rulare, publicată din nou în alt format: fișiere vechi din cache
  for (const [meta, vechi, ce] of [['cumul7', 'cumul6', 'meta 7, fișiere 6'], ['cumul6', 'cumul7', 'meta 6, fișiere 7 (revenire sau filă veche)']]) {
    const alt = (p, s) => /\/(h\d\d|m_\d+_\d+)\.js$/.test(p) && path.join(BAZA, vechi, p);
    inlocuit = (p, s) => /-\d{13}$/.test(s) ? null : alt(p, s); let pg = await deschide(meta); apropiat(await citeste(pg), D[meta], 1e-5, ce); await pg.close();
    inlocuit = alt; pg = await deschide(meta); const x = await pg.evaluate(`(async()=>{let e='';try{await accField(10,'pr')}catch(q){e=q.message}await openMeteogram(26,45);return [e,!!mgData,document.getElementById('mgsub').textContent]})()`); assert.match(x[0], /publicată din nou/); assert.strictEqual(x[1], false); assert.match(x[2], /publicată din nou/); await pg.close(); inlocuit = null;
  }
  bine('fișiere din altă publicare: se cer încă o dată fără cache, iar dacă tot nu se potrivesc apare mesajul, nu valori amestecate');
  const adr = async s => { const pg = await deschide(s); await pg.evaluate(`(async()=>{await accField(10,'pr');await loadUARaw(10);await openMeteogram(26,45)})()`); await pg.close(); return cereri.filter(c => /\/(h10|h10_p|m_\d+_\d+)\.js/.test(c)); };
  const a7 = await adr('cumul7'), a6 = await adr('cumul6'); assert(a7.length >= 3 && a7.every(c => !a6.includes(c)), a7 + ' ' + a6); bine('adresele fișierelor diferă între formate: ' + a7[0]);
  // auditul, runda 2: zona veche, apoi eșec (503 sau tot veche), apoi se deschide din nou aceeași meteogramă
  const mgx = `(async()=>{await openMeteogram(26,45);const g=mgc.getContext('2d').getImageData(0,0,mgc.width,mgc.height).data;return {pr:mgData&&mgData.pr,sub:document.getElementById('mgsub').textContent,ram:Object.keys(window.ALARO_MG||{}).length,desen:g.some(x=>x>0)}})()`;
  for (const [meta, vechi] of [['cumul7', 'cumul6'], ['cumul6', 'cumul7'], ['cumul7', 'cumul7b']]) for (const esec of [503, 'veche']) {
    let stare = 'bun'; const V = p => path.join(BAZA, vechi, p); inlocuit = (p, s) => !/\/m_\d+_\d+\.js$/.test(p) || stare === 'bun' ? null : /-\d{13}$/.test(s) && esec === 503 ? 503 : V(p);
    const pg = await deschide(meta); let x = await pg.evaluate(mgx); assert(x.desen); const bun = x.pr;
    stare = 'rău'; await pg.evaluate('delete window.ALARO_MG[Object.keys(window.ALARO_MG)[0]]');
    for (let k = 0; k < 2; k++) { x = await pg.evaluate(mgx); assert.strictEqual(x.pr, null, meta + ' ' + esec); assert.match(x.sub, /nu e disponibilă/); assert.strictEqual(x.ram, 0); assert.strictEqual(x.desen, false, 'graficul vechi a rămas pe ecran'); }
    stare = 'bun'; x = await pg.evaluate(mgx); assert.deepStrictEqual(x.pr, bun); assert(x.desen); assert.doesNotMatch(x.sub, /nu e disponibilă/);
    await pg.evaluate(k => { for (const z in window.ALARO_MG) window.ALARO_MG[z] = { ...window.ALARO_MG[z], rev: 'alta' } }); const nr = cereri.length; x = await pg.evaluate(mgx); assert.deepStrictEqual(x.pr, bun); assert(cereri.length > nr, 'zona din memorie nu a fost verificată');
    await pg.close(); inlocuit = null;
  }
  bine('meteograma: după o reîncercare eșuată zona veche nu rămâne în memorie, graficul se golește, iar la redeschidere se cere din nou');
  // același format și aceleași intervale, publicare diferită: numai rev le deosebește; fișier de format 7 fără p1/p2
  { inlocuit = p => /\/h\d\d(_p)?\.js$/.test(p) ? path.join(BAZA, 'cumul7b', p) : null; const pg = await deschide('cumul7'); const x = await pg.evaluate(`(async()=>{const o=[];for(const f of [()=>rawHour(10),()=>loadUARaw(10)]){try{await f();o.push('')}catch(e){o.push(e.message)}}o.push(acelasiSet({rev:META.rev,f:{prectot:{}}},10));return o})()`); assert.match(x[0], /publicată din nou/); assert.match(x[1], /publicată din nou/); assert.strictEqual(x[2], false); await pg.close(); inlocuit = null; }
  bine('publicări diferite ale aceluiași format nu se amestecă (rev)');
  // 4. istoricul: rularea nouă și una veche cumulată, în același site
  fs.rmSync(path.join(BAZA, 'istoric'), { recursive: true, force: true }); fs.cpSync(path.join(BAZA, 'cumul7'), path.join(BAZA, 'istoric'), { recursive: true }); fs.cpSync(path.join(BAZA, 'cumul6', 'data', R), path.join(BAZA, 'istoric', 'data', '2026122300'), { recursive: true });
  const mv = path.join(BAZA, 'istoric', 'data', '2026122300', 'meta.js'); fs.writeFileSync(mv, fs.readFileSync(mv, 'utf8').replace('"run": "' + R + '"', '"run": "2026122300"')); fs.writeFileSync(path.join(BAZA, 'istoric', 'data', 'runs.js'), 'window.ALARO_RUNS=' + JSON.stringify([R, '2026122300'].map(run => ({ run, updated: 'x', h0: 1, h1: 30 }))) + ';');
  for (const [q, c] of [['', false], ['?run=2026122300', true]]) { const pg = await deschide('istoric', q); const x = await pg.evaluate(`(async()=>[RUN,CUMR,(await accumulate(HOURS.indexOf(24),'pr',24)).err||'',document.getElementById('pnote').textContent])()`); assert.deepStrictEqual(x.slice(0, 3), [c ? '2026122300' : R, c, '']); assert.strictEqual(/formatul vechi/.test(x[3]), c); await pg.close(); }
  bine('selecția din istoric: rularea veche cumulată are nota „aproximative”, cea nouă nu');
  // 5. ninsoarea: orele fără câmp ANM nu schimbă orele care îl au
  for (let h = 1; h <= 30; h++) { const w = [6, 7, 12].includes(h) || [8, 13].includes(h); if (!w) for (const k of ['pr', 'sn', 'fz']) assert(Math.abs(D.mixt7[`${k}|pas|${h}`][0] - D.cumul7[`${k}|pas|${h}`][0]) < .03, k + ' ' + h + ' ' + D.mixt7[`${k}|pas|${h}`] + ' ' + D.cumul7[`${k}|pas|${h}`]); }
  bine('ninsoare mixtă: orele măsurate rămân la fel');
  await b.close(); srv.close(); console.log(n + ' verificări trecute');
})().catch(e => { console.error("EROARE", e.message.split("\n")[0]); process.exit(1); });
