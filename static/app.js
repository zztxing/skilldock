/* ============================================================
   SkillDock — 前端逻辑
   ============================================================ */
(() => {
'use strict';

const $  = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, c =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon = (n, cls = '') => `<svg class="${cls}"><use href="#i-${n}"/></svg>`;
// 智能体徽标：优先使用官方图标，缺失时回退到首字母渐变徽标
function agLogo(a, cls = '') {
  if (a && a.icon) {
    return `<span class="ag-logo ${cls}"><img src="${esc(a.icon)}" alt="${esc(a.name || '')}" draggable="false"></span>`;
  }
  return `<span class="ag-badge ${cls}" style="background:linear-gradient(140deg,${esc(a?.color || '#8895B3')},${esc(a?.color2 || '#B9C6E0')})">${esc(a?.badge || '?')}</span>`;
}
// 智能体名称前的小图标（按 agentId 查官方图标，缺失则回退色点）
function agentMini(s) {
  const a = (S.state && S.state.agents || []).find(x => x.id === s.agentId);
  if (a && a.icon) return `<img class="ap-logo" src="${esc(a.icon)}" alt="" draggable="false">`;
  return `<i class="ap-dot" style="background:${esc(s.agentColor || '#5B7CFA')}"></i>`;
}
const agentPill = (s) => `<span class="agent-pill">${agentMini(s)}${esc(s.agent)}</span>`;

const S = {
  state: null, view: 'dashboard', cat: '', agent: '', q: '', sort: 'name', merge: false,
  market: [], marketSrc: 'skillhub', marketQ: '', defaultAgent: 'workbuddy',
  theme: localStorage.getItem('sd-theme') || 'light',
  detail: null, dragKey: null, busy: false,
};

/* ---------------- API ---------------- */
async function api(path, body) {
  const opt = body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  };
  let r, j;
  try { r = await fetch(path, opt); j = await r.json(); }
  catch (e) { throw new Error('无法连接本地服务，请确认 server.py 正在运行'); }
  if (!j.ok) {
    const e = new Error(j.error || '请求失败');
    e.conflict = !!j.conflict; e.status = r.status;
    throw e;
  }
  return j;
}

function toast(msg, type = 'ok') {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = icon(type === 'ok' ? 'check' : type === 'err' ? 'x' : 'info') + `<span>${esc(msg)}</span>`;
  $('#toastLayer').appendChild(el);
  setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 380); }, 3200);
}

