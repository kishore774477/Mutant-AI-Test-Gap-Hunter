// Mutation descriptions, source code and generated tests are all
// rendered via innerHTML -- escaped first. See Aria (Day 21) and
// Specwright (Day 22) for why this matters even for content this
// project generated itself.
function escapeHtml(str) {
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    if (btn.dataset.tab === 'coverage') loadSweep();
  });
});

async function init() {
  const meta = await (await fetch('/api/meta')).json();
  document.getElementById('targetSource').textContent = meta.target_source;
  document.getElementById('qwenNote').textContent = meta.qwen_key_set
    ? 'QWEN_API_KEY is set — hunting will try a real Qwen2.5-Coder-3B call for gaps the mechanical fallback can\'t cover.'
    : 'QWEN_API_KEY is not set — running on the mechanical boundary-test fallback only.';
}

function renderHunt(data) {
  const out = document.getElementById('huntOut');
  const newlyKilled = new Set(data.newly_killed_mutant_ids);
  const equivalent = new Set(data.equivalent_mutant_ids);

  const rows = data.after_results.map((r) => {
    let cls = '';
    let tag = '';
    if (newlyKilled.has(r.mutant_id)) cls = 'newly-killed';
    else if (r.survived && equivalent.has(r.mutant_id)) { cls = 'equivalent'; tag = '<span class="tag equiv">equivalent — unkillable</span>'; }
    else if (r.survived) { cls = 'survived'; tag = '<span class="tag gap">genuine gap</span>'; }
    return `<tr class="${cls}">
      <td>${escapeHtml(r.mutant_id)}</td><td>${escapeHtml(r.operator)}</td><td>${escapeHtml(r.description)}</td>
      <td>${r.survived ? 'survived' : (newlyKilled.has(r.mutant_id) ? 'killed (new test)' : 'killed (existing test)')} ${tag}</td>
    </tr>`;
  }).join('');

  const testsHtml = Object.entries(data.generated_tests).map(([name, src]) =>
    `<p class="hint">${escapeHtml(name)}</p><pre>${escapeHtml(src)}</pre>`
  ).join('') || '<p class="hint">No new tests were generated.</p>';

  const llmHtml = data.llm_attempted
    ? `<p class="hint">Qwen attempts: ${data.llm_attempts.map((a) => `${escapeHtml(a.function)} — ${a.succeeded ? 'succeeded' : 'failed'} (${escapeHtml(a.detail)})`).join('; ')}</p>`
    : '';

  out.innerHTML = `
    <div class="metric-row">
      <div class="metric bad"><div class="v">${data.before_score}%</div><div class="k">mutation score before</div></div>
      <div class="metric good"><div class="v">${data.after_score}%</div><div class="k">mutation score after</div></div>
      <div class="metric"><div class="v">${data.survivors_before} → ${data.survivors_after}</div><div class="k">survivors</div></div>
      <div class="metric"><div class="v">${data.equivalent_mutant_ids.length}</div><div class="k">equivalent (unkillable)</div></div>
      <div class="metric ${data.genuine_gap_mutant_ids.length ? 'bad' : 'good'}"><div class="v">${data.genuine_gap_mutant_ids.length}</div><div class="k">genuine gaps remaining</div></div>
    </div>
    <p class="hint">Covered by fallback: ${data.covered_by_fallback.join(', ') || 'none'}. Needs real understanding (uncovered by fallback): ${data.uncovered_by_fallback.join(', ') || 'none'}.</p>
    ${llmHtml}
    <table><thead><tr><th>Mutant</th><th>Operator</th><th>Description</th><th>Status</th></tr></thead><tbody>${rows}</tbody></table>
    <h3 style="font-size:13px;color:#8a96a3;margin-top:14px">Generated tests</h3>
    ${testsHtml}
  `;
}

async function runHunt() {
  const out = document.getElementById('huntOut');
  out.innerHTML = '<p class="hint">Running mutation testing (this spawns a subprocess per mutant — may take 15-30s)…</p>';
  const r = await fetch('/api/hunt?use_llm=true', { method: 'POST' });
  const data = await r.json();
  renderHunt(data);
}

async function loadSweep() {
  const data = await (await fetch('/api/sweep')).json();
  let html = `
    <div class="metric-row">
      <div class="metric bad"><div class="v">${data.before_score}%</div><div class="k">before (28 mutants)</div></div>
      <div class="metric good"><div class="v">${data.fallback_only_after_score}%</div><div class="k">after fallback only</div></div>
  `;
  if ('with_llm_after_score' in data) {
    html += `
      <div class="metric good"><div class="v">${data.with_llm_after_score}%</div><div class="k">after fallback + Qwen</div></div>
      <div class="metric good"><div class="v">+${data.llm_delta_mutants_killed}</div><div class="k">extra mutants Qwen killed</div></div>
    `;
  }
  html += `</div>
    <p class="hint">${data.equivalent_mutant_ids.length} mutant(s) are provably equivalent (unkillable by any test): ${data.equivalent_mutant_ids.join(', ') || 'none'}.
    Fallback covers: ${data.covered_by_fallback.join(', ')}. Needs the LLM path: ${data.uncovered_by_fallback.join(', ') || 'none'}.</p>
  `;
  if (!('with_llm_after_score' in data)) {
    html += '<p class="hint">QWEN_API_KEY was not set when this sweep ran, so only the fallback was measured.</p>';
  }
  document.getElementById('sweepOut').innerHTML = html;
}

document.getElementById('btnHunt').addEventListener('click', runHunt);
init();
