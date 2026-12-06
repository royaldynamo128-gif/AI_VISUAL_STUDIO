#!/usr/bin/env node
/**
 * Scene image generator for Chapters 11-20 (text-to-image, single pass, zero compositing).
 * Usage:
 *   node gen_image.mjs --out <path.png> --prompt <text> | --prompt-file <file.txt> [--size 1344x768] [--retries 4]
 */
import ZAI from 'z-ai-web-dev-sdk';
import fs from 'fs';
import path from 'path';

function parseArgs(argv) {
  const a = { refs: [], size: '1344x768', retries: 4 };
  for (let i = 0; i < argv.length; i++) {
    const t = argv[i];
    if (t === '--out') a.out = argv[++i];
    else if (t === '--prompt') a.prompt = argv[++i];
    else if (t === '--prompt-file') a.promptFile = argv[++i];
    else if (t === '--ref') a.refs.push(argv[++i]);
    else if (t === '--size') a.size = argv[++i];
    else if (t === '--retries') a.retries = parseInt(argv[++i], 10);
  }
  if (a.promptFile) a.prompt = fs.readFileSync(a.promptFile, 'utf8').trim();
  if (!a.out || !a.prompt) {
    console.error('gen_image: --out and --prompt are required');
    process.exit(2);
  }
  return a;
}

async function attempt(zai, a) {
  const resp = await zai.images.generations.create({ prompt: a.prompt, size: a.size });
  return resp.data?.[0]?.base64;
}

async function main() {
  const a = parseArgs(process.argv.slice(2));
  const zai = await ZAI.create();
  let lastErr = null;
  for (let i = 1; i <= a.retries; i++) {
    try {
      const b64 = await attempt(zai, a);
      if (!b64) throw new Error('empty response (no base64 image)');
      fs.mkdirSync(path.dirname(a.out), { recursive: true });
      fs.writeFileSync(a.out, Buffer.from(b64, 'base64'));
      const kb = Math.round(fs.statSync(a.out).size / 1024);
      console.log(`OK ${a.out} (${kb} KB, try ${i})`);
      return 0;
    } catch (e) {
      lastErr = e;
      const msg = String(e && e.message || e);
      console.error(`gen_image try ${i}/${a.retries} failed: ${msg.slice(0, 200)}`);
      const is429 = /429|Too many/i.test(msg);
      const waitMs = is429 ? 45000 * i : 4000 * i;
      if (i < a.retries) await new Promise((r) => setTimeout(r, waitMs));
    }
  }
  console.error(`gen_image FAILED after ${a.retries} tries: ${String(lastErr && lastErr.message || lastErr).slice(0, 300)}`);
  return 1;
}

process.exit(await main());