/* ---------------- 通用 UI ---------------- */
function countUp(el, target, dur = 900) {
  if (S.theme === 'nomotion') { el.textContent = target; return; }
  const t0 = performance.now();
  const from = parseInt(el.textContent.replace(/\D/g, ''), 10) || 0;
  const step = (t) => {
    const p = Math.min(1, (t - t0) / dur);
    const e = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(from + (target - from) * e).toLocaleString('en-US');
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function setTheme(t) {
  S.theme = t;
  document.documentElement.dataset.theme = t;
  localStorage.setItem('sd-theme', t);
  $('#themeBtn').innerHTML = icon(t === 'dark' ? 'sun' : 'moon');
  $$('.theme-switch button').forEach(b => b.classList.toggle('active', b.dataset.themeSet === t));
  api('/api/settings', { data: { theme: t, defaultAgent: S.defaultAgent } }).catch(() => {});
}

function switchView(v, push = true) {
  S.view = v;
  $$('.view').forEach(x => x.classList.toggle('active', x.id === 'view-' + v));
  $$('.nav-item').forEach(x => x.classList.toggle('active', x.dataset.view === v));
  const names = {dashboard:'总览', library:'技能库', agents:'智能体', discover:'发现', settings:'设置'};
  $('#crumb').innerHTML = `<span>SkillDock</span>${icon('chevron')}<b>${names[v] || v}</b>`;
  if (push) history.replaceState(null, '', '#' + v);
  window.scrollTo({ top: 0, behavior: 'smooth' });
  if (v === 'settings') loadSettingsData();
}

function openDrawer() { $('#drawer').classList.add('show'); $('#drawerBackdrop').classList.add('show'); }
function closeDrawer() { $('#drawer').classList.remove('show'); $('#drawerBackdrop').classList.remove('show'); }
function openModal() { $('#modal').classList.add('show'); $('#modalBackdrop').classList.add('show'); }
function closeModal() { $('#modal').classList.remove('show'); $('#modalBackdrop').classList.remove('show'); }

function modal({ title, desc, body, okText = '确认', okClass = 'btn-primary', onOk, cancelText = '取消' }) {
  $('#modalHead').innerHTML = `<h3>${esc(title)}</h3>${desc ? `<p>${esc(desc)}</p>` : ''}`;
  $('#modalBody').innerHTML = body || '';
  $('#modalFoot').innerHTML = `<button class="btn btn-ghost" id="mCancel">${esc(cancelText)}</button><button class="btn ${okClass}" id="mOk">${esc(okText)}</button>`;
  $('#mCancel').onclick = closeModal;
  $('#mOk').onclick = async () => {
    const btn = $('#mOk'); btn.disabled = true;
    try { await onOk($('#modalBody')); }
    catch (e) { toast(e.message, 'err'); }
    finally { btn.disabled = false; }
  };
  openModal();
}

/* ---------------- 数据加载 ---------------- */
// 刷新按钮的明显动效：涟漪脉冲 + 旋转光环（busy 由调用方在异步期间保持）
function pulseRefresh(btn) {
  if (!btn) return;
  const r = document.createElement('span');
  r.className = 'rb-ripple'; btn.appendChild(r);
  setTimeout(() => r.remove(), 620);
}
async function loadState(spin = false) {
  const b = $('#refreshBtn');
  if (spin) { pulseRefresh(b); b.classList.add('busy'); }
  try {
    if (spin) await api('/api/scan', {});
    S.state = await api('/api/state');
    renderAll();
    if (spin) toast('已重新扫描本机目录');
  } catch (e) { toast(e.message, 'err'); }
  finally { if (spin) setTimeout(() => b.classList.remove('busy'), 320); }
}

function renderAll() {
  const st = S.state; if (!st) return;
  $('#navSkillCount').textContent = st.stats.total;
  $('#scanTime').textContent = st.scannedAt;
  $('#libCount').textContent = st.stats.total;
  renderDashboard();
  renderSideDrops();
  renderAgentSelects();
  renderLibrary();
  renderAgents();
  renderSettingsLists();
  renderMeta(st.meta);
}

/* ---------------- 安装信息 / 下载目录 ---------------- */
function renderMeta(m) {
  if (!m) return;
  S.meta = m;
  const v = m.version || '2.0.0';
  $('#appVersion').textContent = v;
  $('#appVerTag').textContent = 'v' + v;
  $('#aboutVer').textContent = 'v' + v;
  if ($('#aboutVerBy')) $('#aboutVerBy').textContent = 'v' + v;
  const buildTag = m.platform === 'darwin' ? ' · macOS 桌面版' : (m.frozen ? ' · EXE 安装版' : ' · 源码运行');
  $('#metaVersion').textContent = (m.name || 'SkillDock') + ' v' + v + buildTag;
  $('#metaBuild').textContent = 'build ' + (m.build || '—');
  $('#metaInstall').textContent = m.installDir || '—';
  $('#metaInstall').title = m.installDir || '';
  $('#metaDownload').textContent = m.downloadDir || '—';
  $('#metaDownload').title = m.downloadDir || '';
  api('/api/downloads').then(d => {
    $('#downloadCount').textContent = d.data && d.data.length
      ? `已留存 ${d.data.length} 个下载包` : '从网络安装的技能包会留存在此目录';
  }).catch(() => {});
}

/* ---------------- 总览 ---------------- */
function renderDashboard() {
  const st = S.state;
  countUp($('#heroTotal'), st.stats.total);
  countUp($('#statSkills'), st.stats.total);
  countUp($('#statAgents'), st.stats.agents);
  countUp($('#statFiles'), st.stats.files);
  $('#heroAgents').textContent = st.stats.agents;
  $('#heroAgentBadge').textContent = '+' + st.stats.agents;
  $('#statAgentsSub').textContent = `共配置 ${st.stats.agentsAll} 个`;
  $('#statSize').textContent = fmtSize(st.stats.bytes);
  $('#catCountTag').textContent = st.categories.length + ' 类';
  countUp($('#donutTotal'), st.stats.total);

  // 环形图
  const R = 62, C = 2 * Math.PI * R;
  const cats = st.categories.slice(0, 9);
  const others = st.categories.slice(9).reduce((a, c) => a + c.count, 0);
  if (others) cats.push({name:'其他', count:others, color:'#9AA5BF'});
  let acc = 0;
  const segs = cats.map(c => {
    const len = Math.max(0, (c.count / Math.max(1, st.stats.total)) * C - 3);
    const o = acc; acc += (c.count / Math.max(1, st.stats.total)) * C;
    return {c, len, o};
  });
  $('#donut').innerHTML =
    `<circle cx="80" cy="80" r="${R}" stroke="rgba(130,140,190,.14)" stroke-width="19"/>` +
    segs.map((s, i) => `<circle class="seg" cx="80" cy="80" r="${R}" stroke="${s.c.color}" stroke-width="19"
      stroke-dasharray="0 ${C}" stroke-dashoffset="${-s.o}"
      style="transition:stroke-dasharray .95s cubic-bezier(.22,1,.36,1) ${i * 75}ms"><title>${esc(s.c.name)}: ${s.c.count}</title></circle>`).join('');
  requestAnimationFrame(() => setTimeout(() => {
    $$('#donut .seg').forEach((el, i) => el.setAttribute('stroke-dasharray', `${segs[i].len} ${C}`));
  }, 60));
  $('#legend').innerHTML = cats.slice(0, 8).map((c, i) =>
    `<div class="legend-item" style="animation-delay:${i * 55}ms"><i style="background:${c.color}"></i>
      <span>${esc(c.name)}</span><b>${c.count}</b></div>`).join('');
  const top = st.categories[0] || {name:'—', count:0};
  const avg = st.stats.total ? (st.stats.files / st.stats.total).toFixed(1) : '0';
  $('#chartFoot').innerHTML =
    `<div><b>${top.count}</b><span>技能最多的分类</span><small>${esc(top.name)}</small></div>
     <div><b>${st.stats.agents}</b><span>已接入来源</span><small>共配置 ${st.stats.agentsAll} 个</small></div>
     <div><b>${avg}</b><span>平均文件数</span><small>每个 Skill</small></div>`;

  // 智能体横条
  $('#agentStrip').innerHTML = st.agents.filter(a => a.featured).map(a =>
    `<div class="agent-chip ${a.online ? '' : 'off'}" data-agent="${esc(a.id)}" title="查看 ${esc(a.name)} 的 ${a.count} 个技能">
      ${agLogo(a)}<b>${esc(a.name)}</b><em>${a.count}</em></div>`).join('');
  $$('#agentStrip .agent-chip').forEach(el => el.onclick = () => {
    S.agent = el.dataset.agent; S.q = '';
    $('#agentFilter').value = S.agent; $('#libSearch').value = '';
    switchView('library'); renderLibrary();
  });

  // 活动
  const logs = st.logs || [];
  $('#activityList').innerHTML = logs.length ? logs.map((l, i) =>
    `<div class="act-item" style="animation-delay:${i * 50}ms"><div class="act-ic">${icon(logIcon(l.kind))}</div>
      <div><p>${esc(l.text)}</p><time>${esc(l.t)}</time></div></div>`).join('')
    : `<div class="muted-empty">暂无操作记录，试着推送或安装一个技能吧</div>`;

  // 最近更新
  const recent = [...st.skills].filter(s => s.mtime).sort((a, b) => b.mtime - a.mtime).slice(0, 5);
  $('#recentList').innerHTML = recent.length ? recent.map((s, i) =>
    `<div class="recent-item" data-key="${esc(s.key)}" style="animation:fadeIn .4s var(--ease) both;animation-delay:${i*45}ms">
      <i class="recent-dot" style="background:${s.color}"></i><b>${esc(s.display)}</b><small>${esc(s.mtimeText)}</small></div>`).join('')
    : `<div class="muted-empty">暂无数据</div>`;
  $$('#recentList .recent-item').forEach(el => el.onclick = () => showDetail(el.dataset.key));
}
const logIcon = k => ({delete:'trash',push:'copy',install:'download',market:'spark',config:'settings',restore:'restore'}[k] || 'info');
function fmtSize(n) { return n > 1073741824 ? (n/1073741824).toFixed(2)+' GB' : (n/1048576).toFixed(1)+' MB'; }

/* ---------------- 侧栏投递区 ---------------- */
function renderSideDrops() {
  const list = S.state.agents.filter(a => a.online || a.featured).slice(0, 8);
  $('#sideDrops').innerHTML = list.map(a =>
    `<div class="side-drop" data-target="${esc(a.id)}" title="点击查看 ${esc(a.name)} 的技能，或拖放技能到这里推送">
      ${agLogo(a)}<span class="sd-name">${esc(a.name)}</span><span class="sd-num">${a.count}</span></div>`).join('');
  bindDrops();
}

function bindDrops() {
  $$('.side-drop').forEach(el => {
    // 点击快捷投送项：跳转到该智能体的技能列表
    el.addEventListener('click', () => {
      const id = el.dataset.target;
      if (!id) return;
      S.agent = id; S.q = ''; S.cat = ''; S.merge = false;
      $('#agentFilter').value = id; $('#libSearch').value = '';
      switchView('library'); renderLibrary();
    });
    el.addEventListener('dragover', e => {
      e.preventDefault(); el.classList.add('drop-active');
      const a = S.state.agents.find(x => x.id === el.dataset.target);
      $('#dragHintName').textContent = a ? a.name : el.dataset.target;
      $('#dragHint').classList.add('show');
    });
    el.addEventListener('dragleave', () => { el.classList.remove('drop-active'); $('#dragHint').classList.remove('show'); });
    el.addEventListener('drop', async e => {
      e.preventDefault(); el.classList.remove('drop-active'); $('#dragHint').classList.remove('show');
      const key = S.dragKey || e.dataTransfer.getData('text/plain');
      if (key) await doPush(key, el.dataset.target, false);
    });
  });
}

/* ---------------- 下拉 ---------------- */
function renderAgentSelects() {
  const opts = S.state.agents.map(a => `<option value="${esc(a.id)}">${esc(a.name)} (${a.count})</option>`).join('');
  const af = $('#agentFilter'); const keep = af.value;
  af.innerHTML = `<option value="">全部智能体</option>` + opts;
  af.value = keep;
  ['#marketTarget', '#defaultAgent'].forEach(sel => {
    const el = $(sel); const v = el.value || S.defaultAgent;
    el.innerHTML = opts; el.value = v;
    if (el.value !== v) el.value = 'workbuddy';
  });
  $('#marketTargetNote').textContent = '下载后会自动解压、校验并安装到该目录';
}

/* ---------------- 技能库 ---------------- */
function renderLibrary() {
  const st = S.state;
  const nameCount = {};
  st.skills.forEach(s => { nameCount[s.name] = (nameCount[s.name] || 0) + 1; });
  const dupNames = Object.values(nameCount).filter(n => n > 1).length;
  $('#dupCount').textContent = dupNames;
  $('#mergeBtn').classList.toggle('active', S.merge);
  $('#catChips').innerHTML =
    `<button class="chip ${S.cat === '' ? 'active' : ''}" data-cat="">全部 <em>${st.stats.total}</em></button>` +
    st.categories.map(c => `<button class="chip ${S.cat === c.name ? 'active' : ''}" data-cat="${esc(c.name)}">
      <i style="background:${c.color}"></i>${esc(c.name)} <em>${c.count}</em></button>`).join('');
  $$('#catChips .chip').forEach(b => b.onclick = () => { S.cat = b.dataset.cat; renderLibrary(); });

  let list = st.skills.filter(s => {
    if (S.cat && s.category !== S.cat) return false;
    if (S.agent && s.agentId !== S.agent) return false;
    if (S.q) {
      const q = S.q.toLowerCase();
      if (![s.name, s.display, s.desc, s.fullDesc, s.agent, s.author, s.category, s.descEn]
            .join(' ').toLowerCase().includes(q)) return false;
    }
    return true;
  });
  if (S.merge) {
    // 同名技能只保留一条，优先保留主要智能体上的那份，并标注副本数量
    const featured = Object.fromEntries(st.agents.map(a => [a.id, !!a.featured]));
    const seen = new Set();
    list = [...list].sort((a, b) => (featured[b.agentId] ? 1 : 0) - (featured[a.agentId] ? 1 : 0))
      .filter(s => { if (seen.has(s.name)) return false; seen.add(s.name); return true; })
      .map(s => ({ ...s, dup: nameCount[s.name] || 1 }));
  }
  const cmp = {
    name: (a, b) => a.display.localeCompare(b.display, 'zh'),
    mtime: (a, b) => b.mtime - a.mtime,
    agent: (a, b) => a.agent.localeCompare(b.agent, 'zh') || a.display.localeCompare(b.display, 'zh'),
    category: (a, b) => a.category.localeCompare(b.category, 'zh') || a.display.localeCompare(b.display, 'zh'),
  }[S.sort];
  list.sort(cmp);
  $('#libCount').textContent = list.length;
  $('#libEmpty').hidden = list.length > 0;
  $('#clearSearch').classList.toggle('show', !!S.q);

  $('#skillGrid').innerHTML = list.map((s, i) => skillCard(s, i)).join('');
  $$('#skillGrid .skill-card').forEach(el => {
    const key = el.dataset.key;
    el.onclick = (e) => { if (e.target.closest('.sc-act')) return; showDetail(key); };
    el.draggable = true;
    el.addEventListener('dragstart', e => {
      S.dragKey = key; el.classList.add('dragging');
      e.dataTransfer.effectAllowed = 'copy'; e.dataTransfer.setData('text/plain', key);
    });
    el.addEventListener('dragend', () => {
      el.classList.remove('dragging'); S.dragKey = null;
      $$('.side-drop').forEach(x => x.classList.remove('drop-active'));
      $('#dragHint').classList.remove('show');
    });
    $$('.sc-act', el).forEach(b => b.onclick = async (e) => {
      e.stopPropagation();
      const act = b.dataset.act;
      if (act === 'detail') showDetail(key);
      if (act === 'push') openPushModal(key);
      if (act === 'open') api('/api/open', { key }).catch(err => toast(err.message, 'err'));
      if (act === 'delete') openDeleteModal(key);
    });
  });
}

function skillCard(s, i) {
  const initial = (s.display || s.name || 'S').trim().charAt(0).toUpperCase();
  const grad = `linear-gradient(140deg,${s.color},${shade(s.color, 34)})`;
  return `<article class="skill-card" data-key="${esc(s.key)}" tabindex="0" style="animation-delay:${Math.min(i * 20, 420)}ms">
    <div class="sc-top">
      <div class="sc-icon" style="background:${grad}">${esc(initial)}</div>
      <div class="sc-title"><h4 title="${esc(s.display)}">${esc(s.display)}</h4><small title="${esc(s.name)}">${esc(s.name)}</small></div>
      ${s.dup > 1 ? `<span class="sc-ro" title="已在 ${s.dup} 个智能体上安装">×${s.dup}</span>` : ''}
      ${s.readonly ? '<span class="sc-ro">只读</span>' : ''}
    </div>
    <p class="sc-desc">${esc(s.desc)}</p>
    <div class="sc-meta">
      <span class="cat-pill"><i style="background:${s.color}"></i>${esc(s.category)}</span>
      ${agentPill(s)}
      <span>${s.files} 文件 · ${esc(s.sizeText)}</span>
    </div>
    <div class="sc-actions">
      <button class="sc-act" data-act="detail">${icon('info')} 详情</button>
      <button class="sc-act" data-act="push">${icon('copy')} 推送</button>
      <button class="sc-act" data-act="open">${icon('folder')} 目录</button>
      <button class="sc-act danger" data-act="delete">${icon('trash')} 移除</button>
    </div>
  </article>`;
}
function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const c = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.min(255, v + amt));
  return '#' + c.map(v => v.toString(16).padStart(2, '0')).join('');
}

