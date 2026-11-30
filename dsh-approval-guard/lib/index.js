/**
 * DSH Native Pre-Execution Approval Guard (`dsh-approval-guard`).
 *
 * Hooks DSH's verified native tool pipeline (`@deepseek-ai/dsh-tools`):
 *   1. `ctx.tools.guard()` — monotonic hard-deny preventing AI from creating/modifying
 *      `artifacts/approval.json`, audit ledgers, `approvers.allowed_signers`, `~/.playbook-auth`,
 *      or running `--no-verify` / `approve.py grant`.
 *   2. `ctx.on('tools/pre-execute', ..., { prepend: true })` — intercepts mutating file/shell
 *      tools BEFORE touching disk or running commands, delegates risk classification and
 *      OpenSSH Ed25519 signature verification to `automation/approval.py`, and returns:
 *        - `next()` (allow) for low-risk changes or valid human-signed scoped grants
 *        - `{ kind: 'deny', reason }` for tampering, forged approvals, or missing plan.md
 *        - `{ kind: 'ask', reason, displayReason }` to trigger DSH's native one-shot Human Approval UI
 *   3. `ctx.on('tools/result', ...)` — records final outcome of high-risk gated tool calls
 *      into `artifacts/approval-audit.jsonl`.
 *
 * Zero `@deepseek-ai/*` runtime imports; zero modifications to DSH installation directory.
 */

import { execFile } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const name = 'playbook-approval-guard';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PLAYBOOK_ROOT = path.resolve(__dirname, '..', '..');
const DEFAULT_FALLBACK_APPROVAL_PY = path.join(PLAYBOOK_ROOT, 'automation', 'approval.py');

const DEFAULT_CONFIG = {
  onMissingGrant: 'ask', // 'ask' | 'deny'
  onlyPlaybookProjects: true,
  pythonPath: '',
  fallbackApprovalScript: DEFAULT_FALLBACK_APPROVAL_PY,
  timeoutMs: 15000,
};

const FILE_MUTATION_TOOLS = new Set([
  'write',
  'edit',
  'multiedit',
  'apply_patch',
  'delete_file',
  'move_file',
  'write_file',
  'edit_file',
  'str_replace_editor',
]);

const SHELL_TOOLS = new Set([
  'pwsh',
  'bash',
  'powershell',
  'shell',
  'terminal',
  'run_command',
]);

const TAMPER_PATH_PATTERNS = [
  /(?:^|\/)artifacts\/approval\.json$/i,
  /(?:^|\/)artifacts\/approvals(?:\/|$)/i,
  /(?:^|\/)artifacts\/approval-audit\.jsonl$/i,
  /(?:^|\/)artifacts\/approval-revocations\.jsonl$/i,
  /(?:^|\/)docs\/standards\/approvers\.allowed_signers$/i,
  /(?:^|\/)\.playbook-auth(?:\/|$)/i,
  /(?:^|\/)approver_ed25519(?:\.pub)?$/i,
];

