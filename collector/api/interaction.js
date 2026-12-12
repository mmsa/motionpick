import {admit} from '../lib/quota.js';
import {put} from '@vercel/blob';
import assessInteraction from '../../motionpick/assessment.cjs';

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return res.status(405).end();
  if (req.headers['content-type']?.split(';')[0] !== 'application/x-www-form-urlencoded') return res.status(415).end();
  if (Number(req.headers['content-length']) > 2048) return res.status(413).end();
  const body = typeof req.body === 'string' ? Object.fromEntries(new URLSearchParams(req.body)) : req.body;
  if (!body || Object.keys(body).length !== 1 || typeof body.summary !== 'string' || body.summary.length > 768) return res.status(400).end();
  let row, assessment;
  try {
    row = JSON.parse(body.summary);
    if (row.consent !== 'interaction-training-v1' || Object.keys(row).length !== 3 ||
        typeof row.id !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(row.id) ||
        Object.keys(row.counters).length !== 6) return res.status(400).end();
    assessment = assessInteraction(row.counters);
  } catch { return res.status(400).end(); }
  const record = {id: row.id, consent: row.consent, counters: row.counters, assessment, ground_truth: null};
  if (!await admit(req, res)) return;
  try {
    await put('interactions/' + row.id + '.json', JSON.stringify(record), {
      access: 'private', addRandomSuffix: false, allowOverwrite: false, contentType: 'application/json'
    });
  } catch { return res.status(503).end(); }
  return res.status(201).json({id: row.id, assessment});
}