/* ---------------- 详情抽屉 ---------------- */
async function showDetail(key) {
  openDrawer();
  $('#drawerBody').innerHTML = `<div class="muted-empty">正在读取 SKILL.md…</div>`;
  $('#drawerFoot').innerHTML = '';
  try {
    const j = await api('/api/detail?key=' + encodeURIComponent(key));
    const s = j.skill; S.detail = s;
    const grad = `linear-gradient(140deg,${s.color},${shade(s.color, 34)})`;
    $('#drawerBody').innerHTML = `
      <div class="dt-top"><div class="sc-icon" style="background:${grad}">${esc((s.display||s.name).charAt(0).toUpperCase())}</div>
        <div><h2>${esc(s.display)}</h2><small>${esc(s.name)}</small></div></div>
      <div class="dt-tags">
        <span class="cat-pill"><i style="background:${s.color}"></i>${esc(s.category)}</span>
        ${agentPill(s)}
        ${s.readonly ? '<span class="sc-ro">内置 / 只读</span>' : ''}
        ${s.version ? `<span class="card-tag">v${esc(s.version)}</span>` : ''}
      </div>
      <div class="dt-section"><h4>功能介绍</h4><p class="dt-desc">${esc(s.fullDesc || s.desc)}</p></div>
      <div class="dt-section"><h4>基本信息</h4><div class="dt-kv">
        <span>所在路径</span><b>${esc(s.path)}</b>
        <span>来源智能体</span><b class="kv-agent">${agentMini(s)}${esc(s.agent)}</b>
        <span>文件 / 体积</span><b>${s.files} 个文件 · ${esc(s.sizeText)}</b>
        <span>最近更新</span><b>${esc(s.mtimeText)}</b>
        ${s.author ? `<span>作者</span><b>${esc(s.author)}</b>` : ''}
        ${s.tools ? `<span>允许工具</span><b>${esc(s.tools)}</b>` : ''}
      </div></div>
      ${j.files.length ? `<div class="dt-section"><h4>包含文件</h4><div class="dt-files">${j.files.map(f => `<span class="dt-file">${esc(f)}</span>`).join('')}</div></div>` : ''}
      <div class="dt-section"><h4>SKILL.md 原文</h4><div class="dt-md">${esc(j.markdown)}</div></div>`;
    $('#drawerFoot').innerHTML = `
      <button class="btn btn-primary" id="dtPush">${icon('copy')} 推送到其他智能体</button>
      <button class="btn btn-ghost" id="dtOpen">${icon('folder')} 打开目录</button>
      ${s.readonly ? '' : `<button class="btn btn-ghost" id="dtDel" style="color:var(--red)">${icon('trash')} 移除</button>`}`;
    $('#dtPush').onclick = () => openPushModal(s.key);
    $('#dtOpen').onclick = () => api('/api/open', { key: s.key }).catch(e => toast(e.message, 'err'));
    if ($('#dtDel')) $('#dtDel').onclick = () => openDeleteModal(s.key);
  } catch (e) { $('#drawerBody').innerHTML = `<div class="muted-empty">${esc(e.message)}</div>`; }
}

