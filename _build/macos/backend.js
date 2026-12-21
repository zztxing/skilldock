/* SkillDock macOS - 零依赖本地后端（Node.js 版，等价移植自 server.py）
 * 监听 127.0.0.1 随机端口，供 Electron 渲染进程通过 HTTP API 访问。
 * 不依赖 Python、不依赖任何 npm 第三方包。
 */
'use strict';
const http = require('http');
const https = require('https');
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { execFile, spawn } = require('child_process');

const UPDATE_REPO_DEFAULT = 'zztxing/skilldock';
const SKILLHUB_SEARCH = 'https://api.skillhub.cn/api/v1/search';
const SKILLHUB_DOWNLOAD = 'https://api.skillhub.cn/api/v1/download';
const SKILLHUB_COS = 'https://skillhub-1388575217.cos.ap-guangzhou.myqcloud.com/skills/{slug}.zip';
const GITHUB_SEARCH = 'https://api.github.com/search/repositories';

const CATEGORY_RULES = [
  ['视频与影像', ['chatcut', 'capcut', '剪映', 'video', '影片', '分镜', 'storyboard', 'short-drama',
    '短剧', 'lipsync', 'digital-human', '虚拟人', 'transcription', '字幕', 'voice', '配音',
    'music', '配乐', 'multicam', 'screen-recorder', '录屏', 'motion-graphics', 'pixel',
    'pv', 'cinematic', 'blender', 'after-effects', 'photoshop']],
  ['金融与投资', ['stock', '股票', '财报', '投资', 'filing', 'buffett', '估值', '复盘', '选股',
    'finance', 'trading', '板块', '基金', '宏观', 'capital']],
  ['内容创作', ['wechat', '公众号', '微信', 'copywriting', '文案', 'script', '脚本', 'writing',
    'report', '研报', '文章', '小红书', 'picpost', '卡片', 'story', '小说', 'bookwriter']],
  ['电商与营销', ['amazon', '电商', 'ecommerce', '商品图', 'listing', 'brand', '品牌', '包装',
    'packaging', 'competitor', '竞品', '营销', 'ugc', 'ad-guide', 'aplus', 'detail-long-image']],
  ['设计与视觉', ['design', 'ui', 'ux', '视觉', '设计', 'image-gen', '出图', 'poster', '海报',
    'illustration', 'handdrawn', 'atlas', 'style', '配色', 'figma', '3d', 'render']],
  ['办公与文档', ['docx', 'pdf', 'xlsx', 'sheet', 'excel', 'ppt', 'office', '文档', '表格',
    'mindmap', 'xmind', '脑图', 'presentation', 'slides', 'email', '邮件', 'doc']],
  ['开发与工程', ['code', 'dev', 'engineering', 'github', 'mcp', 'api', 'cli', 'sdk', 'debug',
    'test', 'deploy', 'frontend', 'backend', 'refactor', 'automation', 'agent', 'skill-creator',
    'plugin', 'workflow', 'browser', 'scrape', 'crawler']],
  ['数据与 AI', ['data', '数据', 'llm', 'model', 'ai-', 'machine-learning', 'analysis', '分析',
    'search', '检索', 'knowledge', '知识库', 'rag', 'embedding']],
  ['系统与效率', ['system', '系统', 'security', '安全', 'backup', '备份', 'sync', '同步',
    'monitor', '监控', 'cron', '定时任务', 'file', '文件', 'cleanup', '效率']],
];
const CATEGORY_MAP = {
  engineering: '开发与工程', finance: '金融与投资', 'office-efficiency': '办公与文档',
  content: '内容创作', design: '设计与视觉', video: '视频与影像',
  ecommerce: '电商与营销', data: '数据与 AI', productivity: '系统与效率',
  development: '开发与工程', writing: '内容创作', marketing: '电商与营销',
};
const CATEGORY_COLORS = {
  '视频与影像': '#7C5CFF', '金融与投资': '#F0553D', '内容创作': '#2F7BFF',
  '电商与营销': '#FF9A3D', '设计与视觉': '#B45CFF', '办公与文档': '#00A9B7',
  '开发与工程': '#4D6BFE', '数据与 AI': '#12A87A', '系统与效率': '#8895B3',
  '其他': '#9AA5BF',
};
const FEATURED = [
  { slug: '', name: 'Anthropic 官方 Skills', desc: '官方示例技能集合：文档处理、PDF、前端设计等，适合作为模板参考。',
    category: 'office', source: 'github', repo: 'anthropics/skills', stars: '官方', downloads: 0 },
  { slug: '', name: 'Awesome Claude Skills', desc: '社区维护的 Claude Skills 精选清单，覆盖大量实用场景。',
    category: 'collection', source: 'github', repo: 'ComposioHQ/awesome-claude-skills', stars: '精选', downloads: 0 },
];
const SKIP_DIRS = new Set(['node_modules', '.git', '__pycache__', '.venv', 'venv', 'dist', 'build']);

