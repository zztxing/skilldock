'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const backend = require('./backend');

const ROOT = path.resolve(__dirname, '../..');
const HOME = fs.mkdtempSync(path.join(os.tmpdir(), 'sd-mac-test-'));
const AG_A = path.join(HOME, 'agents', 'alpha', 'skills');
const AG_B = path.join(HOME, 'agents', 'beta', 'skills');
fs.mkdirSync(path.join(AG_A, 'demo-skill'), { recursive: true });
fs.mkdirSync(AG_B, { recursive: true });
fs.writeFileSync(path.join(AG_A, 'demo-skill', 'SKILL.md'),
  '---\nname: demo-skill\ndescription: 测试用技能\nversion: 1.0.0\ncategory: development\n---\n\n# Demo\n');
fs.writeFileSync(path.join(AG_A, 'demo-skill', 'helper.txt'), 'hello');
const agents = [
  { id: 'alpha', name: 'Alpha', paths: [AG_A], install_to: AG_A, readonly_paths: [], icon: '/icons/claude.svg' },
  { id: 'beta', name: 'Beta', paths: [AG_B], install_to: AG_B, readonly_paths: [], icon: '/icons/cursor.svg' },
];
fs.writeFileSync(path.join(HOME, 'agents.json'), JSON.stringify({ agents }, null, 2));
fs.mkdirSync(path.join(HOME, 'data'), { recursive: true });
fs.writeFileSync(path.join(HOME, 'data', 'agents_icons_migrated.txt'), '1');

(async () => {
  const srv = await backend.start({
    port: 0, homeDir: HOME, appDir: path.join(__dirname, 'app'),
    version: '2.6.0', build: '2026-12-22',
  });
  const api = async (p, method = 'GET', body) => {
    const r = await fetch(srv.url.replace(/\/$/, '') + p, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    const t = await r.text();
    try { return { status: r.status, data: JSON.parse(t) }; } catch (e) { return { status: r.status, text: t }; }
  };
  const assert = (cond, msg) => { if (!cond) throw new Error('FAIL: ' + msg); console.log('  OK', msg); };

  let r = await api('/api/health');
  assert(r.status === 200 && r.data.version === '2.6.0', 'health 版本 2.6.0');
  r = await api('/');
  assert(r.status === 200 && r.text.includes('i18n.js'), '首页含 i18n.js');
  r = await api('/i18n.js');
  assert(r.status === 200 && r.text.includes('SD_I18N'), 'i18n.js 正常提供');
  r = await api('/api/state');
  assert(r.data.skills.length === 1 && r.data.stats.agents === 2, '扫描到 1 个技能 + 2 个智能体');
  const key = r.data.skills[0].key;
  r = await api('/api/detail?key=' + encodeURIComponent(key));
  assert(r.data.markdown.includes('demo-skill') && r.data.files.includes('helper.txt'), '详情返回原文与文件清单');

  r = await api('/api/push', 'POST', { key, target: 'beta' });
  assert(r.data.ok, '推送到 Beta 成功');
  assert(fs.existsSync(path.join(AG_B, 'demo-skill', 'SKILL.md')), '目标文件已落盘');
  r = await api('/api/push', 'POST', { key, target: 'beta' });
  assert(r.status === 409 && r.data.conflict, '同名冲突返回 409');

  r = await api('/api/state');
  const betaKey = r.data.skills.find(s => s.agentId === 'beta').key;
  r = await api('/api/delete', 'POST', { key: betaKey });
  assert(r.data.ok, '删除进回收站');
  r = await api('/api/backups');
  const bid = r.data.data[0].id;
  assert(!!bid, '备份记录存在');
  r = await api('/api/restore', 'POST', { id: bid });
  assert(r.data.ok && fs.existsSync(path.join(AG_B, 'demo-skill', 'SKILL.md')), '恢复成功');
  r = await api('/api/delete', 'POST', { key: betaKey });
  r = await api('/api/backups');
  r = await api('/api/purge', 'POST', { id: r.data.data[0].id });
  assert(r.data.ok, '永久删除成功');

  r = await api('/api/settings', 'POST', { data: { theme: 'dark', lang: 'en' } });
  r = await api('/api/settings', 'POST', { data: { lang: 'zh-TW' } });
  assert(r.data.data.theme === 'dark' && r.data.data.lang === 'zh-TW', '设置合并写入（不丢 theme）');

  r = await api('/api/scan', 'POST', {});
  assert(r.data.count === 1, '手动强制扫描');
  r = await api('/api/discover-local', 'POST', {});
  assert(Array.isArray(r.data.data), '本地发现接口正常');
  r = await api('/api/update/check');
  assert(r.data.current === '2.6.0', '更新检查返回当前版本');

  // ZIP 安装 + 路径穿越防护
  const { execFileSync } = require('child_process');
  const goodZip = path.join(HOME, 'good.zip');
  const evilZip = path.join(HOME, 'evil.zip');
  execFileSync('python', ['-c',
    'import zipfile,sys;z=zipfile.ZipFile(sys.argv[1],"w");z.writestr("zip-skill/SKILL.md","---\\nname: zip-skill\\n---\\n# Zip");z.close()',
    goodZip]);
  execFileSync('python', ['-c',
    'import zipfile,sys;z=zipfile.ZipFile(sys.argv[1],"w");z.writestr("../evil.txt","bad");z.close()',
    evilZip]);
  r = await api('/api/install', 'POST', { source: 'zip', value: goodZip, target: 'beta' });
  assert(r.data.ok && fs.existsSync(path.join(AG_B, 'zip-skill', 'SKILL.md')), 'ZIP 安装成功');
  r = await api('/api/install', 'POST', { source: 'zip', value: evilZip, target: 'beta' });
  assert(r.status === 500 && String(r.data.error).includes('非法路径'), 'ZIP 路径穿越被拒绝');

  console.log('\nHOME=', HOME);
  await srv.close();
  fs.rmSync(HOME, { recursive: true, force: true });
  console.log('\nALL BACKEND TESTS PASSED');
})().catch(e => { console.error(e); process.exit(1); });