/* ---------------- 推送 / 删除 / 安装 ---------------- */
async function doPush(key, target, force) {
  const a = S.state.agents.find(x => x.id === target);
  try {
    await api('/api/push', { key, target, force });
    toast(`已推送到 ${a ? a.name : target}`);
    closeModal(); await loadState();
  } catch (e) {
    if (e.conflict) {
      modal({
        title: '目标已存在同名 Skill', desc: '覆盖会用源目录完整替换目标目录，原内容将丢失。',
        body: `<div class="confirm-box">${icon('info')}<p>建议先确认两个版本是否一致，或改用「详情」查看内容后再决定。</p></div>`,
        okText: '仍然覆盖', okClass: 'btn-danger',
        onOk: async () => { await doPush(key, target, true); closeModal(); }
      });
    } else toast(e.message, 'err');
  }
}

function openPushModal(key) {
  const s = S.state.skills.find(x => x.key === key); if (!s) return;
  const opts = S.state.agents.filter(a => a.id !== s.agentId)
    .map(a => `<option value="${esc(a.id)}" ${a.id === S.defaultAgent ? 'selected' : ''}>${esc(a.name)} · ${a.count} 个技能</option>`).join('');
  modal({
    title: '推送 Skill', desc: `把「${s.display}」完整复制到另一个智能体，源文件保持不变。`,
    body: `<div class="modal-field"><label>来源</label><div class="dt-kv"><span>${agentMini(s)}${esc(s.agent)}</span><b>${esc(s.display)}</b></div></div>
      <div class="modal-field"><label>目标智能体</label><select id="pushTarget" class="select">${opts}</select></div>`,
    okText: '开始推送', onOk: async () => {
      const t = $('#pushTarget').value;
      if (!t) throw new Error('请选择目标智能体');
      await doPush(key, t, false);
    }
  });
}

function openDeleteModal(key) {
  const s = S.state.skills.find(x => x.key === key); if (!s) return;
  modal({
    title: '移除这个 Skill？', desc: `${s.display} · 来自 ${s.agent}`,
    body: `<div class="confirm-box">${icon('shield')}<p>不会永久删除：目录会移动到 SkillDock 的本地回收站，随时可在「设置 → 回收站」里恢复。</p></div>
      <div class="modal-field"><label>所在路径</label><div class="dt-file" style="display:block;word-break:break-all">${esc(s.path)}</div></div>`,
    okText: '移入回收站', okClass: 'btn-danger',
    onOk: async () => {
      await api('/api/delete', { key });
      toast('已移入回收站'); closeModal(); closeDrawer(); await loadState();
    }
  });
}

function openLocalInstall() {
  const opts = S.state.agents.map(a => `<option value="${esc(a.id)}" ${a.id === S.defaultAgent ? 'selected' : ''}>${esc(a.name)}</option>`).join('');
  modal({
    title: '从本地安装', desc: '选择一个含 SKILL.md 的文件夹、本地 ZIP，或远程 ZIP 链接。',
    body: `<div class="modal-field"><label>来源类型</label><select id="liKind" class="select">
        <option value="dir">本地文件夹</option><option value="zip">本地 ZIP 包</option><option value="url">远程 ZIP 链接</option></select></div>
      <div class="modal-field"><label>路径 / 链接</label><input id="liValue" class="text-input" placeholder="D:\\AI\\skills\\my-skill"></div>
      <div class="modal-field"><label>安装后的目录名（可选）</label><input id="liName" class="text-input" placeholder="留空则自动推断"></div>
      <div class="modal-field"><label>安装到</label><select id="liTarget" class="select">${opts}</select></div>`,
    okText: '安装', onOk: async () => {
      const v = $('#liValue').value.trim(); if (!v) throw new Error('请填写路径');
      await doInstall({source: $('#liKind').value, value: v, name: $('#liName').value.trim(),
                       target: $('#liTarget').value, force: false});
    }
  });
}

async function doInstall(payload) {
  try {
    await api('/api/install', payload);
    toast('安装完成，已更新技能库'); closeModal(); await loadState();
  } catch (e) {
    if (e.conflict) {
      modal({ title: '目标已存在同名 Skill', desc: '是否覆盖现有目录？',
        body: `<div class="confirm-box">${icon('info')}<p>覆盖会删除目标目录的原有内容。</p></div>`,
        okText: '覆盖安装', okClass: 'btn-danger',
        onOk: async () => { await doInstall({...payload, force: true}); closeModal(); } });
    } else toast(e.message, 'err');
  }
}

