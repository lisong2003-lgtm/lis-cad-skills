#!/usr/bin/env node
// cad-suite Pay Skill 客户端驱动（Node 22 标准库，无三方依赖）
// 配套服务端：alipay-aipay-projects/cad-suite-pay（POST /v1/run，402 + Payment-Needed / Payment-Proof）
//
// 用法：
//   node pay-driver.mjs probe    --file <dxf>                          拿 402 账单
//   node pay-driver.mjs pay      --order <out_trade_no>                引导支付（alipay-bot，失败退出码 2）
//   node pay-driver.mjs complete --file <dxf> --proof <base64url>      带 Payment-Proof 取货
//   node pay-driver.mjs license-probe --files <图纸|目录>               本地识图按图账单（只发元数据）
//   node pay-driver.mjs license-pay --order <out_trade_no>              支付本地识图订单
//   node pay-driver.mjs license-complete --files <图纸|目录> --proof ... 取得短时 License 票据
//   node pay-driver.mjs license-validate                                 校验票据（正式流程前置）
//   node pay-driver.mjs license-ack                                     本地流程成功后确认履约
//   node pay-driver.mjs ack      --order <out_trade_no>                打印云端订单状态摘要
//
// 环境变量：CAD_SUITE_BASE（默认 https://43-132-217-234.sslip.io，生产公网入口）；
// CAD_SUITE_STATE_DIR（可选，覆盖临时订单目录，便于隔离测试）
// 安全：probe 只发文件名/大小/SHA-256，图纸字节仅在 complete 上传；
// 不打印 Payment-Proof 全文、私钥、token；proof 只回显前 8 位 + 长度。
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { chmodSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { basename, extname, join, resolve } from 'node:path';

const BASE = (process.env.CAD_SUITE_BASE || 'https://43-132-217-234.sslip.io').replace(/\/$/, '');
const RESOURCE_URL = `${BASE}/v1/run`;
const LICENSE_URL = `${BASE}/v1/license`;

const args = process.argv.slice(2);
const command = args[0];
const opts = {};
for (let i = 1; i < args.length; i++) {
  const a = args[i];
  if (a.startsWith('--')) {
    const key = a.slice(2);
    const next = args[i + 1];
    if (next && !next.startsWith('--')) {
      if (key === 'files' && opts[key]) opts[key] = `${opts[key]},${next}`;
      else opts[key] = next;
      i++;
    }
    else opts[key] = true;
  }
}

function stateDir() {
  const d = process.env.CAD_SUITE_STATE_DIR || join(homedir(), '.cad-suite', 'pay-state');
  mkdirSync(d, { recursive: true });
  try { chmodSync(d, 0o700); } catch {}
  return d;
}

function metaPath() { return join(stateDir(), 'meta.json'); }

function loadMeta() {
  const p = metaPath();
  if (!existsSync(p)) throw new Error('缺少 meta.json，请先执行 probe');
  return JSON.parse(readFileSync(p, 'utf8'));
}

function saveMeta(meta) {
  writeFileSync(metaPath(), JSON.stringify(meta, null, 2));
  try { chmodSync(metaPath(), 0o600); } catch {}
}

function describeProof(proof) {
  return `${String(proof).slice(0, 8)}…(len=${proof.length})`;
}

function decodeBill(needed) {
  return JSON.parse(Buffer.from(needed, 'base64url').toString('utf8'));
}

function fingerprint(parts) {
  const canonical = parts.map(([name, size, sha]) => `${sha}:${size}:${name}`).join('\n');
  return createHash('sha256').update(canonical).digest('hex');
}

function fileParts(filePath) {
  const buf = readFileSync(filePath);
  const sha256 = createHash('sha256').update(buf).digest('hex');
  return [basename(filePath), buf.length, sha256];
}

function licenseParts(filePath) {
  const buf = readFileSync(filePath);
  const kind = extname(filePath).toLowerCase();
  if (!['.dwg', '.dxf', '.dwt', '.pdf', '.json'].includes(kind)) {
    throw new Error(`不支持的文件类型：${kind || '(无扩展名)'}`);
  }
  return { kind, size: buf.length, sha256: createHash('sha256').update(buf).digest('hex') };
}

function inputPaths(o) {
  const values = [];
  if (o.files) values.push(...String(o.files).split(','));
  if (o.file) values.push(String(o.file));
  return values.filter(Boolean);
}

function licensePayload(o, operation = 'recognize') {
  const rawPaths = inputPaths(o);
  if (!rawPaths.length) throw new Error('缺少 --files <图纸或目录>');
  const allowed = ['.dwg', '.dxf', '.dwt', '.pdf', '.json'];
  const walk = (p) => {
    const abs = resolve(p);
    const st = statSync(abs);
    if (st.isDirectory()) {
      return readdirSync(abs, {withFileTypes: true}).flatMap(e => walk(join(abs, e.name)));
    }
    if (!allowed.includes(extname(abs).toLowerCase())) {
      throw new Error(`不支持的文件类型：${abs}`);
    }
    return [abs];
  };
  const paths = rawPaths.flatMap(walk);
  if (!paths.length) throw new Error('目录中没有可计费的图纸或产物');
  const items = [];
  for (const fp of paths) {
    items.push(licenseParts(fp));
  }
  const unique = [...new Map(items.map(item => [`${item.sha256}:${item.size}:${item.kind}`, item])).values()]
    .sort((a, b) => `${a.sha256}:${a.size}:${a.kind}`.localeCompare(`${b.sha256}:${b.size}:${b.kind}`));
  return { operation, files: unique };
}

function licenseFingerprint(items) {
  return createHash('sha256')
    .update(items.map(i => `${i.sha256}:${i.size}:${i.kind}`).join('\n'))
    .digest('hex');
}

function postLicense(body, headers = {}) {
  return fetch(LICENSE_URL, {
    method: 'POST',
    headers: {'Content-Type': 'application/json', ...headers},
    body: JSON.stringify(body),
  });
}

function multipartFiles(filePaths) {
  const fd = new FormData();
  for (const fp of filePaths) {
    const buf = readFileSync(fp);
    fd.append('files[]', new Blob([buf], { type: 'application/octet-stream' }), basename(fp));
  }
  return fd;
}

function postRun(body, headers = {}) {
  return fetch(RESOURCE_URL, { method: 'POST', headers, body });
}

// 本地预检：读不出结构的图纸不该走到付款那一步（服务端 0.4.8 起也会在验付后拦一道）
// 判据与服务端 main.py 的 _parseable 保持一致：够大的文件 + 结构标记
const MIN_BYTES = 512;
function precheck(filePath) {
  const buf = readFileSync(filePath);
  const ext = (filePath.match(/\.[a-z0-9]+$/i) || [''])[0].toLowerCase();
  if (buf.length < MIN_BYTES) {
    return `文件只有 ${buf.length} B（< ${MIN_BYTES}），装不下有效图纸`;
  }
  const head = buf.subarray(0, 4096);
  if (ext === '.dxf' && !head.includes(Buffer.from('SECTION'))) {
    return 'DXF 头部缺 SECTION 段，读不出结构';
  }
  if ((ext === '.dwg' || ext === '.dwt') && !head.subarray(0, 6).toString('latin1').startsWith('AC10')) {
    return 'DWG/DWT 缺 AC10xx 魔数';
  }
  return '';
}

// ── probe：未付款拿 402 账单 ──
async function probe(o) {
  if (!o.file) throw new Error('缺少 --file <dxf>');
  const bad = precheck(o.file);
  if (bad) throw new Error(`预检未通过，未发起请求、未生成账单：${bad}`);
  const [filename, size, sha256] = fileParts(o.file);
  const probeBody = JSON.stringify({
    probe: true,
    files: [{ filename, size, sha256 }],
  });
  const res = await postRun(probeBody, {'Content-Type': 'application/json'});
  if (res.status === 200) {
    console.log('已支付/直接返回结果：\n', (await res.text()).slice(0, 2000));
    return;
  }
  if (res.status !== 402) throw new Error('意外状态码 ' + res.status + ' ' + (await res.text()).slice(0, 200));
  const needed = res.headers.get('Payment-Needed');
  if (!needed) throw new Error('402 缺少 Payment-Needed 头');
  const bill = decodeBill(needed);
  const proto = bill.protocol || {};
  const body = await res.json().catch(() => ({}));
  const meta = {
    resourceUrl: RESOURCE_URL,
    outTradeNo: proto.out_trade_no || body.out_trade_no,
    amount: proto.amount || body.amount,
    payBefore: proto.pay_before || '',
    resourceId: proto.resource_id || '',
    file: { filename, size, sha256 },
    fileFingerprint: fingerprint([[filename, size, sha256]]),
    needed,
  };
  saveMeta(meta);
  console.log(`402 账单已生成：¥${meta.amount}，订单号 ${meta.outTradeNo}，付款截止 ${meta.payBefore}`);
  console.log('下一步：node pay-driver.mjs pay --order ' + meta.outTradeNo);
}

// ── license-probe：本地正式识图按图收费；只发类型/大小/哈希 ──
async function licenseProbe(o) {
  const payload = licensePayload(o, o.operation || 'recognize');
  const res = await postLicense(payload);
  if (res.status !== 402) throw new Error('意外状态码 ' + res.status + ' ' + (await res.text()).slice(0, 300));
  const needed = res.headers.get('Payment-Needed');
  if (!needed) throw new Error('402 缺少 Payment-Needed 头');
  const bill = decodeBill(needed);
  const proto = bill.protocol || {};
  const body = await res.json().catch(() => ({}));
  const meta = {
    resourceUrl: LICENSE_URL,
    outTradeNo: proto.out_trade_no || body.out_trade_no,
    amount: proto.amount || body.amount,
    payBefore: proto.pay_before || '',
    resourceId: proto.resource_id || '/v1/license',
    operation: payload.operation,
    files: payload.files,
    fileCount: payload.files.length,
    fileFingerprint: licenseFingerprint(payload.files),
    needed,
  };
  saveMeta(meta);
  console.log(`本地识图 402 账单：¥${meta.amount}（${meta.fileCount} 张），订单号 ${meta.outTradeNo}，付款截止 ${meta.payBefore}`);
  console.log('下一步：node pay-driver.mjs license-pay --order ' + meta.outTradeNo);
}

// ── license-complete：验付后签发本机正式识图票据；不上传图纸字节 ──
async function licenseComplete(o) {
  if (!o.proof) throw new Error('缺少 --proof <base64url>');
  const meta = loadMeta();
  if (!meta.outTradeNo) throw new Error('meta.json 缺 outTradeNo，请重新执行 license-probe');
  let payload;
  if (inputPaths(o).length) {
    payload = licensePayload(o, meta.operation || 'recognize');
    if (licenseFingerprint(payload.files) !== meta.fileFingerprint) {
      throw new Error('本地文件与 license-probe 指纹不一致；未请求签发、未上传图纸');
    }
  } else {
    payload = {operation: meta.operation || 'recognize', files: meta.files};
  }
  const proof = String(o.proof);
  const res = await postLicense(payload, {
    'Payment-Proof': proof,
    'X-Order-No': meta.outTradeNo,
  });
  if (res.status !== 200) {
    throw new Error('未取得授权票据（HTTP ' + res.status + '）：' +
      (await res.text()).slice(0, 500));
  }
  const body = await res.json();
  const ticket = body.ticket || res.headers.get('License-Ticket') || '';
  if (!ticket.startsWith('v1.')) throw new Error('服务端未返回有效 License 票据');
  const validation = res.headers.get('License-Validation') || '';
  saveMeta({
    ...meta,
    ticket,
    ticketPreview: `${ticket.slice(0, 8)}…(len=${ticket.length})`,
    expiresAt: body.expires_at || '',
    tradeNo: body.trade_no || meta.tradeNo || '',
    proofPreview: describeProof(proof),
    validation,
  });
  console.log(`授权票据已签发：${meta.fileCount} 张，¥${meta.amount}，到期 ${body.expires_at || '以票据为准'}`);
  console.log('下一步：用同目录文件执行正式识图，成功后 node pay-driver.mjs license-ack');
}

function licenseValidate(o) {
  const meta = loadMeta();
  if (!meta.ticket) throw new Error('缺少已签发 License 票据，请先执行 license-complete');
  const payload = {operation: meta.operation || 'recognize', files: meta.files, action: 'validate'};
  return postLicense(payload, {Authorization: `License ${meta.ticket}`}).then(async res => {
    if (res.status !== 200) throw new Error('票据校验失败：' + (await res.text()).slice(0, 300));
    const body = await res.json();
    saveMeta({...meta, lastValidation: body});
    console.log(`票据有效：订单 ${body.out_trade_no}，trade_no ${body.trade_no}，到期 ${body.expires_at || '以票据为准'}`);
  });
}

function licenseAck(o) {
  const meta = loadMeta();
  if (!meta.ticket) throw new Error('缺少已签发 License 票据，请先执行 license-complete');
  if (o.order && meta.outTradeNo !== o.order) throw new Error('订单号与本地状态不一致');
  return postLicense({
    operation: meta.operation || 'recognize', files: meta.files, action: 'ack',
  }, {Authorization: `License ${meta.ticket}`}).then(async res => {
    if (res.status !== 200) throw new Error('履约确认失败：' + (await res.text()).slice(0, 300));
    const body = await res.json();
    saveMeta({...meta, acknowledged: true, lastAck: body});
    console.log(`已确认履约：${body.out_trade_no}${body.already_fulfilled ? '（幂等重复确认）' : ''}`);
  });
}

// ── pay：调官方买家支付能力；失败则提示手动支付，退出码 2 ──
function pay(o) {
  const meta = o.order ? loadMeta() : loadMeta();
  if (o.order && meta.outTradeNo !== o.order) {
    throw new Error(`meta 中的订单号 ${meta.outTradeNo} 与 --order ${o.order} 不一致`);
  }
  const challengePath = join(stateDir(), 'payment-needed.txt');
  writeFileSync(challengePath, meta.needed);
  return new Promise((resolve) => {
    const p = spawn('alipay-bot', [
      '402-buyer-pay', '-m', 'POST', '-r', meta.resourceUrl,
      '-f', challengePath,
    ], { stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '', err = '';
    p.stdout.on('data', d => { out += d; });
    p.stderr.on('data', d => { err += d; });
    p.on('error', () => {
      console.error('alipay-bot 不可用。请手动完成支付（支付宝 AI 按量付费），然后执行 complete。');
      resolve(2);
    });
    p.on('close', (code) => {
      if (code === 0) {
        if (out.trim()) console.log(out.trim());
        console.log('请用户本人完成支付宝付款，付款后执行 complete。');
        resolve(0);
      } else {
        if (err.trim()) console.error(err.trim().slice(0, 500));
        console.error('alipay-bot 下单失败（退出码 ' + code + '）。请手动完成支付，然后执行 complete。');
        resolve(2);
      }
    });
  }).then(code => { if (code !== 0) process.exit(code); });
}

// ── complete：带 Payment-Proof 取货；服务端同步处理 ──
async function complete(o) {
  if (!o.file) throw new Error('缺少 --file <dxf>');
  if (!o.proof) throw new Error('缺少 --proof <base64url>');
  const proof = String(o.proof);
  const meta = loadMeta();
  if (!meta.outTradeNo) throw new Error('meta.json 缺 outTradeNo，请重新执行 probe');
  const headers = { 'Payment-Proof': proof, 'X-Order-No': meta.outTradeNo };
  const res = await fetch(RESOURCE_URL, {
    method: 'POST', headers,
    body: multipartFiles([o.file]),
  });
  if (res.status === 402) {
    throw new Error('验付未通过（凭证无效/过期/金额不符），请先完成付款。不重复扣费，凭原凭证重试。');
  }
  if (res.status === 409) {
    throw new Error('图纸与 probe 时绑定的 SHA-256 不一致，未交付、未做履约确认；请用原文件重试或查单退款。');
  }
  if (res.status !== 200) {
    throw new Error('意外状态码 ' + res.status + ' ' + (await res.text()).slice(0, 300));
  }
  const j = await res.json();
  const validation = res.headers.get('Payment-Validation') || '';
  saveMeta({ ...meta, tradeNo: j.trade_no || meta.tradeNo, proofPreview: describeProof(proof), validation });
  console.log('取货成功：');
  const content = j.content || {};
  if (content.report_md) console.log(content.report_md.slice(0, 3000));
  else console.log(JSON.stringify(content, null, 2).slice(0, 3000));
  console.log(`\ntrade_no=${j.trade_no}  already_fulfilled=${j.already_fulfilled}  validation=${validation.slice(0, 12)}…(len=${validation.length})`);
  console.log('下一步：node pay-driver.mjs ack --order ' + meta.outTradeNo);
}

// ── ack：打印履约与订单状态 ──
function ack(o) {
  const meta = loadMeta();
  if (o.order && meta.outTradeNo !== o.order) {
    throw new Error(`meta 中的订单号 ${meta.outTradeNo} 与 --order ${o.order} 不一致`);
  }
  console.log('订单状态摘要：');
  console.log(`  out_trade_no : ${meta.outTradeNo}`);
  console.log(`  amount       : ¥${meta.amount}`);
  console.log(`  pay_before   : ${meta.payBefore}`);
  console.log(`  trade_no     : ${meta.tradeNo || '（未取货）'}`);
  console.log(`  proof        : ${meta.proofPreview || '（未取货）'}`);
  if (meta.validation) console.log(`  Payment-Validation : ${meta.validation.slice(0, 12)}…(len=${meta.validation.length})`);
  console.log(meta.tradeNo
    ? '  状态：已取货并履约确认（同单重试不重复扣费）。'
    : '  状态：尚未取货。付款后执行 complete。');
}

const handlers = {
  probe, pay, complete, ack,
  'license-probe': licenseProbe,
  'license-pay': pay,
  'license-complete': licenseComplete,
  'license-validate': licenseValidate,
  'license-ack': licenseAck,
};
if (!command || !handlers[command]) {
  console.error('用法：node pay-driver.mjs <probe|license-probe|license-pay|license-complete|license-validate|license-ack|ack> [参数]，详见文件头注释');
  process.exit(1);
}
Promise.resolve(handlers[command](opts)).catch(e => {
  console.error('错误：' + e.message);
  process.exit(1);
});
