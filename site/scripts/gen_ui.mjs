// Pieces of the site's interface drawn by the picture generator in the manner of the game's screens
// (Codex' built-in image generation, called as in tools/nebula_photo/gen.mjs).
//
//   node site/scripts/gen_ui.mjs <reference.png> <output.png> --prompt <name> [--size 1536x1024]
//
// The reference sheet goes with the request from site/scripts/prompts/<name>.txt; the generator's
// picture is copied to <output.png>, the exchange to <output>.log.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const sharp = createRequire(path.join(ROOT, 'audit', 'package.json'))('sharp');
const IMAGES = path.join(process.env.CODEX_HOME || path.join(os.homedir(), '.codex'), 'generated_images');
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const [input, output] = args;
const size = opt('--size', '1536x1024');
const prompt = fs.readFileSync(path.join(HERE, 'prompts', opt('--prompt') + '.txt'), 'utf8');

const task = 'Документацию и файлы проекта не читай и не меняй. Сделай ОДНУ картинку встроенным генератором изображений (image generation), '
  + `размером ${size}, один раз, без браузера и без управления компьютером. `
  + 'К этому сообщению приложена картинка — передай её генератору как образец манеры. '
  + 'Задание генератору:\n\n' + prompt + '\n\nПосле генерации ничего больше не делай.';
const text = await new Promise((resolve) => {
  const child = spawn('codex', ['exec', '--approve-for-me', '-c', 'model_reasoning_effort=low', '-i', `"${input}"`, '-'], { shell: process.platform === 'win32' });
  let out = '';
  const timer = setTimeout(() => child.kill(), 15 * 60 * 1000);
  child.stdout.on('data', (d) => { out += d; });
  child.stderr.on('data', (d) => { out += d; });
  child.on('close', () => { clearTimeout(timer); resolve(out); });
  child.stdin.end(task);
});
fs.writeFileSync(output.replace(/\.png$/i, '') + '.log', text);
const session = /session id:\s*([0-9a-f-]{20,})/i.exec(text)?.[1];
const folder = session ? path.join(IMAGES, session) : '';
const made = folder && fs.existsSync(folder)
  ? fs.readdirSync(folder).filter((x) => /\.(png|webp|jpe?g)$/i.test(x)).map((x) => path.join(folder, x)).sort((p, q) => fs.statSync(p).mtimeMs - fs.statSync(q).mtimeMs)
  : [];
if (!made.length) { console.log('no picture (see the log)'); process.exit(1); }
await sharp(made[made.length - 1]).png().toFile(output);
const m = await sharp(output).metadata();
console.log(`${output}: ${m.width}x${m.height}`);