function start(opts) {
  const APP_VERSION = opts.version || '2.6.0';
  const BUILD_DATE = opts.build || '';
  const APP_HOME = opts.homeDir;
  const APP_DIR = opts.appDir;
  const HOME = os.homedir();
  const UA = `SkillDock/${APP_VERSION} (+local skill manager)`;
  const DATA = path.join(APP_HOME, 'data');
  const BACKUP_DIR = path.join(DATA, 'backup');
  const CACHE_DIR = path.join(DATA, 'cache');
  const CONFIG_FILE = path.join(APP_HOME, 'agents.json');
  const VERSION_FILE = path.join(APP_HOME, 'VERSION.json');
  const BACKUP_INDEX = path.join(DATA, 'backup.json');
  const ACTIVITY_FILE = path.join(DATA, 'activity.json');
  const SETTINGS_FILE = path.join(DATA, 'settings.json');
  const SKILL_CACHE_FILE = path.join(CACHE_DIR, 'skills_index.json');

  for (const d of [DATA, BACKUP_DIR, CACHE_DIR]) fs.mkdirSync(d, { recursive: true });

  let DOWNLOADS = (() => {
    try {
      const env = process.env.SKILLDOCK_DOWNLOADS;
      const saved = readJson(SETTINGS_FILE, {}).downloadDir;
      const raw = String(env || saved || '').trim().replace(/^"|"$/g, '');
      if (!raw) return path.join(APP_HOME, 'downloads');
      const p = expand(raw);
      return path.isAbsolute(p) ? p : path.resolve(APP_HOME, p);
    } catch (e) { return path.join(APP_HOME, 'downloads'); }
  })();
  fs.mkdirSync(DOWNLOADS, { recursive: true });

  // 释放可编辑配置文件并同步版本信息
  try {
    for (const name of ['agents.json', 'logo.png']) {
      const src = path.join(APP_DIR, name);
      const dst = path.join(APP_HOME, name);
      if (fs.existsSync(src) && !fs.existsSync(dst)) fs.copyFileSync(src, dst);
    }
    const vf = readJson(VERSION_FILE, {});
    Object.assign(vf, {
      name: 'SkillDock', version: APP_VERSION, build: BUILD_DATE,
      installDir: APP_HOME, downloadDir: DOWNLOADS,
      runtime: `Node.js ${process.versions.node} / Electron ${process.versions.electron || '-'}`,
    });
    writeJson(VERSION_FILE, vf);
  } catch (e) { /* ignore */ }

  let AGENTS_CACHE = loadAgents();
  let SKILL_INDEX = { items: [], ts: 0 };

  // ---------------- 工具 ----------------
  function expand(p) {
    let s = String(p == null ? '' : p).trim().replace(/\\/g, '/');
    if (s.startsWith('~')) s = HOME + s.slice(1);
    return path.normalize(s);
  }
  function readJson(p, def) {
    try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return def; }
  }
  function writeJson(p, obj) {
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, JSON.stringify(obj, null, 2), 'utf8');
  }
  function jdump(obj) { return Buffer.from(JSON.stringify(obj), 'utf8'); }
  function appMeta() {
    return {
      name: 'SkillDock', version: APP_VERSION, build: BUILD_DATE,
      python: '', frozen: true, platform: process.platform, arch: process.arch,
      installDir: APP_HOME, downloadDir: DOWNLOADS,
      configFile: CONFIG_FILE, versionFile: VERSION_FILE,
    };
  }
  function setDownloadDir(raw) {
    const p = expand(String(raw || '').trim().replace(/^"|"$/g, ''));
    const abs = path.isAbsolute(p) ? p : path.resolve(APP_HOME, p);
    fs.mkdirSync(abs, { recursive: true });
    const cfg = readJson(SETTINGS_FILE, {});
    cfg.downloadDir = abs;
    writeJson(SETTINGS_FILE, cfg);
    DOWNLOADS = abs;
    return abs;
  }
  function cleanVal(v) {
    let s = String(v == null ? '' : v).trim();
    if (['|', '>', '|-', '>-', 'null', '~'].includes(s)) return '';
    if (s.length >= 2 && s[0] === s[s.length - 1] && (s[0] === "'" || s[0] === '"')) s = s.slice(1, -1);
    return s.replace(/\\n/g, ' ').trim();
  }
  function parseFrontmatter(text) {
    if (!text.replace(/^\uFEFF[ \n]*/, '').startsWith('---')) return {};
    const lines = text.split(/\r?\n/);
    const start = lines.findIndex(l => l.trim() === '---');
    if (start < 0) return {};
    let end = -1;
    for (let i = start + 1; i < Math.min(lines.length, start + 90); i++) {
      if (lines[i].trim() === '---' || lines[i].trim() === '...') { end = i; break; }
    }
    if (end < 0) return {};
    const data = {};
    let cur = null;
    for (const line of lines.slice(start + 1, end)) {
      const m = /^([A-Za-z0-9_.\-]+)\s*:\s*(.*)$/.exec(line);
      if (m) { cur = m[1]; data[cur] = cleanVal(m[2]); }
      else if (cur && /^[ \t]/.test(line) && line.trim() && !line.trim().startsWith('- ')) {
        data[cur] = (data[cur] + ' ' + line.trim()).trim();
      }
    }
    return data;
  }
  function shortDesc(text, limit = 88) {
    let s = String(text || '').replace(/\s+/g, ' ').trim();
    if (!s) return '暂无功能介绍，可在详情中查看 SKILL.md 原文。';
    const parts = s.split(/(?<=[。！？.!?])\s/);
    if (parts.length > 1 && parts[0].length >= 12) s = parts[0];
    return s.slice(0, limit) + (s.length > limit ? '…' : '');
  }
  function guessCategory(name, desc, declared) {
    if (declared) {
      const d = String(declared).trim().toLowerCase();
      if (CATEGORY_MAP[d]) return CATEGORY_MAP[d];
      for (const [k, v] of Object.entries(CATEGORY_MAP)) if (d.includes(k)) return v;
    }
    const blob = (name + ' ' + desc).toLowerCase();
    let best = '其他', score = 0;
    for (const [cat, kws] of CATEGORY_RULES) {
      const s = kws.reduce((acc, kw) => acc + (blob.includes(kw) ? 1 : 0), 0);
      if (s > score) { best = cat; score = s; }
    }
    return best;
  }
  function dirStats(p) {
    let files = 0, size = 0;
    function walk(d) {
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
      for (const e of entries) {
        if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) walk(path.join(d, e.name)); }
        else if (e.isFile()) {
          files++;
          try { size += fs.statSync(path.join(d, e.name)).size; } catch (err) {}
          if (files > 400) return;
        }
        if (files > 400) return;
      }
    }
    try { walk(p); } catch (e) {}
    return [files, size];
  }
  function humanSize(n) {
    for (const unit of ['B', 'KB', 'MB', 'GB']) {
      if (n < 1024) return unit === 'B' ? `${Math.round(n)} ${unit}` : `${n.toFixed(1)} ${unit}`;
      n /= 1024;
    }
    return `${n.toFixed(1)} TB`;
  }
  function stamp(fmt = 'YYYYMMDD_HHmmss') {
    const d = new Date();
    const p = x => String(x).padStart(2, '0');
    return fmt.replace('YYYY', d.getFullYear()).replace('MM', p(d.getMonth() + 1))
      .replace('DD', p(d.getDate())).replace('HH', p(d.getHours()))
      .replace('mm', p(d.getMinutes())).replace('ss', p(d.getSeconds()));
  }
  function logAction(kind, text, extra = {}) {
    const logs = readJson(ACTIVITY_FILE, []);
    logs.unshift({ t: stamp('YYYY-MM-DD HH:mm:ss'), kind, text, extra });
    writeJson(ACTIVITY_FILE, logs.slice(0, 200));
  }
  function safeFolderName(name) {
    return String(name || '').replace(/[^\w\u4e00-\u9fff.\-]/g, '-').replace(/^[-.]+|[-.]+$/g, '').slice(0, 80) || 'new-skill';
  }
  function md5(s) { return crypto.createHash('md5').update(s, 'utf8').digest('hex'); }

  // ---------------- 配置 / 扫描 ----------------
  function loadAgents() {
    const cfg = readJson(CONFIG_FILE, { agents: [] });
    let agents = Array.isArray(cfg.agents) ? cfg.agents : [];
    const marker = path.join(DATA, 'agents_icons_migrated.txt');
    const builtinFile = path.join(APP_DIR, 'agents.json');
    if (!fs.existsSync(marker) && fs.existsSync(builtinFile)) {
      try {
        const builtin = readJson(builtinFile, {}).agents || [];
        const byId = Object.fromEntries(agents.map(a => [a.id, a]));
        let changed = false;
        for (const b of builtin) {
          if (!b.id) continue;
          if (!byId[b.id]) { agents.push(JSON.parse(JSON.stringify(b))); changed = true; }
          else if (b.icon && !byId[b.id].icon) { byId[b.id].icon = b.icon; changed = true; }
        }
        if (changed) saveAgents(agents);
        fs.writeFileSync(marker, '1', 'utf8');
      } catch (e) {}
    }
    return agents;
  }
  function saveAgents(agents) {
    const cfg = readJson(CONFIG_FILE, {});
    cfg.agents = agents;
    writeJson(CONFIG_FILE, cfg);
  }
  function getAgents(force = false) {
    if (force || !AGENTS_CACHE || !AGENTS_CACHE.length) AGENTS_CACHE = loadAgents();
    return AGENTS_CACHE;
  }
  function findSkillFiles(root, maxDepth = 3) {
    const out = [];
    function walk(d, depth) {
      if (depth > maxDepth) return;
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
      if (entries.some(e => e.isFile() && e.name.toLowerCase() === 'skill.md')) { out.push(d); return; }
      for (const e of entries) {
        if (e.isDirectory() && !SKIP_DIRS.has(e.name)) walk(path.join(d, e.name), depth + 1);
      }
    }
    try { if (fs.statSync(root).isDirectory()) walk(root, 0); } catch (e) {}
    return out;
  }
  function saveSkillCache(items) {
    try { writeJson(SKILL_CACHE_FILE, { ts: Date.now() / 1000, items }); } catch (e) {}
  }
  function loadSkillCache() {
    try {
      const items = readJson(SKILL_CACHE_FILE, {}).items;
      return Array.isArray(items) ? items : [];
    } catch (e) { return []; }
  }
  function isInside(child, parent) {
    const rel = path.relative(parent, child);
    return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
  }
  function scanSkills(force = false) {
    if (!force && SKILL_INDEX.items.length && Date.now() / 1000 - SKILL_INDEX.ts < 3) return SKILL_INDEX.items;
    const items = [];
    for (const ag of getAgents(force)) {
      if (ag.disabled) continue;
      const readonly = (ag.readonly_paths || []).map(p => path.resolve(expand(p)).toLowerCase());
      for (const raw of (ag.paths || [])) {
        const root = expand(raw);
        if (!fs.existsSync(root) || !fs.statSync(root).isDirectory()) continue;
        for (const d of findSkillFiles(root)) {
          let rel = path.relative(root, d).replace(/\\/g, '/');
          let skillMd = path.join(d, 'SKILL.md');
          if (!fs.existsSync(skillMd)) {
            try {
              const cand = fs.readdirSync(d, { withFileTypes: true })
                .find(e => e.isFile() && e.name.toLowerCase() === 'skill.md');
              if (cand) skillMd = path.join(d, cand.name);
            } catch (e) {}
          }
          let fm = {}, txt = '';
          try { txt = fs.readFileSync(skillMd, 'utf8').slice(0, 16000); fm = parseFrontmatter(txt); } catch (e) {}
          const name = fm.name || path.basename(d);
          const display = fm.display_name || fm.display_name_en || name;
          const desc = fm.description_zh || fm.description_en || fm.description || '';
          const fullDesc = fm.description || desc;
          const cat = guessCategory(name + ' ' + path.basename(d), fullDesc + ' ' + desc, fm.category || '');
          const [files, size] = dirStats(d);
          let mtime = 0;
          try { mtime = Math.floor(fs.statSync(skillMd).mtimeMs / 1000); } catch (e) {}
          const rp = path.resolve(root).toLowerCase();
          const isRo = readonly.includes(rp) || readonly.some(r => rp.startsWith(r + path.sep));
          items.push({
            key: `${ag.id}::${raw}::${rel}`,
            id: md5(`${ag.id}::${d}`).slice(0, 10),
            name, display,
            desc: shortDesc(desc || fullDesc), fullDesc: fullDesc || desc,
            descEn: fm.description_en || '',
            category: cat, color: CATEGORY_COLORS[cat] || '#9AA5BF',
            agentId: ag.id, agent: ag.name, agentColor: ag.color || '#5B7CFA',
            path: d, root, rel, readonly: isRo,
            builtin: rel.startsWith('.') || String(root).toLowerCase().includes('builtin'),
            version: fm.version || '', author: fm.author || '', tools: fm['allowed-tools'] || '',
            files, size, sizeText: humanSize(size), mtime,
            mtimeText: mtime ? new Date(mtime * 1000).toISOString().slice(0, 10) : '—',
          });
        }
      }
    }
    SKILL_INDEX = { items, ts: Date.now() / 1000 };
    saveSkillCache(items);
    return items;
  }
  function resolveKey(key) {
    for (const s of scanSkills()) {
      if (s.key === key) {
        const p = path.resolve(s.path), root = path.resolve(s.root);
        if (!isInside(p, root)) return [null, null];
        return [s, p];
      }
    }
    return [null, null];
  }
  function agentInstallPath(agentId) {
    for (const ag of getAgents()) {
      if (ag.id === agentId) return expand(ag.install_to || (ag.paths || [''])[0]);
    }
    return null;
  }

  // ---------------- ZIP 与安装 ----------------
  function zipEntries(buf) {
    // 解析 ZIP End of Central Directory + Central Directory，做路径穿越校验
    let eocd = -1;
    for (let i = buf.length - 22; i >= Math.max(0, buf.length - 65557); i--) {
      if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error('下载内容不是有效的 ZIP 包');
    const total = buf.readUInt16LE(eocd + 10);
    let off = buf.readUInt32LE(eocd + 16);
    const names = [];
    for (let i = 0; i < total; i++) {
      if (buf.readUInt32LE(off) !== 0x02014b50) break;
      const nlen = buf.readUInt16LE(off + 28);
      const elen = buf.readUInt16LE(off + 30);
      const clen = buf.readUInt16LE(off + 32);
      const name = buf.slice(off + 46, off + 46 + nlen).toString('utf8');
      names.push(name);
      off += 46 + nlen + elen + clen;
    }
    for (const n of names) {
      if (n.startsWith('/') || n.includes('\\') || n.split('/').includes('..')) {
        throw new Error('ZIP 内含非法路径: ' + n);
      }
    }
    return names;
  }
  function runCmd(cmd, args, timeout = 60000) {
    return new Promise((resolve, reject) => {
      execFile(cmd, args, { timeout, maxBuffer: 4 * 1024 * 1024 }, (err, stdout, stderr) => {
        if (err) reject(new Error(stderr || stdout || err.message));
        else resolve(stdout);
      });
    });
  }
  async function safeExtractZip(blob, dest) {
    zipEntries(blob);
    fs.mkdirSync(dest, { recursive: true });
    const tmpZip = path.join(dest, '__skilldock_payload.zip');
    fs.writeFileSync(tmpZip, blob);
    try {
      if (process.platform === 'win32') {
        const py = process.env.SKILLDOCK_PYTHON || 'python';
        await runCmd(py, ['-c',
          'import sys,zipfile;zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])',
          tmpZip, dest]);
      } else {
        await runCmd('/usr/bin/unzip', ['-o', '-q', tmpZip, '-d', dest]);
      }
    } finally {
      try { fs.unlinkSync(tmpZip); } catch (e) {}
    }
  }
  function locateSkillRoot(base) {
    if (fs.existsSync(path.join(base, 'SKILL.md'))) return base;
    const cands = [];
    function walk(d, depth) {
      if (depth > 6 || cands.length >= 20) return;
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
      for (const e of entries) {
        if (e.isFile() && e.name === 'SKILL.md') cands.push(d);
        else if (e.isDirectory() && !SKIP_DIRS.has(e.name)) walk(path.join(d, e.name), depth + 1);
      }
    }
    walk(base, 0);
    if (!cands.length) return null;
    cands.sort((a, b) => a.split(path.sep).length - b.split(path.sep).length);
    return cands[0];
  }
  function installSkillDir(src, targetRoot, folderName, force = false) {
    if (!src || !fs.existsSync(src) || !fs.statSync(src).isDirectory()) throw new Error('源目录不存在');
    fs.mkdirSync(targetRoot, { recursive: true });
    const dst = path.join(targetRoot, folderName);
    if (fs.existsSync(dst)) {
      if (!force) { const err = new Error(folderName); err.code = 'EEXIST'; throw err; }
      fs.rmSync(dst, { recursive: true, force: true });
    }
    try {
      fs.cpSync(src, dst, {
        recursive: true,
        filter: s => !/(^|[\\/])(__pycache__|\.git|node_modules)$/.test(s),
      });
    } catch (e) {
      try { fs.rmSync(dst, { recursive: true, force: true }); } catch (err) {}
      throw e;
    }
    return dst;
  }

  // ---------------- HTTP 客户端（支持系统代理） ----------------
  function proxyFor(url) {
    const u = new URL(url);
    const key = u.protocol === 'https:' ? (process.env.HTTPS_PROXY || process.env.https_proxy)
      : (process.env.HTTP_PROXY || process.env.http_proxy);
    return key ? new URL(key) : null;
  }
  async function httpGet(url, timeout = 20000, headers = {}) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeout);
    const proxy = proxyFor(url);
    try {
      let res;
      if (proxy && url.startsWith('https://')) {
        // 通过 HTTP CONNECT 建立隧道后走 https.request
        const tunnel = await new Promise((resolve, reject) => {
          const req = http.request({
            host: proxy.hostname, port: proxy.port || 80, method: 'CONNECT',
            path: `${uHost(url)}:443`,
            headers: proxy.username ? { 'Proxy-Authorization': 'Basic ' + Buffer.from(
              decodeURIComponent(proxy.username) + ':' + decodeURIComponent(proxy.password || '')).toString('base64') } : {},
          });
          req.on('connect', (r, socket) => r.statusCode === 200 ? resolve(socket) : reject(new Error('Proxy CONNECT ' + r.statusCode)));
          req.on('error', reject);
          req.end();
        });
        const u = new URL(url);
        res = await new Promise((resolve, reject) => {
          const req = https.request({
            host: u.hostname, path: u.pathname + u.search, method: 'GET',
            socket: tunnel, agent: false,
            headers: { 'User-Agent': UA, Accept: '*/*', ...headers },
          }, r => {
            const chunks = [];
            r.on('data', c => chunks.push(c));
            r.on('end', () => resolve({ status: r.statusCode, buf: Buffer.concat(chunks) }));
          });
          req.on('error', reject);
          req.end();
        });
      } else {
        res = await fetch(url, {
          signal: ctrl.signal,
          redirect: 'follow',
          headers: { 'User-Agent': UA, Accept: '*/*', ...headers },
        });
        const buf = Buffer.from(await res.arrayBuffer());
        res = { status: res.status, buf };
      }
      if (res.status < 200 || res.status >= 300) throw new Error('HTTP ' + res.status);
      return res.buf;
    } finally { clearTimeout(timer); }
  }
  function uHost(url) { const u = new URL(url); return u.host; }

  function verTuple(v) {
    const nums = String(v || '').match(/\d+/g);
    return nums ? nums.slice(0, 3).map(Number) : [0];
  }
  function compareVer(a, b) {
    const x = verTuple(a), y = verTuple(b);
    for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0);
    return 0;
  }
  async function checkUpdate() {
    const settings = readJson(SETTINGS_FILE, {});
    const repo = String(settings.updateRepo || UPDATE_REPO_DEFAULT).trim() || UPDATE_REPO_DEFAULT;
    const api = `https://api.github.com/repos/${repo}/releases/latest`;
    const page = `https://github.com/${repo}/releases/latest`;
    const result = {
      repo, page, current: APP_VERSION, latest: '', hasUpdate: false,
      error: '', notes: '', published: '', asset: '',
    };
    try {
      const raw = await httpGet(api, 12000, { Accept: 'application/vnd.github+json' });
      const data = JSON.parse(raw.toString('utf8'));
      const tag = String(data.tag_name || '');
      const latest = tag.replace(/^[vV]/, '').trim();
      result.latest = latest;
      result.hasUpdate = compareVer(latest, APP_VERSION) > 0;
      result.published = String(data.published_at || '').slice(0, 10);
      result.notes = String(data.body || '').slice(0, 600);
      const assets = data.assets || [];
      const isMac = process.platform === 'darwin';
      const pick = keys => assets.find(a => {
        const n = String(a.name || '').toLowerCase();
        return keys.every(k => n.includes(k)) && (isMac
          ? (n.endsWith('.zip') || n.endsWith('.dmg'))
          : n.endsWith('.exe'));
      });
      const asset = isMac
        ? (pick(['mac', 'arm64']) || pick(['macos', 'arm64']) || pick(['darwin', 'arm64'])
          || pick(['mac', 'zip']) || pick(['mac']) || pick(['arm64']))
        : (pick(['desktop', 'setup']) || pick(['desktop', 'portable'])
          || assets.find(a => String(a.name || '').toLowerCase().endsWith('安装版.exe'))
          || pick(['browser', 'setup']) || assets.find(a => String(a.name || '').toLowerCase().endsWith('.exe')));
      if (asset) result.asset = String(asset.browser_download_url || '');
      result.page = String(data.html_url || page);
    } catch (e) { result.error = '检查更新失败：' + e.message; }
    return result;
  }

  // ---------------- 网络资源 ----------------
  async function marketSearch(query, source = 'skillhub', limit = 24) {
    const q = String(query || '').trim();
    if (source === 'github') return githubSearch(q || 'claude skills', limit);
    const url = SKILLHUB_SEARCH + '?' + new URLSearchParams({ q, limit: String(limit) });
    let rows;
    try { rows = JSON.parse((await httpGet(url, 18000)).toString('utf8')).results || []; }
    catch (e) { return { ok: false, error: `SkillHub 搜索失败：${e.message}`, items: FEATURED, source: 'featured' }; }
    const items = rows.map(r => {
      const ns = r.namespace || {};
      return {
        slug: r.slug || r.publicSlug || '', namespace: ns.handle || r.owner_name || '',
        version: r.version || '', name: r.displayName || r.name || r.slug || '未命名',
        desc: r.description_zh || r.description || r.summary || '',
        category: r.category || '', downloads: Number(r.downloads || 0),
        installs: Number(r.installs || 0), stars: r.stars || 0,
        icon: r.icon_url || '', homepage: r.homepage || '',
        owner: r.owner_name || ns.displayName || '', source: 'skillhub',
      };
    });
    return { ok: true, items, source: 'skillhub', total: items.length };
  }
  async function githubSearch(query, limit = 20) {
    const url = GITHUB_SEARCH + '?' + new URLSearchParams({
      q: `${query} skills in:name,description`, per_page: String(Math.min(limit, 30)), sort: 'stars',
    });
    let rows;
    try { rows = JSON.parse((await httpGet(url, 18000, { Accept: 'application/vnd.github+json' })).toString('utf8')).items || []; }
    catch (e) { return { ok: false, error: `GitHub 搜索失败：${e.message}`, items: FEATURED, source: 'featured' }; }
    const items = rows.map(r => ({
      slug: r.full_name || '', namespace: '', version: '', name: r.name || '',
      desc: r.description || 'GitHub 上的 Skill 资源仓库', category: 'github',
      downloads: 0, installs: 0, stars: Number(r.stargazers_count || 0),
      icon: '', homepage: r.html_url || '', owner: (r.owner || {}).login || '',
      source: 'github', default_branch: r.default_branch || 'main',
    }));
    return { ok: true, items, source: 'github', total: items.length };
  }
  function keepDownload(blob, item) {
    try {
      const base = String(item.slug || item.name || 'skill').replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 70);
      const target = path.join(DOWNLOADS, `${base}_${stamp()}.zip`);
      fs.writeFileSync(target, blob);
      return target;
    } catch (e) { return null; }
  }
  function listDownloads() {
    const out = [];
    try {
      const files = fs.readdirSync(DOWNLOADS).map(n => ({ n, st: fs.statSync(path.join(DOWNLOADS, n)) }))
        .filter(x => x.st.isFile()).sort((a, b) => b.st.mtimeMs - a.st.mtimeMs).slice(0, 60);
      for (const f of files) out.push({ name: f.n, size: f.st.size, mtime: Math.floor(f.st.mtimeMs / 1000) });
    } catch (e) {}
    return out;
  }
  async function downloadMarket(item) {
    const tmp = path.join(CACHE_DIR, 'dl_' + Date.now());
    fs.mkdirSync(tmp, { recursive: true });
    let blob = null;
    if (item.source === 'github') {
      const repo = item.slug || item.repo || '';
      const branch = item.default_branch || 'main';
      for (const u of [
        `https://codeload.github.com/${repo}/zip/refs/heads/${branch}`,
        `https://codeload.github.com/${repo}/zip/refs/heads/master`,
      ]) {
        try { blob = await httpGet(u, 45000); break; } catch (e) {}
      }
      if (!blob) throw new Error(`无法下载仓库 ${repo} 的 ZIP`);
    } else {
      const slug = item.slug || item.name || '';
      const params = { slug };
      if (item.namespace) params.namespace = item.namespace;
      if (item.version) params.version = item.version;
      for (const u of [SKILLHUB_DOWNLOAD + '?' + new URLSearchParams(params),
        SKILLHUB_COS.replace('{slug}', encodeURIComponent(slug))]) {
        try {
          const b = await httpGet(u, 45000);
          if (b[0] === 0x50 && b[1] === 0x4b) { blob = b; break; }
        } catch (e) {}
      }
      if (!blob) throw new Error(`无法下载 ${slug}，可能该资源需要登录或已下架`);
    }
    keepDownload(blob, item);
    await safeExtractZip(blob, tmp);
    let root = locateSkillRoot(tmp);
    if (!root) {
      const subs = fs.readdirSync(tmp, { withFileTypes: true }).filter(e => e.isDirectory());
      root = subs.length === 1 ? path.join(tmp, subs[0].name) : tmp;
      fs.writeFileSync(path.join(root, 'SKILL.md'),
        `---\nname: ${item.name || 'imported'}\ndescription: ${String(item.desc || '').slice(0, 300)}\n---\n\n# ${item.name || 'Imported'}\n\n从网络资源导入。\n`,
        'utf8');
    }
    return root;
  }
  function discoverLocal() {
    const known = new Set();
    for (const ag of getAgents()) for (const p of (ag.paths || [])) known.add(path.resolve(expand(p)).toLowerCase());
    const found = [];
    const skip = new Set(['node_modules', '.git', '__pycache__', 'AppData', 'cache', 'Cache', 'Temp', 'Library', 'Applications']);
    let entries;
    try { entries = fs.readdirSync(HOME, { withFileTypes: true }); } catch (e) { return found; }
    for (const e of entries) {
      if (!e.isDirectory() || (!e.name.startsWith('.') && skip.has(e.name))) continue;
      let subs;
      try { subs = fs.readdirSync(path.join(HOME, e.name), { withFileTypes: true }); } catch (err) { continue; }
      for (const sub of subs) {
        if (!sub.isDirectory() || !sub.name.toLowerCase().includes('skill')) continue;
        const sp = path.resolve(path.join(HOME, e.name, sub.name));
        if (known.has(sp.toLowerCase())) continue;
        const n = findSkillFiles(sp, 2).length;
        if (n >= 1) found.push({ path: sp, count: n, parent: e.name });
      }
    }
    return found.sort((a, b) => b.count - a.count).slice(0, 30);
  }

  // ---------------- API 实现 ----------------
  function apiState() {
    const items = scanSkills();
    const agents = getAgents();
    const byAgent = {}, byCat = {};
    for (const s of items) {
      byAgent[s.agentId] = (byAgent[s.agentId] || 0) + 1;
      byCat[s.category] = (byCat[s.category] || 0) + 1;
    }
    const alist = agents.map(ag => {
      const roots = (ag.paths || []).map(expand);
      return {
        ...ag, count: byAgent[ag.id] || 0,
        online: roots.some(r => fs.existsSync(r) && fs.statSync(r).isDirectory()),
        pathText: roots.join(' / '),
      };
    });
    const cats = Object.entries(byCat).sort((a, b) => b[1] - a[1])
      .map(([name, count]) => ({ name, count, color: CATEGORY_COLORS[name] || '#9AA5BF' }));
    return {
      skills: items, agents: alist, categories: cats,
      stats: {
        total: items.length, agents: alist.filter(a => a.online).length,
        agentsAll: alist.length, categories: cats.length,
        files: items.reduce((s, x) => s + x.files, 0),
        bytes: items.reduce((s, x) => s + x.size, 0),
      },
      logs: readJson(ACTIVITY_FILE, []).slice(0, 8),
      meta: appMeta(),
      scannedAt: stamp('HH:mm:ss'),
    };
  }
  function apiDetail(key) {
    const [s, p] = resolveKey(key);
    if (!s) return { code: 404, body: { ok: false, error: 'Skill 不存在' } };
    let f = path.join(p, 'SKILL.md');
    if (!fs.existsSync(f)) {
      try {
        const cand = fs.readdirSync(p, { withFileTypes: true }).find(e => e.isFile() && e.name.toLowerCase() === 'skill.md');
        if (cand) f = path.join(p, cand.name);
      } catch (e) {}
    }
    let text = '（缺少 SKILL.md）';
    try { text = fs.readFileSync(f, 'utf8').slice(0, 60000); } catch (e) {}
    const files = [];
    const skip = new Set(['node_modules', '.git', '__pycache__']);
    function walk(d) {
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
      for (const e of entries) {
        if (e.isDirectory()) { if (!skip.has(e.name)) walk(path.join(d, e.name)); }
        else if (e.isFile()) files.push(path.relative(p, path.join(d, e.name)).replace(/\\/g, '/'));
        if (files.length > 60) return;
      }
    }
    walk(p);
    return { code: 200, body: { ok: true, skill: s, markdown: text, files: files.slice(0, 60) } };
  }
  function apiDelete(b) {
    const [s, p] = resolveKey(b.key || '');
    if (!s) return { code: 404, body: { ok: false, error: 'Skill 不存在' } };
    if (s.readonly || s.builtin) return { code: 403, body: { ok: false, error: '内置 / 只读目录不允许删除，可改用「推送」复制到其他智能体' } };
    const name = `${stamp()}__${s.agentId}__${safeFolderName(path.basename(p))}`;
    const dst = path.join(BACKUP_DIR, name);
    fs.renameSync(p, dst);
    const idx = readJson(BACKUP_INDEX, []);
    idx.unshift({ id: name, name: s.display, agentId: s.agentId, agent: s.agent,
      from: p, root: s.root, at: stamp('YYYY-MM-DD HH:mm:ss'), size: s.size });
    writeJson(BACKUP_INDEX, idx.slice(0, 100));
    logAction('delete', `已从 ${s.agent} 移除「${s.display}」（已进回收站）`);
    scanSkills(true);
    return { code: 200, body: { ok: true, message: '已移入回收站，可随时恢复' } };
  }
  function apiRestore(b) {
    const bid = b.id || '';
    const idx = readJson(BACKUP_INDEX, []);
    const rec = idx.find(x => x.id === bid);
    if (!rec) return { code: 404, body: { ok: false, error: '备份记录不存在' } };
    const src = path.join(BACKUP_DIR, bid);
    if (!fs.existsSync(src)) return { code: 404, body: { ok: false, error: '备份文件已不存在' } };
    if (fs.existsSync(rec.from)) return { code: 409, body: { ok: false, error: '原位置已有同名目录，请先改名或删除' } };
    fs.mkdirSync(path.dirname(rec.from), { recursive: true });
    fs.renameSync(src, rec.from);
    writeJson(BACKUP_INDEX, idx.filter(x => x.id !== bid));
    logAction('restore', `已恢复「${rec.name}」到 ${rec.agent}`);
    scanSkills(true);
    return { code: 200, body: { ok: true, message: '已恢复' } };
  }
  function apiPurge(b) {
    const bid = path.basename(String(b.id || ''));
    const idx = readJson(BACKUP_INDEX, []);
    const src = path.join(BACKUP_DIR, bid);
    if (fs.existsSync(src)) fs.rmSync(src, { recursive: true, force: true });
    writeJson(BACKUP_INDEX, idx.filter(x => x.id !== b.id));
    return { code: 200, body: { ok: true, message: '已永久删除' } };
  }
  function apiPush(b) {
    const [s, p] = resolveKey(b.key || '');
    if (!s) return { code: 404, body: { ok: false, error: '源 Skill 不存在' } };
    const target = agentInstallPath(b.target || '');
    if (!target) return { code: 404, body: { ok: false, error: '目标智能体不存在' } };
    if (path.resolve(target) === path.resolve(s.root)) return { code: 400, body: { ok: false, error: '源和目标在同一个目录，无需推送' } };
    let dst;
    try { dst = installSkillDir(p, target, safeFolderName(path.basename(p)), !!b.force); }
    catch (e) {
      if (e.code === 'EEXIST') return { code: 409, body: { ok: false, conflict: true, error: `目标已存在同名 Skill：${e.message}` } };
      throw e;
    }
    scanSkills(true);
    const ag = getAgents().find(a => a.id === b.target) || {};
    logAction('push', `「${s.display}」已从 ${s.agent} 推送到 ${ag.name || b.target}`);
    return { code: 200, body: { ok: true, message: `已推送到 ${ag.name || b.target}`, path: dst } };
  }
  async function apiInstall(b) {
    const kind = b.source || '';
    const target = agentInstallPath(b.target || '');
    if (!target) return { code: 404, body: { ok: false, error: '目标智能体不存在' } };
    const tmp = path.join(CACHE_DIR, 'in_' + Date.now());
    fs.mkdirSync(tmp, { recursive: true });
    let root, folder;
    if (kind === 'dir') {
      root = locateSkillRoot(expand(b.value || ''));
      if (!root) return { code: 400, body: { ok: false, error: '所选目录内找不到 SKILL.md' } };
      folder = safeFolderName(b.name || path.basename(root));
    } else if (kind === 'zip' || kind === 'url') {
      const blob = kind === 'zip' ? fs.readFileSync(expand(b.value || '')) : await httpGet(b.value || '', 40000);
      await safeExtractZip(blob, tmp);
      root = locateSkillRoot(tmp);
      if (!root) return { code: 400, body: { ok: false, error: '压缩包内找不到 SKILL.md' } };
      folder = safeFolderName(b.name || path.basename(root));
    } else return { code: 400, body: { ok: false, error: '不支持的安装来源' } };
    let dst;
    try { dst = installSkillDir(root, target, folder, !!b.force); }
    catch (e) {
      if (e.code === 'EEXIST') return { code: 409, body: { ok: false, conflict: true, error: `目标已存在同名 Skill：${e.message}` } };
      throw e;
    }
    scanSkills(true);
    logAction('install', `已安装「${folder}」到本地技能库`);
    return { code: 200, body: { ok: true, message: '安装完成', path: dst } };
  }
  async function apiMarketInstall(b) {
    const item = b.item || {};
    const target = agentInstallPath(b.target || '');
    if (!target) return { code: 404, body: { ok: false, error: '目标智能体不存在' } };
    const root = await downloadMarket(item);
    const name = item.name || path.basename(root);
    const folder = safeFolderName(b.name || item.slug || name);
    let dst;
    try { dst = installSkillDir(root, target, folder, !!b.force); }
    catch (e) {
      if (e.code === 'EEXIST') return { code: 409, body: { ok: false, conflict: true, error: `目标已存在同名 Skill：${e.message}` } };
      throw e;
    }
    scanSkills(true);
    logAction('market', `从 ${item.source || '网络'} 安装了「${name}」`);
    return { code: 200, body: { ok: true, message: `「${name}」已安装`, path: dst } };
  }
  function apiMkdir(b) {
    const target = agentInstallPath(b.agent || '');
    if (!target) return { code: 404, body: { ok: false, error: '智能体不存在' } };
    fs.mkdirSync(target, { recursive: true });
    scanSkills(true);
    logAction('config', `已创建 Skill 目录：${target}`);
    return { code: 200, body: { ok: true, message: '目录已创建', path: target } };
  }
  function apiAgents(b) {
    if (!Array.isArray(b.agents)) return { code: 400, body: { ok: false, error: '参数错误' } };
    saveAgents(b.agents);
    AGENTS_CACHE = b.agents;
    scanSkills(true);
    logAction('config', '智能体适配器配置已更新');
    return { code: 200, body: { ok: true, message: '配置已保存' } };
  }
  function apiOpen(b) {
    const [s, p] = resolveKey(b.key || '');
    const target = s ? p : (b.path ? expand(b.path) : null);
    if (!target || !fs.existsSync(target)) return { code: 404, body: { ok: false, error: '路径不存在' } };
    const cmd = process.platform === 'darwin' ? 'open' : (process.platform === 'win32' ? 'cmd' : 'xdg-open');
    const args = process.platform === 'win32' ? ['/c', 'start', '', target] : [target];
    execFile(cmd, args, { detached: true }, () => {});
    return { code: 200, body: { ok: true } };
  }

  // ---------------- 初始化扫描 ----------------
  const settings = readJson(SETTINGS_FILE, {});
  const cached = loadSkillCache();
  if (settings.autoScan !== false || !cached.length) scanSkills(true);
  else { SKILL_INDEX.items = cached; SKILL_INDEX.ts = Date.now() / 1000; }

  // ---------------- HTTP 服务 ----------------
  const CTYPES = {
    '/index.html': 'text/html; charset=utf-8',
    '/app.css': 'text/css; charset=utf-8',
    '/app.js': 'application/javascript; charset=utf-8',
    '/i18n.js': 'application/javascript; charset=utf-8',
    '/favicon.svg': 'image/svg+xml',
  };
  function send(res, code, body, ctype = 'application/json; charset=utf-8') {
    if (!Buffer.isBuffer(body)) body = Buffer.from(String(body), 'utf8');
    res.writeHead(code, {
      'Content-Type': ctype,
      'Content-Length': body.length,
      'Cache-Control': 'no-store',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    });
    try { res.end(body); } catch (e) {}
  }
  const ok = (res, extra = {}) => send(res, 200, jdump({ ok: true, ...extra }));
  const fail = (res, msg, code = 400) => send(res, code, jdump({ ok: false, error: String(msg && msg.message || msg) }));
  async function readBody(req) {
    const chunks = [];
    for await (const c of req) chunks.push(c);
    const s = Buffer.concat(chunks).toString('utf8');
    if (!s) return {};
    try { return JSON.parse(s); } catch (e) { return {}; }
  }

  const server = http.createServer(async (req, res) => {
    try {
      const u = new URL(req.url, 'http://127.0.0.1');
      const p = u.pathname;
      if (req.method === 'OPTIONS') { res.writeHead(204); return res.end(); }
      if (req.method === 'GET') {
        if (p === '/' || p === '/index.html') return send(res, 200, fs.readFileSync(path.join(APP_DIR, 'index.html')), CTYPES['/index.html']);
        if (CTYPES[p]) return send(res, 200, fs.readFileSync(path.join(APP_DIR, p.slice(1))), CTYPES[p]);
        if (p.startsWith('/icons/')) {
          const name = p.slice(7);
          if (!/^[A-Za-z0-9._-]+$/.test(name) || name.startsWith('.')) return fail(res, '图标不存在', 404);
          const f = path.join(APP_DIR, 'icons', name);
          if (!fs.existsSync(f)) return fail(res, '图标不存在', 404);
          return send(res, 200, fs.readFileSync(f), name.toLowerCase().endsWith('.svg') ? 'image/svg+xml' : 'image/png');
        }
        if (p === '/logo.png' || p === '/favicon.ico') {
          let f = path.join(APP_HOME, p === '/logo.png' ? 'logo.png' : 'logo.ico');
          if (!fs.existsSync(f)) f = path.join(APP_DIR, p === '/logo.png' ? 'logo.png' : 'assets/icon.icns');
          if (!fs.existsSync(f)) return fail(res, 'Logo 不存在', 404);
          return send(res, 200, fs.readFileSync(f), p === '/logo.png' ? 'image/png' : 'image/x-icon');
        }
        if (p === '/api/state') return ok(res, apiState());
        if (p === '/api/detail') { const d = apiDetail(u.searchParams.get('key') || ''); return send(res, d.code, jdump(d.body)); }
        if (p === '/api/market/search') {
          const r = await marketSearch(u.searchParams.get('q') || '', u.searchParams.get('source') || 'skillhub', Number(u.searchParams.get('limit') || 24));
          return ok(res, { data: r });
        }
        if (p === '/api/settings') return ok(res, { data: readJson(SETTINGS_FILE, { theme: 'light', defaultAgent: 'workbuddy' }) });
        if (p === '/api/backups') return ok(res, { data: readJson(BACKUP_INDEX, []) });
        if (p === '/api/downloads') return ok(res, { dir: DOWNLOADS, data: listDownloads(), meta: appMeta() });
        if (p === '/api/logs') return ok(res, { data: readJson(ACTIVITY_FILE, []).slice(0, 60) });
        if (p === '/api/health') return ok(res, appMeta());
        if (p === '/api/update/check') return ok(res, await checkUpdate());
        return fail(res, 'Not Found', 404);
      }
      if (req.method === 'POST') {
        const b = await readBody(req);
        let r;
        if (p === '/api/scan') return ok(res, { count: scanSkills(true).length });
        else if (p === '/api/delete') r = apiDelete(b);
        else if (p === '/api/push') r = apiPush(b);
        else if (p === '/api/install') r = await apiInstall(b);
        else if (p === '/api/market/install') r = await apiMarketInstall(b);
        else if (p === '/api/agents') r = apiAgents(b);
        else if (p === '/api/mkdir') r = apiMkdir(b);
        else if (p === '/api/restore') r = apiRestore(b);
        else if (p === '/api/purge') r = apiPurge(b);
        else if (p === '/api/open') r = apiOpen(b);
        else if (p === '/api/discover-local') return ok(res, { data: discoverLocal() });
        else if (p === '/api/quit') {
          setTimeout(() => { try { server.close(); } catch (e) {} if (opts.onQuit) opts.onQuit(); }, 350);
          return ok(res, { message: '本地服务已停止' });
        } else if (p === '/api/settings') {
          const patch = b.data && typeof b.data === 'object' ? b.data : b;
          const data = readJson(SETTINGS_FILE, {});
          Object.assign(data, patch);
          if (patch.downloadDir) data.downloadDir = setDownloadDir(patch.downloadDir);
          writeJson(SETTINGS_FILE, data);
          return ok(res, { downloadDir: DOWNLOADS, data });
        } else return fail(res, 'Not Found', 404);
        return send(res, r.code, jdump(r.body));
      }
      return fail(res, 'Method Not Allowed', 405);
    } catch (e) {
      return fail(res, e && e.message || e, 500);
    }
  });

  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(opts.port || 0, '127.0.0.1', () => {
      const port = server.address().port;
      try { fs.writeFileSync(path.join(DATA, 'port.txt'), String(port), 'utf8'); } catch (e) {}
      resolve({
        port, url: `http://127.0.0.1:${port}/`, meta: appMeta(),
        close: () => new Promise(r => server.close(r)),
      });
    });
  });
}

module.exports = { start };
