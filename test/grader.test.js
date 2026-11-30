// Checks the grading engine and the question bank inside index.html. Run with: npm test
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const script = start => { const i = html.indexOf(start); return html.slice(i + '<script>'.length, html.indexOf('</script>', i)); };
const win = {};
vm.runInNewContext(script('<script>// Question bank'), { window: win });
const mod = { exports: {} };
vm.runInNewContext(script('<script>// Deterministic grading engine'), { module: mod, window: {} });
const G = mod.exports, Q = win.QUESTIONS, byId = id => Q.find(q => q.id === id);
const plain = v => JSON.parse(JSON.stringify(v)); // objects from the vm context have foreign prototypes

test('the whole question bank is valid (keys parse, systems solve on both lines)', () => {
  assert.deepEqual(plain(G.validateBank(win.UNITS, Q)), []);
  assert.equal(Q.filter(q => q.unit === 'u7').length, 18);
  assert.equal(Q.filter(q => q.unit === 'u9').length, 71);
  assert.equal(Q.filter(q => q.unit === 'u8').length, 60);
  assert.deepEqual(plain(win.UNITS.filter(u => u.quarter === 2).map(u => u.id)), ['u9', 'u7', 'u8', 'u10', 'u11', 'u12', 'u13', 'u14']);
});

test('graph a line: any two correct points get full credit', () => {
  const q = byId('q2g-14'); // y = 5x - 10
  assert.equal(G.grade(q, [[0, -10], [2, 0]]).status, 'right');
  assert.equal(G.grade(q, [[3, 5], [1, -5]]).status, 'right');
  assert.equal(G.grade(q, [[0, -10]]).status, 'empty');
  assert.equal(G.grade(q, [[1, 1], [1, 1]]).status, 'empty');
});

test('graph a line: wrong answers say whether slope or intercept is right', () => {
  const q = byId('q2g-11'); // y = -6x + 6
  assert.deepEqual(plain(G.grade(q, [[0, 0], [1, -6]])), { status: 'wrong', msg: 'slopeOk' });
  assert.deepEqual(plain(G.grade(q, [[0, 6], [1, 5]])), { status: 'wrong', msg: 'interceptOk' });
  assert.deepEqual(plain(G.grade(q, [[0, 0], [1, 1]])), { status: 'wrong' });
  assert.equal(G.grade(q, [[2, 0], [2, 5]]).status, 'wrong'); // vertical line
});

test('fractional slopes and a horizontal line are graded exactly', () => {
  assert.equal(G.grade(byId('q2g-20'), [[0, -1], [8, -8]]).status, 'right'); // y = -7/8x - 1
  assert.equal(G.grade(byId('q2g-20'), [[0, -1], [8, -7]]).status, 'wrong');
  const s8 = byId('q2s-08'); // y = -x + 8 and y = 6
  assert.equal(G.grade(s8, { a: [[0, 8], [8, 0]], b: [[-4, 6], [5, 6]], x: '2', y: '6' }).status, 'right');
});

test('system: both lines (either order) and the solution must be right', () => {
  const q = byId('q2s-12'); // y = -x + 5, y = 4x -> (1, 4)
  const a = [[0, 5], [5, 0]], b = [[0, 0], [2, 8]];
  assert.equal(G.grade(q, { a, b, x: '1', y: '4' }).status, 'right');
  assert.equal(G.grade(q, { a: b, b: a, x: '1', y: '4' }).status, 'right');
  assert.deepEqual(plain(G.grade(q, { a, b, x: '4', y: '1' })), { status: 'wrong', parts: [true, true, false] });
  assert.deepEqual(plain(G.grade(q, { a, b: [[0, 0], [1, 1]], x: '1', y: '4' })), { status: 'wrong', parts: [true, false, true] });
  assert.equal(G.grade(q, { a, b, x: '1', y: '' }).status, 'empty');
  assert.equal(G.grade(q, { a: [[0, 5]], b, x: '1', y: '4' }).status, 'empty');
  assert.equal(G.grade(q, { a, b, x: 'abc', y: '4' }).status, 'invalid');
});

test('every system key really is the intersection of its two lines', () => {
  for (const q of Q.filter(q => q.type === 'sys' && q.answer.sol)) {
    const [x, y] = q.answer.sol.map(Number);
    for (const l of q.answer.lines) {
      const [mn, md = 1] = l.m.split('/').map(Number);
      assert.ok(Math.abs(y - (mn / md * x + Number(l.b))) < 1e-9, q.id);
    }
  }
});

test('Q2 solve-for keys match the worksheet answers', () => {
  const keys = ['-11', '-3', '1', '7', '14', '3', '15', '16', '-4', '20', '9', '5', '8', '1', '-5', '3', '-6', '12', '4', '4', '4'];
  keys.forEach((k, i) => assert.equal(G.grade(byId(`q2e-${String(i + 1).padStart(2, '0')}`), k).status, 'right', `#${i + 1}`));
  assert.equal(G.grade(byId('q2e-08'), '17').status, 'wrong');
});