/* ---------------- 智能体管理 ---------------- */
let agentEdits = {};
function renderAgents() {
  const list = S.state.agents;
  agentEdits = {};
  const card = (a) => {
    const p0 = (a.paths || [])[0] || a.install_to || '';
    return `<div class="agent-card" data-id="${esc(a.id)}">
      <div class="agent-card-top">
        ${agLogo(a)}
        <div class="ag-identity" data-act="view"><h4>${esc(a.name)}</h4><small>${esc(a.desc || '')}</small></div>
        <div class="ag-count"><b>${a.count}</b><span>SKILLS</span></div>
      </div>
      <div class="ag-status ${a.online ? 'on' : 'off'}"><i></i>${a.online ? '目录已就绪' : '目录尚未创建 / 未检测到'}
        ${a.online ? '' : `<button class="ag-default" data-act="mkdir" style="margin-left:auto">${icon('plus')} 一键创建</button>`}</div>
      <div class="ag-path"><input data-field="path" value="${esc(p0)}" spellcheck="false">
        <button class="icon-btn" data-act="open" title="打开目录">${icon('folder')}</button></div>
      <div class="ag-foot">
        <small>${esc(a.pathText.length > 52 ? a.pathText.slice(0, 52) + '…' : a.pathText)}</small>
        <button class="ag-default ${a.id === S.defaultAgent ? 'on' : ''}" data-act="default">${icon(a.id === S.defaultAgent ? 'check' : 'plus')} ${a.id === S.defaultAgent ? '默认目标' : '设为默认'}</button>
      </div></div>`;
  };
  const f = list.filter(a => a.featured), o = list.filter(a => !a.featured);
  $('#agentGridFeatured').innerHTML = f.map(card).join('');
  $('#agentGridOther').innerHTML = o.map(card).join('');
  $('#featuredCount').textContent = f.length + ' 个';
  $('#otherCount').textContent = o.length + ' 个';
  $$('.agent-card').forEach(el => {
    const id = el.dataset.id;
    $('input[data-field="path"]', el).oninput = e => { agentEdits[id] = e.target.value.trim(); };
    $$('[data-act]', el).forEach(b => b.onclick = async () => {
      if (b.dataset.act === 'view') {
        S.agent = id; S.q = ''; S.cat = ''; S.merge = false;
        $('#agentFilter').value = id; $('#libSearch').value = '';
        switchView('library'); renderLibrary();
      }
      if (b.dataset.act === 'open') {
        const a = list.find(x => x.id === id);
        api('/api/open', { path: a.paths[0] }).catch(e => toast(e.message, 'err'));
      }
      if (b.dataset.act === 'mkdir') {
        api('/api/mkdir', { agent: id })
          .then(async () => { toast('目录已创建，现在可以推送技能到这里了'); await loadState(true); })
          .catch(e => toast(e.message, 'err'));
      }
      if (b.dataset.act === 'default') {
        S.defaultAgent = id;
        $('#marketTarget').value = id; $('#defaultAgent').value = id;
        api('/api/settings', {data:{theme:S.theme, defaultAgent:id}}).catch(()=>{});
        toast(`默认安装目标已设为 ${list.find(x=>x.id===id).name}`);
        renderAgents();
      }
    });
  });
}

async function saveAgents() {
  const agents = JSON.parse(JSON.stringify(S.state.agents));
  Object.entries(agentEdits).forEach(([id, p]) => {
    const a = agents.find(x => x.id === id);
    if (a && p) { a.paths = [p]; a.install_to = p; }
  });
  try { await api('/api/agents', { agents }); toast('适配器配置已保存并重新扫描'); await loadState(true); }
  catch (e) { toast(e.message, 'err'); }
}

