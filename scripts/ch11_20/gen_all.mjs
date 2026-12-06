#!/usr/bin/env node
/**
 * Chapters 11-20 batch scene-image generator (resumable, patient 429 backoff).
 * Usage:
 *   node scripts/ch11_20/gen_all.mjs [--chapters 11,12] [--concurrency 2] [--max-retries 40]
 *
 * For every scene in storyboards/my_house_of_horrors/chapter_0NN_aligned.json:
 *   - skips scenes whose final image already exists (illustration_path) -> fully resumable
 *   - generates 1344x768 via z-ai-web-dev-sdk (same request shape as gen_image.mjs)
 *   - finalizes to the studio's 1920x1080 canon via scripts/ch11_20/finalize_image.py
 * Progress is written to /tmp/gen_status.json after every event (atomic rewrite).
 */
import ZAI from 'z-ai-web-dev-sdk';
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';

const REPO = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const SB_DIR = path.join(REPO, 'storyboards', 'my_house_of_horrors');
const STATUS = '/tmp/gen_status.json';

function parseArgs(argv) {
  const a = { chapters: null, concurrency: 2, maxRetries: 40 };
  for (let i = 0; i < argv.length; i++) {
    const t = argv[i];
    if (t === '--chapters') a.chapters = argv[++i].split(',').map((s) => Number(s));
    else if (t === '--concurrency') a.concurrency = Math.max(1, parseInt(argv[++i], 10) || 1);
    else if (t === '--max-retries') a.maxRetries = parseInt(argv[++i], 10) || 40;
  }
  return a;
}

const state = { started_at: new Date().toISOString(), done: 0, skipped: 0, failed: [], last_event: null };
function saveState() {
  try { fs.writeFileSync(STATUS, JSON.stringify(state, null, 2)); } catch { /* ignore */ }
}
function log(line) { console.log(`[${new Date().toISOString().slice(11, 19)}] ${line}`); }

async function genScene(zai, sc, opts) {
  const finalAbs = path.join(REPO, sc.illustration_path);
  if (fs.existsSync(finalAbs)) { state.skipped++; return 'skip'; }
  fs.mkdirSync(path.dirname(finalAbs), { recursive: true });
  const rawAbs = path.join('/tmp', `raw_${path.basename(finalAbs)}`);
  for (let i = 1; i <= opts.maxRetries; i++) {
    try {
      const resp = await zai.images.generations.create({ prompt: sc.prompt, size: '1344x768' });
      const b64 = resp.data?.[0]?.base64;
      if (!b64) throw new Error('empty response (no base64 image)');
      fs.writeFileSync(rawAbs, Buffer.from(b64, 'base64'));
      execFileSync('python3', ['scripts/ch11_20/finalize_image.py', rawAbs, finalAbs], { cwd: REPO, stdio: 'pipe' });
      fs.rmSync(rawAbs, { force: true });
      state.done += 1;
      state.last_event = { scene: sc.scene_id, at: new Date().toISOString() };
      saveState();
      log(`OK ${sc.scene_id} (${state.done} generated)`);
      return 'ok';
    } catch (e) {
      const msg = String((e && e.message) || e);
      if (i >= opts.maxRetries) break;
      const is429 = /429|too many/i.test(msg);
      const waitMs = is429 ? Math.min(180000, 75000 * i) : 10000;
      log(`retry ${sc.scene_id} ${i}/${opts.maxRetries} ${is429 ? '429' : 'err'}: ${msg.slice(0, 120)} -> wait ${Math.round(waitMs / 1000)}s`);
      await new Promise((r) => setTimeout(r, waitMs));
    }
  }
  state.failed.push(sc.scene_id);
  saveState();
  log(`FAILED ${sc.scene_id}`);
  return 'failed';
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const chapters = opts.chapters && opts.chapters.length ? opts.chapters : Array.from({ length: 10 }, (_, i) => 11 + i);
  const jobs = [];
  for (const ch of chapters) {
    const alignedPath = path.join(SB_DIR, `chapter_${String(ch).padStart(3, '0')}_aligned.json`);
    if (!fs.existsSync(alignedPath)) { log(`MISSING aligned JSON for chapter ${ch} (run build_storyboard_alignment.py ${ch} first)`); continue; }
    const aligned = JSON.parse(fs.readFileSync(alignedPath, 'utf8'));
    for (const sc of aligned.scenes) jobs.push(sc);
  }
  state.total = jobs.length;
  saveState();
  log(`chapters ${chapters.join(',')} -> ${jobs.length} scenes, concurrency ${opts.concurrency}, max-retries ${opts.maxRetries}`);
  const zai = await ZAI.create();
  let idx = 0;
  async function worker() {
    for (;;) {
      const i = idx++;
      if (i >= jobs.length) return;
      await genScene(zai, jobs[i], opts);
    }
  }
  await Promise.all(Array.from({ length: opts.concurrency }, () => worker()));
  log(`FINISHED done=${state.done} skipped=${state.skipped} failed=${state.failed.length}`);
  saveState();
}

main().catch((e) => { console.error('gen_all fatal:', e); process.exit(1); });
