import { link, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';

export const jsonBytes = value => JSON.stringify(value, null, 2) + '\n';

// Hard-link publishes the complete file with an exclusive destination, even
// when two builders share the same input directory. A crashed writer can
// leave an unreferenced temporary file but never a partial checkpoint.
export async function publishJson(path, value) {
  const temp = path + '.' + randomUUID() + '.partial';
  const content = jsonBytes(value);
  try {
    await writeFile(temp, content, { flag: 'wx' });
    try {
      await link(temp, path);
    } catch (error) {
      if (error.code !== 'EEXIST' || await readFile(path, 'utf8') !== content) throw error;
    }
  } finally {
    await rm(temp, { force: true });
  }
}

export async function openCheckpoints(directory, lock) {
  const fingerprint = digest(lock);
  const scope = join(directory, fingerprint);
  await mkdir(scope, { recursive: true });
  await publishJson(join(scope, 'source-lock.json'), lock);
  const telemetry = [];
  return { fingerprint, scope, telemetry, async stage(name, compute) {
    if (!/^[a-z][a-z0-9-]*$/.test(name)) throw Error('Invalid stage name');
    const started = process.hrtime.bigint();
    const path = join(scope, name + '.json');
    let cached = false;
    let envelope;
    try {
      envelope = JSON.parse(await readFile(path, 'utf8'));
      if (envelope.input !== fingerprint || envelope.stage !== name || envelope.sha256 !== digest(envelope.payload)) {
        throw Error('Checkpoint checksum mismatch: ' + name);
      }
      cached = true;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      const payload = await compute();
      envelope = { input: fingerprint, stage: name, sha256: digest(payload), payload };
      await publishJson(path, envelope);
    }
    telemetry.push({ name, cached, ms: Number(process.hrtime.bigint() - started) / 1e6,
      maxRSSKiB: process.resourceUsage().maxRSS });
    return envelope.payload;
  } };
}