async function discoverLocal() {
  const p = $('#discoverPanel'); p.hidden = false;
  p.innerHTML = '<div class="muted-empty">正在扫描主目录…</div>';
  try {
    const j = await api('/api/discover-local', {});
    const d = j.data || [];
    p.innerHTML = `<h4>发现 ${d.length} 个尚未接管的 Skill 目录</h4>` + (d.length ? d.map(x =>
      `<div class="dp-row"><code>${esc(x.path)}</code><b>${x.count} 个</b>
        <button class="btn btn-ghost" data-add="${esc(x.path)}" style="height:28px;padding:0 12px;font-size:10.5px">接入到…</button></div>`).join('')
      : '<div class="muted-empty">没有发现新的目录，当前配置已覆盖本机主要来源。</div>');
    $$('[data-add]', p).forEach(b => b.onclick = () => {
      const path = b.dataset.add;
      const opts = S.state.agents.map(a => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('');
      modal({ title: '把目录接入到智能体', desc: path,
        body: `<div class="modal-field"><label>追加到哪个适配器</label><select id="addTo" class="select">${opts}</select></div>`,
        okText: '接入', onOk: async () => {
          const agents = JSON.parse(JSON.stringify(S.state.agents));
          const a = agents.find(x => x.id === $('#addTo').value);
          if (a.paths.includes(path)) throw new Error('该路径已在配置中');
          a.paths.push(path);
          await api('/api/agents', { agents });
          toast('已接入，正在重新扫描'); closeModal(); await loadState(true);
          setTimeout(discoverLocal, 400);
        }});
    });
  } catch (e) { p.innerHTML = `<div class="muted-empty">${esc(e.message)}</div>`; }
}

/* ---------------- 发现 / 市场 ---------------- */
async function marketSearch(q) {
  S.marketQ = q;
  const grid = $('#marketGrid');
  $('#marketStatus').innerHTML = `${icon('refresh')} 正在检索 ${S.marketSrc === 'github' ? 'GitHub' : 'SkillHub'}…`;
  grid.innerHTML = '';
  try {
    let data;
    if (S.marketSrc === 'featured') {
      data = {ok:true, items: FEATURED_LOCAL, source:'featured'};
    } else {
      const j = await api(`/api/market/search?q=${encodeURIComponent(q)}&source=${S.marketSrc}&limit=24`);
      data = j.data;
    }
    S.market = data.items || [];
    $('#marketStatus').innerHTML = data.ok === false
      ? `${icon('info')} ${esc(data.error || '网络不可用')} · 已切换到离线精选资源`
      : `${icon('check')} 找到 ${S.market.length} 个结果 · ${data.source === 'github' ? 'GitHub 公开仓库' : 'SkillHub 社区'}`;
    renderMarket();
  } catch (e) { $('#marketStatus').innerHTML = `${icon('x')} ${esc(e.message)}`; }
}

const FEATURED_LOCAL = [
  {slug:'', source:'github', repo:'anthropics/skills', name:'Anthropic 官方 Skills',
   desc:'官方示例技能集合：文档处理、PDF、前端设计、MCP 构建等，适合作为编写自己 Skill 的模板参考。', stars:'官方', downloads:0, owner:'anthropics', homepage:'https://github.com/anthropics/skills', default_branch:'main'},
  {slug:'', source:'github', repo:'ComposioHQ/awesome-claude-skills', name:'Awesome Claude Skills',
   desc:'社区维护的 Claude Skills 精选清单，按场景分类，适合按图索骥找灵感。', stars:'精选', downloads:0, owner:'ComposioHQ', homepage:'https://github.com/ComposioHQ/awesome-claude-skills', default_branch:'main'},
];

function renderMarket() {
  $('#marketGrid').innerHTML = S.market.map((m, i) => {
    const gh = m.source === 'github';
    return `<div class="market-card" style="animation-delay:${Math.min(i*35, 400)}ms" data-idx="${i}">
      <div class="mc-top"><div class="mc-icon ${gh ? 'github' : ''}">${esc((m.name||'S').charAt(0).toUpperCase())}</div>
        <h4 title="${esc(m.name)}">${esc(m.name)}</h4><span class="mc-src">${gh ? 'GITHUB' : 'SKILLHUB'}</span></div>
      <p class="mc-desc">${esc(m.desc || '暂无介绍')}</p>
      <div class="mc-stats">
        ${m.downloads ? `<span>${icon('download')} ${Number(m.downloads).toLocaleString()} 下载</span>` : ''}
        ${m.stars ? `<span>${icon('spark')} ${esc(m.stars)}</span>` : ''}
        ${m.owner ? `<span>${icon('box')} ${esc(m.owner)}</span>` : ''}
        ${m.category ? `<span>${icon('filter')} ${esc(m.category)}</span>` : ''}
      </div>
      <div class="mc-foot"><small>${esc((m.homepage||'').replace(/^https?:\/\//,'').slice(0,30))}</small>
        <button class="btn btn-primary" data-install="${i}">${icon('download')} 一键安装</button></div></div>`;
  }).join('') || `<div class="empty" style="grid-column:1/-1"><div class="empty-orb"></div><h3>没有搜到相关资源</h3><p>换个关键词，或切换到另一个来源试试。</p></div>`;
  $$('#marketGrid [data-install]').forEach(b => b.onclick = () => installMarket(Number(b.dataset.install), b));
}

async function installMarket(idx, btn) {
  const item = S.market[idx]; if (!item) return;
  const target = $('#marketTarget').value;
  const orig = btn.innerHTML;
  btn.disabled = true; btn.innerHTML = `<span class="spin-ring"></span> 下载中…`;
  const payload = {item: {...item, slug: item.slug || item.repo || item.name}, target, force:false};
  try {
    await api('/api/market/install', payload);
    toast(`「${item.name}」已安装到 ${S.state.agents.find(a=>a.id===target)?.name || target}`);
    await loadState();
    btn.innerHTML = `${icon('check')} 已安装`; btn.style.background = 'linear-gradient(110deg,#12B79A,#4BD6A8)';
  } catch (e) {
    btn.disabled = false; btn.innerHTML = orig;
    if (e.conflict) {
      modal({title:'目标已存在同名 Skill', desc:'是否覆盖？',
        body:`<div class="confirm-box">${icon('info')}<p>覆盖会删除目标目录原有内容。</p></div>`,
        okText:'覆盖安装', okClass:'btn-danger',
        onOk: async()=>{ await api('/api/market/install', {...payload, force:true}); toast('覆盖安装完成'); closeModal(); await loadState(); }});
    } else toast(e.message, 'err');
  }
}

/* ---------------- 设置 ---------------- */
async function loadSettingsData() { renderSettingsLists(); }
async function renderSettingsLists() {
  renderSettingsAgents();
  try {
    const [bk, lg] = await Promise.all([api('/api/backups'), api('/api/logs')]);
    const bs = bk.data || [], ls = lg.data || [];
    $('#backupTag').textContent = bs.length + ' 项';
    $('#backupList').innerHTML = bs.length ? bs.map(x =>
      `<div class="bk-row"><div class="bk-ic">${icon('trash')}</div>
        <div class="bk-info"><b>${esc(x.name)}</b><small>${esc(x.agent)} · ${esc(x.at)} · ${esc(x.from)}</small></div>
        <button class="btn btn-ghost" data-restore="${esc(x.id)}" style="height:30px;padding:0 12px;font-size:10.5px">${icon('restore')} 恢复</button>
        <button class="icon-btn" data-purge="${esc(x.id)}" style="width:30px;height:30px" title="永久删除">${icon('x')}</button></div>`).join('')
      : '<div class="muted-empty">回收站是空的 · 被移除的技能会先放到这里</div>';
    $$('[data-restore]').forEach(b => b.onclick = async () => {
      try { await api('/api/restore', {id:b.dataset.restore}); toast('已恢复到原位置'); await loadState(); renderSettingsLists(); }
      catch(e){ toast(e.message,'err'); }
    });
    $$('[data-purge]').forEach(b => b.onclick = () => modal({
      title:'永久删除这个备份？', desc:'此操作不可撤销。', body:`<div class="confirm-box">${icon('x')}<p>备份目录将从磁盘上彻底删除。</p></div>`,
      okText:'永久删除', okClass:'btn-danger',
      onOk: async()=>{ await api('/api/purge',{id:b.dataset.purge}); toast('已永久删除'); closeModal(); renderSettingsLists(); }}));
    $('#logList').innerHTML = ls.length ? ls.map(x =>
      `<div class="log-row"><div class="log-ic">${icon(logIcon(x.kind))}</div>
        <div class="log-info"><b>${esc(x.text)}</b><small>${esc(x.t)}</small></div></div>`).join('')
      : '<div class="muted-empty">暂无操作日志</div>';
  } catch(e) { /* 静默 */ }
}

// 设置页：已接入智能体概览（图标 / 状态 / 数量 / 默认目标）
function renderSettingsAgents() {
  const box = $('#setAgentsList'); if (!box) return;
  const list = (S.state && S.state.agents || []).filter(a => a.online || a.featured);
  box.innerHTML = list.length ? list.map(a => `
    <div class="sa-item" data-goto="agents" title="前往智能体页面管理">
      ${agLogo(a)}
      <div class="sa-info"><b>${esc(a.name)}</b><small class="${a.online ? 'on' : ''}">${a.online ? '目录已就绪' : '尚未创建 / 未检测'}</small></div>
      <span class="sa-count">${a.count}</span>
      ${a.id === S.defaultAgent ? '<span class="sa-default">默认目标</span>' : ''}
    </div>`).join('') : '<div class="muted-empty">暂无已接入的智能体</div>';
}

/* ---------------- 事件绑定 ---------------- */
function bind() {
  // 导航
  $('#nav').onclick = e => { const b = e.target.closest('.nav-item'); if (b) switchView(b.dataset.view); };
  document.addEventListener('click', e => {
    const g = e.target.closest('[data-goto]'); if (g) switchView(g.dataset.goto);
    const btn = e.target.closest('.btn');
    if (btn && !btn.classList.contains('no-ripple')) ripple(btn, e);
  });
  $('#brandBtn').onclick = () => switchView('dashboard');

  // 主题 / 刷新
  $('#themeBtn').onclick = () => setTheme(S.theme === 'dark' ? 'light' : 'dark');
  $$('.theme-switch button').forEach(b => b.onclick = () => setTheme(b.dataset.themeSet));
  $('#refreshBtn').onclick = () => loadState(true);
  $('#motionToggle').onclick = () => {
    const on = $('#motionToggle').classList.toggle('on');
    document.body.classList.toggle('no-motion', !on);
    localStorage.setItem('sd-motion', on ? '1' : '0');
  };

  // 搜索
  $('#globalSearch').onkeydown = e => {
    if (e.key === 'Enter') { S.q = e.target.value.trim(); $('#libSearch').value = S.q; switchView('library'); renderLibrary(); }
  };
  $('#libSearch').oninput = e => { S.q = e.target.value.trim(); renderLibrary(); };
  $('#clearSearch').onclick = () => { $('#libSearch').value=''; S.q=''; renderLibrary(); };
  $('#agentFilter').onchange = e => { S.agent = e.target.value; renderLibrary(); };
  $('#sortBy').onchange = e => { S.sort = e.target.value; renderLibrary(); };
  $('#mergeBtn').onclick = () => { S.merge = !S.merge; renderLibrary(); };
  $('#resetFilter').onclick = $('#emptyReset').onclick = (e) => {
    pulseRefresh(e && e.currentTarget && e.currentTarget.id === 'resetFilter' ? e.currentTarget : $('#resetFilter'));
    S.q=''; S.cat=''; S.agent=''; S.sort='name';
    $('#libSearch').value=''; $('#agentFilter').value=''; $('#sortBy').value='name'; renderLibrary();
  };
  document.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); $('#globalSearch').focus(); }
    if (e.key === 'Escape') { closeDrawer(); closeModal(); }
  });

  // 抽屉 / 模态
  $('#drawerClose').onclick = closeDrawer;
  $('#drawerBackdrop').onclick = closeDrawer;
  $('#modalBackdrop').onclick = closeModal;

  // 库 / 智能体
  $('#localInstallBtn').onclick = openLocalInstall;
  $('#saveAgentsBtn').onclick = saveAgents;
  $('#discoverLocalBtn').onclick = discoverLocal;
  $('#defaultAgent').onchange = e => {
    S.defaultAgent = e.target.value; $('#marketTarget').value = e.target.value;
    api('/api/settings', {data:{theme:S.theme, defaultAgent:S.defaultAgent}}).catch(()=>{});
    renderAgents(); toast('默认安装目标已更新');
  };

  // 发现
  $('#marketBtn').onclick = () => marketSearch($('#marketInput').value.trim());
  $('#marketInput').onkeydown = e => { if (e.key === 'Enter') marketSearch(e.target.value.trim()); };
  $$('.source-chip').forEach(b => b.onclick = () => {
    $$('.source-chip').forEach(x => x.classList.remove('active')); b.classList.add('active');
    S.marketSrc = b.dataset.src;
    marketSearch($('#marketInput').value.trim() || (S.marketSrc === 'github' ? 'claude skills' : ''));
  });
  $$('#quickTerms button').forEach(b => b.onclick = () => { $('#marketInput').value = b.dataset.q; marketSearch(b.dataset.q); });
  $('#localInstallGo').onclick = () => {
    const v = $('#localValue').value.trim(); if (!v) { toast('请填写路径或链接','err'); return; }
    doInstall({source:$('#localKind').value, value:v, name:$('#localName').value.trim(),
               target:$('#marketTarget').value, force:false});
  };
  $('#reloadLogs').onclick = renderSettingsLists;

  // 安装信息 / 下载目录
  const openDir = p => { if (p) api('/api/open', { path: p }).catch(e => toast(e.message, 'err')); };
  $('#openInstall').onclick = () => openDir(S.meta && S.meta.installDir);
  $('#openDownload').onclick = () => openDir(S.meta && S.meta.downloadDir);
  // 检查 GitHub 最新版本
  const openExternal = url => {
    if (DT && DT.openExternal) return DT.openExternal(url);
    window.open(url, '_blank', 'noopener');
  };
  const showUpdate = r => {
    const row = $('#updateRow'); if (!row) return;
    row.hidden = false;
    $('#updateLatest').textContent = r.latest || '—';
    const msg = $('#updateMsg');
    if (r.error) { msg.textContent = r.error; msg.className = 'update-msg err'; $('#openRelease').hidden = false; }
    else if (r.hasUpdate) {
      msg.textContent = '发现新版本，点击下方前往下载';
      msg.className = 'update-msg new';
      $('#openRelease').hidden = false;
    } else {
      msg.textContent = r.latest ? '已是最新版本' : '暂无发布信息';
      msg.className = 'update-msg ok';
      $('#openRelease').hidden = false;
    }
    $('#openRelease').onclick = () => openExternal(r.asset || r.page);
  };
  $('#checkUpdate').onclick = async () => {
    const b = $('#checkUpdate');
    b.disabled = true; const old = b.textContent; b.textContent = '检查中…';
    try { showUpdate(await api('/api/update/check', {})); toast('更新检查完成'); }
    catch (e) { toast(e.message, 'err'); }
    finally { b.disabled = false; b.textContent = old; }
  };
  $('#openRelease').onclick = () => openExternal('https://github.com/zztxing/skilldock/releases/latest');
  $('#quitApp').onclick = () => modal({
    title: '退出 SkillDock', desc: DT && DT.isDesktop ? '软件窗口将关闭，本地服务同步停止。' : '本地服务将停止，关闭本页面即可。下次从桌面图标重新启动。',
    okText: '确认退出',
    onOk: async () => {
      if (DT && DT.isDesktop) { await DT.quit(); return; }
      await api('/api/quit', {});
      closeModal();
      toast('本地服务已停止');
    }
  });
  $('#saveDownloadDir').onclick = async () => {
    const raw = $('#downloadDirInput').value.trim();
    if (!raw) { toast('请填写新的下载目录绝对路径', 'err'); return; }
    try {
      const r = await api('/api/settings', {
        data: { theme: S.theme, defaultAgent: S.defaultAgent, downloadDir: raw }
      });
      if (S.meta) S.meta.downloadDir = r.downloadDir;
      $('#downloadDirInput').value = '';
      renderMeta(S.meta);
      toast('下载目录已更新');
    } catch (e) { toast(e.message, 'err'); }
  };
}

