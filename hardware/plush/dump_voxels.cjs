const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const design = JSON.parse(fs.readFileSync('/home/user/Mycelium/design/moony_v2.json', 'utf8'));
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file:///home/user/Mycelium/tools/spore_bench.html'); await p.waitForTimeout(500);
  const out = await p.evaluate((d) => {
    const P0 = d.params;
    for (const [k, v] of Object.entries(P0)) {
      const el = document.getElementById(k); if (!el) continue;
      if (el.type === 'checkbox') el.checked = !!v; else el.value = String(v);
    }
    const ed = editsOf(P0.creature); ed.clear();
    for (const a of d.edits.adds) ed.set(a.slice(0, 3).join(','), a[3]);
    for (const c of d.edits.dels) ed.set(c.join(','), 'del');
    rebuild();
    const vox = [];
    for (const [k, v] of model.vox) { const [x, z, y] = k.split(',').map(Number); vox.push([x, y, z, v.hex]); }
    return { cols: model.cols, rows: model.rows, Z: model.Z, count: model.count, pairs: model.pairs, eyePatch: model.eyePatch, core: model.core, vox, P: Object.assign({}, P) };
  }, design);
  fs.writeFileSync('/tmp/claude-0/s/298597699634/scratchpad/plush/vox.json', JSON.stringify(out));
  console.log('cubes', out.count, 'expected', design.cubes, '| pairs', out.pairs, 'expected', design.magnets / 2, '| grid', out.cols, out.rows, out.Z, '| eyePatch', JSON.stringify(out.eyePatch), '| core', JSON.stringify(out.core));
  await b.close();
})();
