import {createHash} from 'node:crypto';
import {get, put, BlobPreconditionFailedError} from '@vercel/blob';

export const limits = Object.freeze({minute: 5, day: 30, total: 500});

// Public origins are accounting buckets, not authenticated tenants. The shared
// ceiling still applies if a caller changes its asserted origin.
export function appKey(origin) {
  let site = 'unattributed';
  try {
    const parsed = new URL(origin);
    if (parsed.protocol === 'https:' && parsed.origin === origin) site = origin;
  } catch {}
  return createHash('sha256').update(site).digest('hex').slice(0, 32);
}

export function reserve(state, key, now) {
  const minute = Math.floor(now / 60000);
  const day = Math.floor(now / 86400000);
  const app = state.apps[key] ?? {};
  const today = app.day === day ? app.today : 0;
  const recent = app.minute === minute ? app.recent : 0;
  if (state.total >= limits.total) {
    const date = new Date(now);
    return Math.ceil((Date.UTC(date.getUTCFullYear(), date.getUTCMonth()+1, 1) - now)/1000);
  }
  if (today >= limits.day) return Math.ceil(((day+1)*86400000-now)/1000);
  if (recent >= limits.minute) return Math.ceil(((minute+1)*60000-now)/1000);
  state.total++;
  state.apps[key] = {minute, recent: recent+1, day, today: today+1};
  return 0;
}

export async function admit(req, res) {
  const now = Date.now();
  const key = appKey(req.headers.origin);
  const path = 'quota/' + new Date(now).toISOString().slice(0,7) + '.json';
  try {
    for (let attempt = 0; attempt < 3; attempt++) {
      const previous = await get(path, {access:'private', useCache:false});
      const state = previous ? await new Response(previous.stream).json() : {total:0, apps:{}};
      if (!Number.isSafeInteger(state.total) || state.total < 0 || !state.apps) throw new Error('Invalid ledger');
      const delay = reserve(state, key, now);
      if (delay) {
        res.setHeader('Retry-After', String(delay));
        res.status(429).end('Collector quota reached.');
        return false;
      }
      try {
        await put(path, JSON.stringify(state), {access:'private', addRandomSuffix:false,
          allowOverwrite:!!previous, ...(previous ? {ifMatch:previous.blob.etag} : {})});
        return true;
      } catch (err) {
        // Two new-month creators may race. Re-read before attempting another reservation.
        if (previous && !(err instanceof BlobPreconditionFailedError)) throw err;
      }
    }
  } catch {}
  res.setHeader('Retry-After','60');
  res.status(503).end('Collector busy. Form submission is unaffected.');
  return false;
}