function ripple(btn, e) {
  const r = document.createElement('span'); r.className = 'ripple';
  const rect = btn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height) * 1.1;
  r.style.width = r.style.height = size + 'px';
  r.style.left = (e.clientX - rect.left - size/2) + 'px';
  r.style.top = (e.clientY - rect.top - size/2) + 'px';
  btn.appendChild(r); setTimeout(() => r.remove(), 620);
}

/* ---------------- 桌面软件设置 ---------------- */
const DT = window.skilldockDesktop || null;
let _deskSettings = null;

async function initDesktop() {
  if (!DT || !DT.isDesktop) return;
  document.body.classList.add('desktop');
  try {
    const [meta, prefs] = await Promise.all([DT.meta(), DT.getSettings()]);
    _deskSettings = (prefs && prefs.data) || prefs || {};
    S.meta = Object.assign({}, S.meta || {}, {
      installDir: meta.installDir, downloadDir: meta.downloadDir,
      version: meta.version, desktop: true,
    });
    const ver = 'v' + (meta.version || '2.0.0');
    const set = (id, v) => { const el = $(id); if (el) el.checked = !!v; };
    set('#prefAutoLaunch', _deskSettings.autoLaunch);
    set('#prefTray', _deskSettings.minimizeToTray !== false);
    set('#prefStartMin', _deskSettings.startMinimized);
    set('#prefAutoScan', _deskSettings.autoScan !== false);
    set('#prefAnim', _deskSettings.animations !== false);
    set('#prefUpdate', _deskSettings.checkUpdates !== false);
    $('#deskVerTag').textContent = ver;
    $('#deskInstall').textContent = meta.installDir || '—';
    $('#deskDownload').textContent = meta.downloadDir || '—';
    $('#deskInstall').title = meta.installDir || '';
    $('#deskDownload').title = meta.downloadDir || '';
    $('#appVersion').textContent = meta.version || '2.0.0';
    if ($('#aboutVerBy')) $('#aboutVerBy').textContent = 'v' + (meta.version || '2.0.0');
    // 动效开关即时生效
    if (_deskSettings.animations === false) document.body.classList.add('no-motion');
  } catch (e) { console.warn('桌面设置读取失败', e); }

  const updateScanInfo = (autoScan) => {
    const el = $('#deskScanInfo'); if (!el) return;
    const on = autoScan !== false;
    el.textContent = on
      ? '下次启动将重新扫描 · 也可随时手动刷新'
      : '已关闭自动扫描，启动仅加载上次结果 · 可随时手动刷新';
  };
  updateScanInfo(_deskSettings.autoScan);

  const bindToggle = (id, key, after) => {
    const el = $(id); if (!el) return;
    el.onchange = async () => {
      try {
        const patch = {}; patch[key] = el.checked;
        const r = await DT.setSettings(patch);
        if (r && r.data) _deskSettings = r.data;
        if (after) after(el.checked);
        toast('设置已保存', 'ok');
      } catch (e) { toast('保存失败：' + e.message, 'err'); }
    };
  };
  bindToggle('#prefAutoLaunch', 'autoLaunch', v => toast(v ? '开机自启已开启' : '开机自启已关闭'));
  bindToggle('#prefTray', 'minimizeToTray');
  bindToggle('#prefStartMin', 'startMinimized');
  bindToggle('#prefAutoScan', 'autoScan', v => updateScanInfo(v));
  bindToggle('#prefAnim', 'animations', v => {
    document.body.classList.toggle('no-motion', !v);
    $('#motionToggle').classList.toggle('on', v);
  });
  bindToggle('#prefUpdate', 'checkUpdates');

  // 立即刷新技能：不受"启动自动扫描"开关影响，点一次就强制重扫并刷新界面
  if ($('#deskScanNow')) $('#deskScanNow').onclick = async (e) => {
    const btn = e.currentTarget;
    if (btn.disabled) return;
    btn.disabled = true; btn.classList.add('busy'); pulseRefresh(btn);
    try {
      await api('/api/scan', {});
      S.state = await api('/api/state');
      renderAll();
      toast('已重新扫描本机技能', 'ok');
    } catch (err) { toast('刷新失败：' + err.message, 'err'); }
    finally { btn.disabled = false; setTimeout(() => btn.classList.remove('busy'), 320); }
  };

  if ($('#deskOpenInstall')) $('#deskOpenInstall').onclick = () => DT.openPath(_deskSettings && _deskSettings.installDir || (S.meta && S.meta.installDir));
  if ($('#deskChooseDownload')) $('#deskChooseDownload').onclick = async () => {
    const r = await DT.selectDir();
    if (!r || !r.ok) return;
    await DT.setSettings({ downloadDir: r.path });
    $('#deskDownload').textContent = r.path; $('#deskDownload').title = r.path;
    // 同步给后端
    api('/api/settings', { data: { theme: S.theme, defaultAgent: S.defaultAgent, downloadDir: r.path } }).catch(() => {});
    toast('下载目录已更改', 'ok');
  };
  if ($('#deskRestart')) $('#deskRestart').onclick = () => modal({
    title: '重启软件', desc: '保存当前状态并重新启动 SkillDock。', okText: '立即重启', onOk: () => DT.restart()
  });
  if ($('#deskQuit')) $('#deskQuit').onclick = () => modal({
    title: '退出软件', desc: '本地服务将停止，软件窗口将关闭。', okText: '确认退出', onOk: () => DT.quit()
  });
}

