import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const files = {
  router: new URL('../src/router/index.ts', import.meta.url),
  student: new URL('../src/views/StudentView.vue', import.meta.url),
  teacher: new URL('../src/views/TeacherView.vue', import.meta.url),
  admin: new URL('../src/views/AdminView.vue', import.meta.url),
};

const router = readFileSync(files.router, 'utf8');
assert.match(router, /meta: \{ role: 'student' \}/);
assert.match(router, /meta: \{ role: 'teacher' \}/);
assert.match(router, /meta: \{ role: 'admin' \}/);

for (const [name, url] of Object.entries(files)) {
  if (name === 'router') continue;
  const content = readFileSync(url, 'utf8');
  assert.match(content, /<template>/);
  assert.match(content, /<el-card>/);
}

console.log('frontend route and role-page validation passed');
