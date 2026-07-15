import test from 'node:test';
import assert from 'node:assert/strict';
import { signup } from '../server/auth';

test('signup accepts an explicit role', () => {
  const user = signup('role-test@example.com', 'Password1234!', 'clinician');
  assert.equal(user.role, 'clinician');
});