/* ---------------- 启动 ---------------- */
async function init() {
  // 国际化：从 localStorage / 后端设置恢复语言，启动 DOM 自动翻译
  try {
    const I = window.SD_I18N;
    if (I) {
      let lang = I.detect();
      try {
        const cfg = await api('/api/settings');
        if (cfg.data && cfg.data.lang && ['zh-CN','en','zh-TW'].includes(cfg.data.lang)) lang = cfg.data.lang;
      } catch (e) {}
      I.setLang(lang, false);
      I.observe();
      $$('#langSwitch [data-lang-active]').forEach(b => b.onclick = () => {
        I.setLang(b.dataset.langActive);
        if (S.state) { renderAll(); marketSearch(S.marketQ || ''); }
      });
      window.sdLangChanged = () => { if (S.state) { renderAll(); } };
    }
  } catch (e) { console.warn('i18n init failed', e); }
  setTheme(S.theme);
  if (localStorage.getItem('sd-motion') === '0') {
    $('#motionToggle').classList.remove('on'); document.body.classList.add('no-motion');
  }
  $('#quickTerms').innerHTML = ['PDF 处理','Excel 表格','前端设计','视频剪辑','数据分析','PPT 生成','网页抓取','自动写作']
    .map(q => `<button data-q="${esc(q)}">${esc(q)}</button>`).join('');
  bind();
  await initDesktop();
  const hash = location.hash.replace('#','');
  if (['dashboard','library','agents','discover','settings'].includes(hash)) switchView(hash, false);
  try {
    const cfg = await api('/api/settings');
    if (cfg.data && cfg.data.defaultAgent) S.defaultAgent = cfg.data.defaultAgent;
    if (cfg.data && cfg.data.theme && !localStorage.getItem('sd-theme')) setTheme(cfg.data.theme);
  } catch(e) {}
  await loadState();
  marketSearch('');
}

init();
})();