// ---------- IXL-style practice (50 per skill) ----------
// Turn the question's own HTML into JS and check the key against it, independently of the generator.
const toJs = h => h.replace(/<span class='fr'><span>(\d+)<\/span><span>(\d+)<\/span><\/span>/g, '($1/$2)')
  .replace(/<[^>]+>/g, '').replace(/−/g, '-').replace(/(\d|\))\s*(?=[a-z(])/g, '$1*');
const ev = (expr, vars) => Function(...Object.keys(vars), `return ${expr};`)(...Object.values(vars));
const holds = (eqHtml, vars) => { const [l, r] = toJs(eqHtml).split('='); return Math.abs(ev(l, vars) - ev(r, vars)) < 1e-9; };
const ix = code => Q.filter(q => q.id.startsWith(`ix-${code}-`));

test('50 questions per IXL-style skill, each in its lesson', () => {
  const want = { gg2: 'u8', gg4: 'u10', gg8: 'u11', gg10: 'u12', gg12: 'u13', 'c10': 'u9', l4: 'u14' };
  for (const [code, unit] of Object.entries(want)) {
    const qs = ix(code);
    assert.equal(qs.length, 50, code);
    assert.ok(qs.every(q => q.unit === unit), code);
    assert.equal(new Set(qs.map(q => q.math)).size, 50, code + ' has duplicates');
  }
});

test('every system answer satisfies both equations as printed', () => {
  for (const q of [...ix('gg2'), ...ix('gg8'), ...ix('gg10'), ...ix('gg12')]) {
    const [x, y] = (q.type === 'sys' ? q.answer.sol : q.answer).map(Number);
    q.math.split('<br>').forEach(e => assert.ok(holds(e, { x, y }), `${q.id}: ${toJs(e)} at (${x}, ${y})`));
  }
});

test('GG.4 keys: printed equations match the key lines and the solution count', () => {
  for (const q of ix('gg4')) {
    const eqs = q.math.split('<br>');
    q.answer.lines.forEach((l, k) => {
      const m = Number(eval(l.m)), b = Number(l.b);
      for (const x of [-3, 0, 2]) assert.ok(holds(eqs[k], { x, y: m * x + b }), `${q.id} line ${k + 1}`);
    });
    const [p, r] = q.answer.lines.map(l => [eval(l.m), Number(l.b)]);
    assert.equal(q.answer.count, p[0] !== r[0] ? 1 : p[1] === r[1] ? 2 : 0, q.id);
  }
});

test('C.10 answers solve the printed equation; L.4 answers equal the printed expression', () => {
  for (const q of ix('c10')) {
    const v = q.prompt.match(/<i>(\w)<\/i>/)[1];
    assert.ok(holds(q.math, { [v]: Number(q.answer) }), `${q.id}: ${toJs(q.math)}`);
    assert.equal(G.grade(q, q.answer).status, 'right', q.id);
  }
  for (const q of ix('l4')) {
    const { c, v } = q.answer;
    for (const t of [1, 2, -3]) assert.equal(ev(toJs(q.math), { [v]: t }), Number(c) * t, q.id);
  }
});

test('new answer types grade correctly', () => {
  const pq = ix('gg8')[0], [x, y] = pq.answer;
  assert.equal(G.grade(pq, { x, y }).status, 'right');
  assert.equal(G.grade(pq, { x: y === x ? String(+x + 1) : y, y: x }).status, 'wrong');
  assert.equal(G.grade(pq, { x, y: '' }).status, 'empty');
  assert.equal(G.grade(pq, { x: 'a', y }).status, 'invalid');
  const tq = { type: 'term', answer: { c: '13', v: 'w' } };
  assert.equal(G.grade(tq, '13w').status, 'right');
  assert.equal(G.grade(tq, ' 13 W ').status, 'right');
  assert.equal(G.grade(tq, '13x').status, 'wrong');
  assert.equal(G.grade(tq, '13').status, 'wrong');
  assert.equal(G.grade(tq, '13w+2').status, 'invalid');
  assert.equal(G.grade({ type: 'term', answer: { c: '-1', v: 'k' } }, '−k').status, 'right');
  const cq = ix('gg4').find(q => q.answer.count === 0), [l1, l2] = cq.answer.lines;
  const pts = l => { const m = eval(l.m), b = Number(l.b); const xs = []; for (let x = -10; x <= 10 && xs.length < 2; x++) { const yy = m * x + b; if (Number.isInteger(yy) && Math.abs(yy) <= 10) xs.push([x, yy]); } return xs; };
  assert.equal(G.grade(cq, { a: pts(l1), b: pts(l2), pick: 0 }).status, 'right');
  assert.deepEqual(plain(G.grade(cq, { a: pts(l1), b: pts(l2), pick: 1 })), { status: 'wrong', parts: [true, true, false] });
  assert.equal(G.grade(cq, { a: pts(l1), b: pts(l2), pick: null }).status, 'empty');
});