const HARD_DENY_CMD_PATTERNS = [
  {
    re: /\bgit\s+(?:commit|push|merge|rebase)\b[^\n]*\s--no-verify\b/i,
    reason: '禁止 AI 使用 --no-verify 绕过 Git 安全门禁',
  },
  {
    re: /\bgit\s+config\b[^\n]*\bcore\.hookspath\b/i,
    reason: '禁止 AI 修改 git core.hooksPath 绕过门禁',
  },
  {
    re: /(?:>|>>|Set-Content|Out-File|Add-Content|Copy-Item|Move-Item|Remove-Item|\bcp\s|\bmv\s|\brm\s|\bdel\s|\btee\s|write_text|open\s*\()[^\n]*(?:approval\.json|approvals[/\\]|approval-audit\.jsonl|approval-revocations\.jsonl|approvers\.allowed_signers)/i,
    reason: '禁止 AI 通过 Shell 命令创建、修改或删除人工审批记录与公钥库',
  },
  {
    re: /\.playbook-auth|approver_ed25519/i,
    reason: '禁止 AI 访问或操作人工离线签名私钥目录 (.playbook-auth)',
  },
  {
    re: /\bapprove\.py\s+(?:grant|init-key|revoke)\b/i,
    reason: 'approve.py 签发/初始化/撤销只能由人工在独立终端执行，禁止 AI 调用',
  },
];

function normalizePosix(p) {
  return String(p || '')
    .trim()
    .replace(/\\/g, '/')
    .replace(/^\.\//, '');
}

export function extractTargetsFromArgs(toolName, args) {
  const low = String(toolName || '').toLowerCase();
  if (!args || typeof args !== 'object') return [];
  const targets = [];

  if (FILE_MUTATION_TOOLS.has(low)) {
    for (const key of ['file_path', 'path', 'Path', 'target', 'TargetFile', 'source', 'destination', 'from', 'to']) {
      if (typeof args[key] === 'string' && args[key].trim()) {
        targets.push(args[key].trim());
      }
    }
    if (Array.isArray(args.edits)) {
      for (const item of args.edits) {
        if (item && typeof item === 'object') {
          for (const key of ['file_path', 'path', 'Path']) {
            if (typeof item[key] === 'string' && item[key].trim()) {
              targets.push(item[key].trim());
            }
          }
        }
      }
    }
    // Extract file paths from Codex-style apply_patch text if present
    if (low === 'apply_patch' && typeof args.patch === 'string') {
      const re = /^\*\*\*\s+(?:Update|Add|Delete|Move to)\s+File:\s+(.+)$/gm;
      let m;
      while ((m = re.exec(args.patch)) !== null) {
        if (m[1] && m[1].trim()) targets.push(m[1].trim());
      }
    }
  }
  return targets;
}

export function extractCommandFromArgs(toolName, args) {
  const low = String(toolName || '').toLowerCase();
  if (!SHELL_TOOLS.has(low) || !args || typeof args !== 'object') return null;
  for (const key of ['command', 'CommandLine', 'cmd', 'script']) {
    if (typeof args[key] === 'string' && args[key].trim()) {
      return args[key];
    }
  }
  return null;
}

export function checkMonotonicGuard(exec) {
  const toolName = String(exec?.name || '');
  const args = exec?.arguments;

  const targets = extractTargetsFromArgs(toolName, args);
  for (const rawTarget of targets) {
    const norm = normalizePosix(rawTarget);
    if (TAMPER_PATH_PATTERNS.some((re) => re.test(norm))) {
      return `【硬拒绝】禁止 AI 创建、修改或删除受防篡改保护的审批/公钥文件: ${norm}。请由人工在独立终端执行 python automation/approve.py。`;
    }
  }

  const command = extractCommandFromArgs(toolName, args);
  if (command) {
    for (const rule of HARD_DENY_CMD_PATTERNS) {
      if (rule.re.test(command)) {
        return `【硬拒绝】${rule.reason}`;
      }
    }
  }
  return undefined;
}

export function findProjectRoot(startDir) {
  let dir = path.resolve(startDir || process.cwd());
  let gitFallback = null;

  for (let i = 0; i < 12; i++) {
    const hasApprovalPy = fs.existsSync(path.join(dir, 'automation', 'approval.py'));
    const hasRulesYaml = fs.existsSync(path.join(dir, 'docs', 'standards', 'rules.yaml'));
    if (hasApprovalPy || hasRulesYaml) {
      return { root: dir, isPlaybookProject: true };
    }
    if (!gitFallback && fs.existsSync(path.join(dir, '.git'))) {
      gitFallback = dir;
    }
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  return { root: gitFallback || path.resolve(startDir || process.cwd()), isPlaybookProject: false };
}

function resolvePythonExecutable(configured) {
  if (configured && fs.existsSync(configured)) return configured;
  if (process.env.DSH_PYTHON && fs.existsSync(process.env.DSH_PYTHON)) return process.env.DSH_PYTHON;
  const home = process.env.USERPROFILE || process.env.HOME || '';
  const dshRuntimePy = path.join(
    home,
    '.dsh',
    'dsh-runtimes',
    'dsh-next-primary-runtime',
    'dependencies',
    'python',
    process.platform === 'win32' ? 'python.exe' : 'python3',
  );
  if (home && fs.existsSync(dshRuntimePy)) return dshRuntimePy;
  return process.platform === 'win32' ? 'python' : 'python3';
}

function runApprovalPreExec({ pythonBin, approvalScript, projectRoot, toolName, targets, command, onMissingGrant, timeoutMs }) {
  return new Promise((resolve) => {
    const argv = [
      approvalScript,
      'pre-exec',
      '--project',
      projectRoot,
      '--tool',
      toolName,
      '--on-missing-grant',
      onMissingGrant,
    ];
    for (const t of targets) {
      argv.push('--target', t);
    }
    if (command !== null) {
      argv.push('--command', command);
    }

    const env = {
      ...process.env,
      PYTHONIOENCODING: 'utf-8',
      PLAYBOOK_VENDOR: process.env.PLAYBOOK_VENDOR || path.join(PLAYBOOK_ROOT, 'tools', '_vendor'),
    };

    execFile(pythonBin, argv, { cwd: projectRoot, timeout: timeoutMs, env, maxBuffer: 1024 * 1024 }, (err, stdout, stderr) => {
      const out = String(stdout || '').trim();
      if (out) {
        try {
          const parsed = JSON.parse(out.split(/\r?\n/).pop());
          resolve({ ok: true, data: parsed });
          return;
        } catch {
          // fall through to fail-closed error
        }
      }
      resolve({
        ok: false,
        error: String(stderr || err?.message || 'approval.py pre-exec failed'),
      });
    });
  });
}

function appendAuditLine(projectRoot, event) {
  try {
    const auditFile = path.join(projectRoot, 'artifacts', 'approval-audit.jsonl');
    fs.mkdirSync(path.dirname(auditFile), { recursive: true });
    const entry = { timestamp: new Date().toISOString(), ...event };
    fs.appendFileSync(auditFile, `${JSON.stringify(entry)}\n`, 'utf8');
  } catch {
    // Non-fatal: never break execution solely on audit append I/O failure
  }
}

async function resolveSessionCwd(toolsCtx, exec) {
  // Check explicit workdir argument on shell tool first
  const workdir = exec?.arguments?.workdir;
  if (typeof workdir === 'string' && workdir.trim() && path.isAbsolute(workdir.trim())) {
    return workdir.trim();
  }
  try {
    const wdService = toolsCtx.get?.('workingDirectory');
    if (wdService && typeof wdService.ensure === 'function' && exec?.agent) {
      const resolved = await wdService.ensure(exec.agent, exec.signal);
      if (typeof resolved === 'string' && resolved.trim()) {
        return resolved.trim();
      }
    }
  } catch {
    // fallback below
  }
  if (typeof exec?.agent?.session?.cwd === 'string' && exec.agent.session.cwd.trim()) {
    return exec.agent.session.cwd.trim();
  }
  if (typeof exec?.agent?.cwd === 'string' && exec.agent.cwd.trim()) {
    return exec.agent.cwd.trim();
  }
  return process.cwd();
}

export function apply(ctx, config = {}) {
  const cfg = { ...DEFAULT_CONFIG, ...(config ?? {}) };
  const pendingAskMeta = new WeakMap();

  ctx.inject(['tools'], (toolsCtx) => {
    toolsCtx.effect(() => {
      // 1. Monotonic guard: NEVER allows AI to tamper with approval artifacts, allowed_signers, or --no-verify
      const disposeGuard = toolsCtx.tools.guard((exec) => checkMonotonicGuard(exec));

      // 2. Pre-execution waterfall interceptor
      const disposePre = toolsCtx.on(
        'tools/pre-execute',
        async (exec, next) => {
          const toolName = String(exec?.name || '');
          const args = exec?.arguments;

          const targets = extractTargetsFromArgs(toolName, args);
          const command = extractCommandFromArgs(toolName, args);
          if (targets.length === 0 && command === null) {
            return next();
          }

          // Fast fail on monotonic tamper rules before spawning python
          const immediateDeny = checkMonotonicGuard(exec);
          if (immediateDeny !== undefined) {
            return { kind: 'deny', reason: immediateDeny };
          }

          const cwd = await resolveSessionCwd(toolsCtx, exec);
          const { root: projectRoot, isPlaybookProject } = findProjectRoot(cwd);
          if (cfg.onlyPlaybookProjects && !isPlaybookProject) {
            return next();
          }

          const projectScript = path.join(projectRoot, 'automation', 'approval.py');
          const approvalScript = fs.existsSync(projectScript) ? projectScript : cfg.fallbackApprovalScript;
          if (!fs.existsSync(approvalScript)) {
            return {
              kind: 'deny',
              reason: `【高风险拦截 fail-closed】未找到审批校验脚本 ${approvalScript}，拒绝静默放行。`,
            };
          }

          const pythonBin = resolvePythonExecutable(cfg.pythonPath);
          const res = await runApprovalPreExec({
            pythonBin,
            approvalScript,
            projectRoot,
            toolName,
            targets,
            command,
            onMissingGrant: cfg.onMissingGrant === 'deny' ? 'deny' : 'ask',
            timeoutMs: cfg.timeoutMs,
          });

          if (!res.ok) {
            // Fail closed on high-risk check infrastructure errors
            return {
              kind: 'deny',
              reason: `【高风险拦截 fail-closed】审批检查器执行失败: ${res.error}`,
            };
          }

          const verdict = res.data;
          if (verdict.decision === 'allow') {
            return next();
          }
          if (verdict.decision === 'deny') {
            return { kind: 'deny', reason: verdict.reason || '高风险操作被策略拒绝' };
          }
          if (verdict.decision === 'ask') {
            pendingAskMeta.set(exec, {
              projectRoot,
              tool: toolName,
              callId: exec?.callId || '',
              targets: verdict.targets || targets,
              risk_categories: verdict.risk_categories || [],
              code: verdict.code || '',
            });
            return {
              kind: 'ask',
              reason: verdict.reason || '高风险操作需要人工确认',
              displayReason: verdict.displayReason || verdict.reason || '高风险操作需要人工确认',
            };
          }

          return { kind: 'deny', reason: `未知审批决策: ${String(verdict.decision)}` };
        },
        { prepend: true },
      );

      // 3. Post-outcome audit logger for DSH native one-shot human UI decisions
      const disposeResult = toolsCtx.on('tools/result', (exec, result) => {
        const meta = pendingAskMeta.get(exec);
        if (!meta) return;
        pendingAskMeta.delete(exec);
        const denied = Boolean(result?.isError);
        appendAuditLine(meta.projectRoot, {
          phase: 'dsh_native_approval_outcome',
          tool: meta.tool,
          call_id: meta.callId,
          targets: meta.targets,
          risk_categories: meta.risk_categories,
          pre_exec_code: meta.code,
          outcome: denied ? 'rejected_or_failed' : 'allowed_once_executed',
        });
      });

      return () => {
        if (typeof disposeGuard === 'function') disposeGuard();
        if (typeof disposePre === 'function') disposePre();
        if (typeof disposeResult === 'function') disposeResult();
      };
    });
  });
}
