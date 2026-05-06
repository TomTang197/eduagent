import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));
assert.equal(pkg.name, 'eduagent-frontend');
assert.ok(pkg.dependencies.vue);
assert.ok(pkg.dependencies['element-plus']);
console.log('frontend package metadata is valid');
