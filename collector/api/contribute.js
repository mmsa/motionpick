import {admit} from '../lib/quota.js';
import { put } from '@vercel/blob';

function validPhase(phase) {
  return Array.isArray(phase) && phase.length === 6 && phase.every((v, i) =>
    (v === null && [0, 3, 4].includes(i)) ||
    (Number.isSafeInteger(v) && v >= 0 && v <= 2147483647));
}

export default async function contribute(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Content-Type', 'text/plain; charset=utf-8');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).end('POST required.');
  }
  if (Number(req.headers['content-length']) > 2048) return res.status(413).end();
  if (req.headers['content-type']?.split(';')[0] !== 'application/x-www-form-urlencoded') {
    return res.status(415).end();
  }
  const body = typeof req.body === 'string' ? Object.fromEntries(new URLSearchParams(req.body)) : req.body;
  if (body?.agreement !== 'human-v1' || Object.keys(body).length !== 2 ||
      typeof body.summary !== 'string' || body.summary.length > 768) {
    return res.status(400).end('A timing summary and explicit consent are required.');
  }
  let row;
  try { row = JSON.parse(body.summary); } catch { return res.status(400).end('Invalid summary.'); }
  if (row?.task !== 'reaction-v1' || row.consent !== 'model-training-evaluation-v1' ||
      Object.keys(row).length !== 4 || typeof row.run_id !== 'string' ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(row.run_id) ||
      !Array.isArray(row.phases) || row.phases.length !== 2 || !row.phases.every(validPhase)) {
    return res.status(400).end('Invalid timing measurements.');
  }
  const record = {task: row.task, run_id: row.run_id, phases: row.phases,
    consent: row.consent, operator_self_report: 'human'};
  if (!await admit(req, res)) return;
  try {
    await put('contributions/' + row.run_id + '.json', JSON.stringify(record), {
      access: 'private', addRandomSuffix: false, allowOverwrite: false, contentType: 'application/json'
    });
  } catch {
    return res.status(503).end('Unable to save this contribution. Your original form submission is unaffected.');
  }
  return res.status(201).end('Thank you. Your timing summary was saved privately for MotionPick research.');
}
