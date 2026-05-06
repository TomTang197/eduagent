import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const contracts = readFileSync(new URL('../src/api/contracts.ts', import.meta.url), 'utf8');
const backendHandlers = readFileSync(
  new URL('../../backend/app/api/handlers.py', import.meta.url),
  'utf8',
);

const expectedPaths = [
  '/health',
  '/auth/login',
  '/knowledge/documents',
  '/qa/answer',
  '/grading/submissions',
  '/resumes/reviews',
  '/interviews',
  '/pipelines/run',
  '/jobs',
  '/jobs/{job_id}',
];

for (const path of expectedPaths) {
  assert.ok(contracts.includes(`path: '${path}'`), `frontend route missing ${path}`);
  assert.ok(backendHandlers.includes(`path="${path}"`), `backend manifest missing ${path}`);
}

console.log('frontend API contract validation passed');
