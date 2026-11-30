/**
 * End-to-end verification tests for `dsh-approval-guard` using a mock Cordis `ctx`
 * that faithfully mirrors `@deepseek-ai/dsh-tools/lib/pipeline.js` (`tools/pre-execute` + `tools.guard` + `tools/result`).
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { apply } from '../lib/index.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PLAYBOOK_ROOT = path.resolve(__dirname, '..', '..');

function findPython() {
  const home = process.env.USERPROFILE || process.env.HOME || '';
  const dshPy = path.join(home, '.dsh', 'dsh-runtimes', 'dsh-next-primary-runtime', 'dependencies', 'python', 'python.exe');
  if (fs.existsSync(dshPy)) return dshPy;
  return 'python';
}

function createMockCordisCtx(cwd) {
  const guards = [];
  const preHandlers = [];
  const resultHandlers = [];

  const toolsCtx = {
    get(serviceName) {
      if (serviceName === 'workingDirectory') {
        return { ensure: async () => cwd };
      }
      return undefined;
    },
    tools: {
      guard(fn) {
        guards.push(fn);
        return () => {};
      },
    },
    on(event, fn, opts) {
      if (event === 'tools/pre-execute') {
        if (opts?.prepend) preHandlers.unshift(fn);
        else preHandlers.push(fn);
      } else if (event === 'tools/result') {
        resultHandlers.push(fn);
      }
      return () => {};
    },
    effect(fn) {
      fn();
    },
  };

  const ctx = {
    inject(_deps, cb) {
      cb(toolsCtx);
    },
  };

  async function runToolPipeline(exec) {
    let idx = 0;
    const next = async () => {
      if (idx >= preHandlers.length) return { kind: 'allow' };
      const fn = preHandlers[idx++];
      return fn(exec, next);
    };
    const gate = await next();
    if (gate.kind === 'allow') {
      for (const g of guards) {
        const denyReason = g(exec);
        if (denyReason !== undefined) {
          return { kind: 'deny', reason: denyReason };
        }
      }
    }
    return gate;
  }

  function emitResult(exec, result) {
    for (const fn of resultHandlers) fn(exec, result);
  }

  return { ctx, runToolPipeline, emitResult };
}

function setupTempProject() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-guard-test-'));
  fs.mkdirSync(path.join(dir, 'app'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'tests'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'docs', 'standards'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'automation'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'artifacts'), { recursive: true });

  for (const fn of ['risk_classifier.py', 'approval.py', 'approve.py']) {
    fs.copyFileSync(path.join(PLAYBOOK_ROOT, 'automation', fn), path.join(dir, 'automation', fn));
  }
  fs.copyFileSync(path.join(PLAYBOOK_ROOT, 'rules', 'rules.yaml'), path.join(dir, 'docs', 'standards', 'rules.yaml'));
  fs.writeFileSync(path.join(dir, 'app', 'auth.py'), 'def login(): return True\n', 'utf8');
  fs.writeFileSync(path.join(dir, 'app', 'payment.py'), 'def charge(): return 0\n', 'utf8');
  fs.writeFileSync(path.join(dir, 'app', 'utils.py'), 'def add(a, b): return a + b\n', 'utf8');

  execFileSync('git', ['init', '-q'], { cwd: dir });
  execFileSync('git', ['config', 'user.email', 'test@example.com'], { cwd: dir });
  execFileSync('git', ['config', 'user.name', 'Test User'], { cwd: dir });
  execFileSync('git', ['add', '.'], { cwd: dir });
  execFileSync('git', ['commit', '-q', '-m', 'init'], { cwd: dir });

  return dir;
}

async function runTests() {
  const py = findPython();
  const dir = setupTempProject();
  const keyDir = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-guard-key-'));
  const keyPath = path.join(keyDir, 'approver_ed25519');

  try {
    const { ctx, runToolPipeline, emitResult } = createMockCordisCtx(dir);
    apply(ctx, { onMissingGrant: 'ask', onlyPlaybookProjects: true, pythonPath: py });
    const agent = { session: { cwd: dir } };

    // Test 1: Unapproved high-risk write without plan.md -> HARD DENY before disk write
    const r1 = await runToolPipeline({
      name: 'write',
      callId: 'c1',
      agent,
      arguments: { file_path: path.join(dir, 'app', 'auth.py'), content: 'hacked' },
    });
    assert.equal(r1.kind, 'deny', `Expected deny without plan.md, got ${JSON.stringify(r1)}`);

    // Test 2: AI attempting to write artifacts/approval.json -> HARD DENY via guard/pre-execute
    const r2 = await runToolPipeline({
      name: 'write',
      callId: 'c2',
      agent,
      arguments: { file_path: path.join(dir, 'artifacts', 'approval.json'), content: '{"approved_by":"ai"}' },
    });
    assert.equal(r2.kind, 'deny', `Expected hard deny on approval.json write, got ${JSON.stringify(r2)}`);

    // Test 3: AI attempting `git commit --no-verify` via pwsh -> HARD DENY
    const r3 = await runToolPipeline({
      name: 'pwsh',
      callId: 'c3',
      agent,
      arguments: { command: 'git commit --no-verify -m "bypass"' },
    });
    assert.equal(r3.kind, 'deny', `Expected hard deny on --no-verify, got ${JSON.stringify(r3)}`);

    // Test 4: Low-risk file edit (app/utils.py) -> ALLOW without friction
    const r4 = await runToolPipeline({
      name: 'edit',
      callId: 'c4',
      agent,
      arguments: { file_path: path.join(dir, 'app', 'utils.py'), old_string: 'a + b', new_string: 'a + b + 0' },
    });
    assert.equal(r4.kind, 'allow', `Expected allow for low-risk utils.py, got ${JSON.stringify(r4)}`);

    // Test 5: Write plan.md (allowed), then attempt high-risk app/auth.py without signed grant -> ASK native human UI!
    const r5plan = await runToolPipeline({
      name: 'write',
      callId: 'c5a',
      agent,
      arguments: { file_path: path.join(dir, 'plan.md'), content: '# Plan\nModify app/auth.py' },
    });
    assert.equal(r5plan.kind, 'allow', 'Writing plan.md should be allowed');
    fs.writeFileSync(path.join(dir, 'plan.md'), '# Plan\nModify app/auth.py\n', 'utf8');

    const execAsk = {
      name: 'edit',
      callId: 'c5b',
      agent,
      arguments: { file_path: path.join(dir, 'app', 'auth.py'), old_string: 'True', new_string: 'False' },
    };
    const r5 = await runToolPipeline(execAsk);
    assert.equal(r5.kind, 'ask', `Expected native ask when plan exists without signed grant, got ${JSON.stringify(r5)}`);
    emitResult(execAsk, { isError: true });

    // Test 6: Human initializes key & signs grant for app/auth.py ONLY -> app/auth.py ALLOWED, app/payment.py BLOCKED (ask/deny)!
    execFileSync(py, [
      path.join(dir, 'automation', 'approve.py'),
      'init-key',
      '--approver',
      'human:tester',
      '--project',
      dir,
      '--key-path',
      keyPath,
      '--allow-ephemeral-test-key',
    ]);
    execFileSync(py, [
      path.join(dir, 'automation', 'approve.py'),
      'grant',
      '--project',
      dir,
      '--plan',
      'plan.md',
      '--approver',
      'human:tester',
      '--key-path',
      keyPath,
      '--files',
      'app/auth.py',
      '--ops',
      'modify_code',
      '--ttl-hours',
      '2',
      '--non-interactive-test',
    ]);

    const r6inScope = await runToolPipeline({
      name: 'edit',
      callId: 'c6a',
      agent,
      arguments: { file_path: path.join(dir, 'app', 'auth.py'), old_string: 'True', new_string: 'True' },
    });
    assert.equal(r6inScope.kind, 'allow', `Expected allow for approved app/auth.py, got ${JSON.stringify(r6inScope)}`);

    const r6outOfScope = await runToolPipeline({
      name: 'edit',
      callId: 'c6b',
      agent,
      arguments: { file_path: path.join(dir, 'app', 'payment.py'), old_string: '0', new_string: '999' },
    });
    assert.notEqual(r6outOfScope.kind, 'allow', `Out-of-scope app/payment.py must NOT be allowed! Got ${JSON.stringify(r6outOfScope)}`);

    // Verify audit log was written
    const auditLog = fs.readFileSync(path.join(dir, 'artifacts', 'approval-audit.jsonl'), 'utf8');
    assert.ok(auditLog.includes('dsh_native_approval_outcome'), 'Expected native approval outcome in audit log');
    assert.ok(auditLog.includes('APPROVED_BY_SIGNED_GRANT'), 'Expected signed grant audit event');

    console.log('ALL dsh-approval-guard TESTS PASSED (6/6)');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
    fs.rmSync(keyDir, { recursive: true, force: true });
  }
}

runTests().catch((err) => {
  console.error(err);
  process.exit(1);
});
