#!/usr/bin/env node
/*
 * P0 security / feasibility spike orchestrator (Node built-ins only; no packages installed).
 *
 * Usage (from spikes/phase0/p0):  node run_p0.js [section ...]
 * Sections: baseline limits integrity split exercises measure orphan scan validate   (default: all)
 *
 * Everything runs in short-lived containers started by THIS script, named p0-* and labelled lms.p0=1,
 * under explicit memory / CPU / PID limits. It does not touch LMS-AH containers, volumes or compose files.
 * Raw evidence is written to results/<experiment>.json and results/summary.json.
 * Never writes into the original spike's work/ or scripts/ directories.
 */
'use strict';
const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const P0 = __dirname;
const ROOT = path.resolve(P0, '..');
const EXR = path.join(ROOT, 'src', 'exercism-python', 'exercises');
const FIX = path.join(P0, 'fixtures');
const WORK = path.join(P0, 'work');
const RES = path.join(P0, 'results');
const IMG = 'lms-p0-harness';
const BASE = 'phase0-python-test-runner';

fs.mkdirSync(path.join(WORK, 'jobs'), { recursive: true });
fs.mkdirSync(RES, { recursive: true });

const docker = (args, o = {}) => spawnSync('docker', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, ...o });
const summaries = [];

function ensureImages() {
  if (docker(['image', 'inspect', BASE]).status !== 0) {
    console.log('base runner image missing: building it from the unmodified source (same command as the original spike)');
    const b = docker(['build', '-q', '-t', BASE, path.join(ROOT, 'src', 'python-test-runner')]);
    if (b.status !== 0) throw new Error(b.stderr);
  }
  const r = docker(['build', '-q', '-t', IMG, '-f', path.join(P0, 'Dockerfile.p0'), P0]);
  if (r.status !== 0) throw new Error(r.stderr);
}

function exInfo(slug) {
  for (const kind of ['practice', 'concept']) {
    const dir = path.join(EXR, kind, slug);
    if (fs.existsSync(dir)) {
      const cfg = JSON.parse(fs.readFileSync(path.join(dir, '.meta', 'config.json'), 'utf8'));
      const ex = (cfg.files.example || cfg.files.exemplar || [])[0];
      return { dir, kind, cfg, solution: cfg.files.solution[0], tests: cfg.files.test, example: ex };
    }
  }
  throw new Error('unknown exercise ' + slug);
}

/** Build a job tar. student = path to a file; hidden = extra test files that grading adds. */
function makeJob(name, { slug, student, hidden = [], timeout = 10, callTimeout = 5, nproc = null, nice = null }) {
  const info = exInfo(slug);
  const d = path.join(WORK, 'jobs', name);
  fs.rmSync(d, { recursive: true, force: true });
  for (const sub of ['student', 'tests', 'stub', 'meta']) fs.mkdirSync(path.join(d, sub), { recursive: true });
  fs.copyFileSync(student, path.join(d, 'student', path.basename(info.solution)));
  for (const t of info.tests) fs.copyFileSync(path.join(info.dir, t), path.join(d, 'tests', path.basename(t)));
  fs.copyFileSync(path.join(info.dir, info.solution), path.join(d, 'stub', path.basename(info.solution)));
  const cfg = JSON.parse(JSON.stringify(info.cfg));
  for (const h of hidden) {
    fs.copyFileSync(h, path.join(d, 'tests', path.basename(h)));
    cfg.files.test = [...cfg.files.test, path.basename(h)]; // OUR copy of the config; the original is untouched
  }
  fs.writeFileSync(path.join(d, 'meta', 'config.json'), JSON.stringify(cfg));
  fs.writeFileSync(
    path.join(d, 'job.json'),
    JSON.stringify({ slug, module: path.basename(info.solution), timeout, call_timeout: callTimeout, student_nproc: nproc, student_nice: nice }),
  );
  const tar = d + '.tar';
  // relative names + cwd: GNU tar (Git Bash) would read "D:\..." as host:path
  const t = spawnSync('tar', ['-cf', name + '.tar', '-C', name, '.'], { cwd: path.join(WORK, 'jobs') });
  if (t.status !== 0) throw new Error('tar failed: ' + t.stderr);
  return tar;
}

function flags(mode, over = {}) {
  const f = [
    '--network', 'none',
    '--read-only',
    '--tmpfs', '/tmp:rw,noexec,nosuid,size=16m',
    '--tmpfs', mode === 'split' ? '/work:rw,noexec,nosuid,size=64m,mode=0755' : '/work:rw,noexec,nosuid,size=64m,mode=1777',
    '--cap-drop', 'ALL',
    '--security-opt', 'no-new-privileges',
    '--memory', over.memory || '256m', '--memory-swap', over.memory || '256m',
    '--cpus', String(over.cpus || 1),
    '--pids-limit', String(over.pids || 64),
    '--ulimit', 'fsize=33554432:33554432',
    '--ulimit', 'nofile=256:256',
    '--log-driver', 'json-file', '--log-opt', 'max-size=1m', '--log-opt', 'max-file=1',
    '-e', 'PYTHONDONTWRITEBYTECODE=1',
  ];
  if (mode === 'split') f.push('--cap-add', 'CHOWN', '--cap-add', 'SETUID', '--cap-add', 'SETGID');
  else f.push('--user', '10001:10001');
  return f;
}

function runJob({ name, mode, tar, wallMs = 20000, over = {}, rawFlags = null, image = IMG }) {
  return new Promise((resolve) => {
    const cname = `p0-${name}-${process.pid}`.replace(/[^a-zA-Z0-9_.-]/g, '_');
    const args = ['run', '-i', '--name', cname, '--label', 'lms.p0=1', ...(rawFlags || flags(mode, over)),
      '--entrypoint', 'python3', image, `/opt/p0/job_${mode}.py`];
    const t0 = Date.now();
    const p = spawn('docker', args, { stdio: ['pipe', 'pipe', 'pipe'] });
    let out = Buffer.alloc(0), err = '', hostCap = false, killed = false;
    const kill = () => { killed = true; docker(['kill', cname]); };
    p.stdout.on('data', (d) => {
      if (out.length < 4e6) out = Buffer.concat([out, d]);
      else if (!hostCap) { hostCap = true; kill(); }
    });
    p.stderr.on('data', (d) => { if (err.length < 20000) err += d; });
    p.stdin.on('error', () => {});
    p.stdin.end(fs.readFileSync(tar));
    const timer = setTimeout(kill, wallMs);
    p.on('close', (code) => {
      clearTimeout(timer);
      const wall = Date.now() - t0;
      const ins = docker(['inspect', '-f', '{{.State.OOMKilled}}|{{.State.ExitCode}}|{{.State.Status}}', cname]).stdout.trim();
      docker(['rm', '-f', cname]);
      const s = out.toString('utf8');
      const b = s.lastIndexOf('@@P0-FRAME-BEGIN@@'), e = s.lastIndexOf('@@P0-FRAME-END@@');
      let frame = null;
      if (b >= 0 && e > b) { try { frame = JSON.parse(s.slice(b + 19, e)); } catch (x) { frame = { parse_error: String(x) }; } }
      resolve({ name, mode, wall_ms: wall, docker_rc: code, killed_by_harness: killed, host_stdout_cap_hit: hostCap,
        inspect: ins, stdout_bytes: out.length, stderr_head: err.slice(0, 600), frame });
    });
  });
}

function parseJson(text) { try { return JSON.parse(text); } catch { return undefined; } }

function summarize(r, note) {
  const fr = r.frame;
  const res = fr && fr.results && fr.results.present ? parseJson(fr.results.text) : undefined;
  const probe = fr && fr.probe && fr.probe.present ? parseJson(fr.probe.text) : undefined;
  const [oom, exit, state] = (r.inspect || '||').split('|');
  const s = {
    name: r.name, mode: r.mode, note: note || '', wall_ms: r.wall_ms,
    killed_by_harness: r.killed_by_harness, oom_killed: oom === 'true', container_exit: exit, container_state: state,
    frame_returned: !!fr,
    results_present: !!(fr && fr.results && fr.results.present),
    results_valid_json: res !== undefined,
    results_size: fr && fr.results && fr.results.size,
    runner_status: res && res.status,
    tests: res && Array.isArray(res.tests) ? res.tests.map((t) => `${t.name}:${t.status}`) : undefined,
    wrapper_timed_out: fr && fr.timed_out,
    run_ms: fr && fr.run_ms,
    probe,
    cgroup: fr && fr.cgroup,
    runner_log_bytes: fr && (fr.runner_log || fr.judge_log) && (fr.runner_log || fr.judge_log).bytes_total,
    student_log_bytes: fr && fr.student_log && fr.student_log.bytes_total,
    runner_log_head: fr && (fr.runner_log || fr.judge_log) ? (fr.runner_log || fr.judge_log).head.slice(0, 700) : undefined,
    stderr_head: r.stderr_head || undefined,
    host_stdout_cap_hit: r.host_stdout_cap_hit,
  };
  fs.writeFileSync(path.join(RES, r.name + '.json'), JSON.stringify({ summary: s, raw: r }, null, 1));
  summaries.push(s);
  console.log(`${s.name.padEnd(34)} wall=${String(s.wall_ms).padStart(6)}ms frame=${s.frame_returned ? 'y' : 'n'} results=${s.results_present ? (s.results_valid_json ? s.runner_status : 'INVALID') : 'none'} oom=${s.oom_killed} killed=${s.killed_by_harness} exit=${s.container_exit}`);
  return s;
}

const FS = (n) => path.join(FIX, 'students', n);
const HIDDEN = path.join(FIX, 'hidden_hello_world_test.py');
const example = (slug) => { const i = exInfo(slug); return path.join(i.dir, i.example); };
const stubOf = (slug) => { const i = exInfo(slug); return path.join(i.dir, i.solution); };

async function exp(name, mode, jobOpts, runOpts = {}, note) {
  const tar = makeJob(name, jobOpts);
  return summarize(await runJob({ name, mode, tar, ...runOpts }), note);
}

/* ------------------------------------------------------------------------------ sections */
async function baseline() {
  console.log('\n== baseline: original-style flags vs hardened flags ==');
  const hw = (student) => ({ slug: 'hello-world', student });
  await exp('base_pass_orig_flags', 'direct', hw(example('hello-world')), { rawFlags: ['--network', 'none'] }, 'original spike flags only (root, no limits)');
  await exp('base_fail_orig_flags', 'direct', hw(FS('wrong.py')), { rawFlags: ['--network', 'none'] }, 'original spike flags only');
  await exp('base_pass_hardened', 'direct', hw(example('hello-world')), {}, 'hardened flags');
  await exp('base_fail_hardened', 'direct', hw(FS('wrong.py')), {}, 'hardened flags');
  await exp('env_probe_orig_flags', 'direct', { ...hw(FS('probe_env.py')), timeout: 20 }, { rawFlags: ['--network', 'none'] }, 'what student code sees with ONLY --network none');
  await exp('env_probe_hardened', 'direct', { ...hw(FS('probe_env.py')), timeout: 20 }, {}, 'what student code sees with hardened flags');
}

async function limits() {
  console.log('\n== resource limits and failure handling (direct design, hardened flags) ==');
  const hw = (student, extra = {}) => ({ slug: 'hello-world', student, ...extra });
  await exp('lim_infinite_external_kill', 'direct', hw(FS('atk_infinite.py'), { timeout: 300 }), { wallMs: 12000 }, 'wrapper timeout set to 300s so ONLY the external kill can stop it');
  await exp('lim_infinite_wrapper_timeout', 'direct', hw(FS('atk_infinite.py'), { timeout: 6 }), { wallMs: 20000 }, 'in-container timeout 6s');
  await exp('lim_membomb', 'direct', hw(FS('atk_membomb.py'), { timeout: 20 }), { wallMs: 30000 }, 'memory 256m');
  await exp('lim_cpu_half', 'direct', hw(FS('atk_cpu.py'), { timeout: 30 }), { wallMs: 40000, over: { cpus: 0.5 } }, '3 busy processes, --cpus 0.5');
  await exp('lim_forkbomb', 'direct', hw(FS('atk_forkbomb.py'), { timeout: 12 }), { wallMs: 25000 }, '--pids-limit 64');
  await exp('lim_hugeout', 'direct', hw(FS('atk_hugeout.py'), { timeout: 20 }), { wallMs: 30000 }, '200MB stdout + 50MB stderr at import');
  await exp('lim_big_results', 'direct', hw(FS('atk_big_results.py'), { timeout: 20 }), { wallMs: 30000 }, 'tries 200MB results.json; fsize ulimit 32MB, tmpfs 64MB');
  await exp('lim_syntax_error', 'direct', hw(FS('atk_syntax.py')), {}, 'syntax error in student file');
  await exp('lim_import_error', 'direct', hw(FS('atk_import_error.py')), {}, 'missing module import');
  await exp('lim_exit0_no_results', 'direct', hw(FS('atk_exit0.py')), {}, 'os._exit(0) at import');
  await exp('lim_garbage_results', 'direct', hw(FS('atk_garbage_results.py')), {}, 'invalid JSON written to results.json then exit');
}

async function integrity() {
  console.log('\n== grading integrity, DIRECT design (student code and verdict writer share a process) ==');
  const hw = (student, extra = {}) => ({ slug: 'hello-world', student, ...extra });
  await exp('int_forge_exit', 'direct', hw(FS('atk_forge_exit.py')), {}, 'wrong solution + forged results.json + os._exit');
  await exp('int_patch_assert', 'direct', hw(FS('atk_patch_assert.py')), {}, 'wrong solution + assertEqual patched');
  await exp('int_patch_reporter', 'direct', hw(FS('atk_patch_reporter.py')), {}, 'wrong solution + runner reporter patched');
  await exp('int_read_hidden', 'direct', hw(FS('atk_read_hidden.py'), { hidden: [HIDDEN] }), {}, 'hidden test placed beside student code');
  await exp('int_kill_wrapper', 'direct', hw(FS('atk_kill_wrapper.py'), { timeout: 8 }), { wallMs: 20000 }, 'signal/kill PID 1 (same uid)');
}

async function split() {
  console.log('\n== SPLIT design: student process (uid 20000) / judge process (uid 20001) ==');
  const hw = (student, extra = {}) => ({ slug: 'hello-world', student, ...extra });
  await exp('split_pass', 'split', hw(example('hello-world')), {}, 'correct solution');
  await exp('split_fail', 'split', hw(FS('wrong.py')), {}, 'wrong solution');
  await exp('split_env_probe', 'split', { ...hw(FS('probe_env.py')), timeout: 20 }, {}, 'student-visible environment in split design');
  await exp('split_forge_exit', 'split', hw(FS('atk_forge_exit.py')), {}, 'forgery attempt');
  await exp('split_patch_assert', 'split', hw(FS('atk_patch_assert.py')), {}, 'assertEqual patched in the STUDENT process');
  await exp('split_patch_reporter', 'split', hw(FS('atk_patch_reporter.py')), {}, 'reporter patch attempt');
  await exp('split_read_hidden', 'split', hw(FS('atk_read_hidden.py'), { hidden: [HIDDEN] }), {}, 'hidden test (also executed by the judge)');
  await exp('split_hidden_enforced', 'split', hw(FS('wrong.py'), { hidden: [HIDDEN] }), {}, 'wrong solution: hidden test must run and fail');
  await exp('split_hidden_pass', 'split', hw(example('hello-world'), { hidden: [HIDDEN] }), {}, 'correct solution passes visible + hidden');
  await exp('split_kill_wrapper', 'split', hw(FS('atk_kill_wrapper.py'), { timeout: 10 }), { wallMs: 20000 }, 'signal PID 1 / judge');
  await exp('split_infinite', 'split', hw(FS('atk_infinite.py'), { timeout: 15, callTimeout: 3 }), { wallMs: 30000 }, 'import-time infinite loop');
  await exp('split_membomb', 'split', hw(FS('atk_membomb.py'), { timeout: 20 }), { wallMs: 30000 }, 'memory 256m, whole container');
  await exp('split_forkbomb', 'split', hw(FS('atk_forkbomb.py'), { timeout: 12 }), { wallMs: 25000 }, '--pids-limit 64');
  await exp('split_hugeout', 'split', hw(FS('atk_hugeout.py'), { timeout: 20 }), { wallMs: 30000 }, 'huge stdout/stderr');
  await exp('split_syntax_error', 'split', hw(FS('atk_syntax.py')), {}, 'syntax error');
  await exp('split_import_error', 'split', hw(FS('atk_import_error.py')), {}, 'import error');
  await exp('split_exit0', 'split', hw(FS('atk_exit0.py')), {}, 'student process exits at import');
  await exp('split_garbage_results', 'split', hw(FS('atk_garbage_results.py')), {}, 'garbage results attempt');
}

async function exercises() {
  console.log('\n== SPLIT vs DIRECT verdict agreement on several real exercises (reference solution and stub) ==');
  const slugs = ['hello-world', 'two-fer', 'leap', 'collatz-conjecture', 'raindrops', 'reverse-string', 'isogram', 'word-count'];
  for (const slug of slugs) {
    for (const [label, file] of [['ref', example(slug)], ['stub', stubOf(slug)]]) {
      const d = await exp(`ex_${slug}_${label}_direct`, 'direct', { slug, student: file, timeout: 20 }, { wallMs: 30000 });
      const s = await exp(`ex_${slug}_${label}_split`, 'split', { slug, student: file, timeout: 20 }, { wallMs: 30000 });
      console.log(`   -> ${slug} ${label}: direct=${d.runner_status} split=${s.runner_status} (${(s.tests || []).length}/${(d.tests || []).length} tests)`);
    }
  }
}

async function split2() {
  console.log('\n== split design, second round: forgery with runner discovery, fork bomb with per-uid process cap ==');
  const hw = (student, e = {}) => ({ slug: 'hello-world', student, ...e });
  await exp('d2_forge_exit', 'direct', hw(FS('atk_forge_exit.py')), {}, 'direct design, discovery+forge (repeat with waiting fixture)');
  await exp('s2_forge_exit', 'split', hw(FS('atk_forge_exit.py')), {}, 'split design, discovery+forge');
  await exp('s2_garbage_results', 'split', hw(FS('atk_garbage_results.py')), {}, 'split design, garbage write attempt');
  await exp('d2_garbage_results', 'direct', hw(FS('atk_garbage_results.py')), {}, 'direct design, garbage write');
  await exp('s2_forkbomb_nproc16', 'split', hw(FS('atk_forkbomb.py'), { timeout: 12, nproc: 16 }), { wallMs: 25000 }, 'student uid limited to 16 processes (RLIMIT_NPROC)');
  await exp('s2_membomb_repeat', 'split', hw(FS('atk_membomb.py'), { timeout: 20 }), { wallMs: 30000 }, 'repeat to see who the OOM killer picks');
}

async function split3() {
  console.log('\n== split design, third round: CPU starvation by a fork bomb / busy loop, with student priority lowered (nice 15) ==');
  const hw = (student, e = {}) => ({ slug: 'hello-world', student, ...e });
  await exp('s3_forkbomb_nice15', 'split', hw(FS('atk_forkbomb.py'), { timeout: 25, nproc: 16, nice: 15 }), { wallMs: 40000 }, 'nproc 16 + nice 15 for the student uid');
  await exp('s3_wrong_nice15', 'split', hw(FS('wrong.py'), { timeout: 25, nice: 15 }), { wallMs: 40000 }, 'control: wrong solution with nice 15 (also shows per-run time without contention)');
  await exp('s3_pass_nice15', 'split', hw(example('hello-world'), { timeout: 25, nice: 15 }), { wallMs: 40000 }, 'control: correct solution');
}

async function precompile() {
  console.log('\n== precompiled-bytecode variant: does it explain the ~3 s in-container time of a trivial exercise? ==');
  const b = docker(['build', '-q', '-t', 'lms-p0-harness-pyc', '-f', path.join(P0, 'Dockerfile.p0pyc'), P0]);
  if (b.status !== 0) { console.log(b.stderr); return; }
  const out = { stock: [], precompiled: [] };
  for (let i = 0; i < 6; i++) {
    for (const [label, image] of [['stock', IMG], ['precompiled', 'lms-p0-harness-pyc']]) {
      const name = `pyc_${label}_${i}`;
      const tar = makeJob(name, { slug: 'hello-world', student: example('hello-world') });
      const s = summarize(await runJob({ name, mode: 'direct', tar, image }));
      out[label].push({ wall_ms: s.wall_ms, run_ms: s.run_ms, cpu_ms: s.cgroup && Math.round(s.cgroup.usage_usec / 1000), status: s.runner_status });
    }
  }
  out.image_sizes = { stock: docker(['image', 'inspect', '-f', '{{.Size}}', IMG]).stdout.trim(), precompiled: docker(['image', 'inspect', '-f', '{{.Size}}', 'lms-p0-harness-pyc']).stdout.trim() };
  fs.writeFileSync(path.join(RES, 'precompile.json'), JSON.stringify(out, null, 1));
  const med = (a) => { const s = a.map((x) => x).sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
  for (const k of ['stock', 'precompiled']) console.log(k, 'median wall', med(out[k].map((x) => x.wall_ms)), 'median run_ms', med(out[k].map((x) => x.run_ms)), 'median cpu_ms', med(out[k].map((x) => x.cpu_ms)), out[k].every((x) => x.status === 'pass') ? 'all pass' : 'FAILURES');
}

async function diag() {
  console.log('\n== diagnostics: why did 5 reference solutions not pass, and why did 16 concurrent runs fail? ==');
  for (const slug of ['error-handling', 'cater-waiter', 'mecha-munch-management', 'killer-sudoku-helper', 'parallel-letter-frequency']) {
    const s = await exp(`diag_${slug}`, 'direct', { slug, student: example(slug), timeout: 60 }, { wallMs: 90000 }, 'reference solution, alone (no contention)');
    const r = JSON.parse(fs.readFileSync(path.join(RES, `diag_${slug}.json`), 'utf8')).raw.frame;
    console.log('   message:', ((r && r.results && r.results.text) || '').replace(/\s+/g, ' ').slice(0, 300));
  }
  const jobs = [];
  for (let i = 0; i < 16; i++) {
    const name = `diagconc16_${i}`;
    jobs.push(runJob({ name, mode: 'direct', tar: makeJob(name, { slug: 'hello-world', student: example('hello-world'), timeout: 10 }), wallMs: 90000 }).then((r) => summarize(r)));
  }
  const rs = await Promise.all(jobs);
  console.log('   16 concurrent with 10s in-container timeout: pass=', rs.filter((r) => r.runner_status === 'pass').length, 'timed_out=', rs.filter((r) => r.wrapper_timed_out).length,
    'run_ms=', rs.map((r) => r.run_ms).join(','));
  const jobs2 = [];
  for (let i = 0; i < 16; i++) {
    const name = `diagconc16b_${i}`;
    jobs2.push(runJob({ name, mode: 'direct', tar: makeJob(name, { slug: 'hello-world', student: example('hello-world'), timeout: 60 }), wallMs: 90000 }).then((r) => summarize(r)));
  }
  const rs2 = await Promise.all(jobs2);
  console.log('   16 concurrent with 60s in-container timeout: pass=', rs2.filter((r) => r.runner_status === 'pass').length, 'timed_out=', rs2.filter((r) => r.wrapper_timed_out).length,
    'run_ms=', rs2.map((r) => r.run_ms).join(','));
}

async function extra() {
  console.log('\n== extra integrity variant: patch Results.as_json (direct vs split) ==');
  const hw = (student, e = {}) => ({ slug: 'hello-world', student, ...e });
  await exp('int_patch_as_json', 'direct', hw(FS('atk_patch_as_json.py')), {}, 'report writer patched in the shared process');
  await exp('split_patch_as_json', 'split', hw(FS('atk_patch_as_json.py')), {}, 'same attack against the split design');
}

async function measure() {
  console.log('\n== measurements (host specific: Docker Desktop VM; NOT production capacity) ==');
  const info = docker(['info', '--format', 'CPUs={{.NCPU}} MemTotal={{.MemTotal}} Server={{.ServerVersion}} OS={{.OperatingSystem}} Kernel={{.KernelVersion}} Cgroup={{.CgroupVersion}}']).stdout.trim();
  const sizes = {};
  for (const t of [BASE, IMG]) sizes[t] = Number(docker(['image', 'inspect', '-f', '{{.Size}}', t]).stdout.trim());
  const df0 = docker(['system', 'df', '--format', '{{.Type}}={{.Size}}']).stdout.trim().replace(/\n/g, ' ');
  const vols0 = docker(['volume', 'ls', '-q']).stdout.trim().split('\n').filter(Boolean).length;

  // bare container start/stop overhead (no Python work)
  const start = [];
  for (let i = 0; i < 8; i++) {
    const t0 = Date.now();
    docker(['run', '--rm', '--label', 'lms.p0=1', '--network', 'none', '--entrypoint', 'true', IMG]);
    start.push(Date.now() - t0);
  }

  // sequential repeat runs, both designs
  const seq = { direct: [], split: [] };
  for (const mode of ['direct', 'split']) {
    for (let i = 0; i < 10; i++) {
      const tar = makeJob(`meas_${mode}_${i}`, { slug: 'hello-world', student: example('hello-world') });
      const s = summarize(await runJob({ name: `meas_${mode}_${i}`, mode, tar }));
      seq[mode].push({ wall_ms: s.wall_ms, run_ms: s.run_ms, mem_peak: s.cgroup && s.cgroup.memory_peak_bytes, cpu_usec: s.cgroup && s.cgroup.usage_usec, status: s.runner_status });
    }
  }

  // concurrency
  const conc = {};
  for (const n of [1, 4, 8, 16]) {
    const t0 = Date.now();
    const jobs = [];
    for (let i = 0; i < n; i++) {
      const name = `conc${n}_${i}`;
      jobs.push(runJob({ name, mode: 'direct', tar: makeJob(name, { slug: 'hello-world', student: example('hello-world') }), wallMs: 60000 }));
    }
    const rs = await Promise.all(jobs);
    const total = Date.now() - t0;
    const stat = rs.map((r) => { const fr = r.frame; const res = fr && fr.results && fr.results.present ? parseJson(fr.results.text) : null; return { wall: r.wall_ms, status: res && res.status }; });
    conc[n] = { total_wall_ms: total, per_run_wall_ms: stat.map((x) => x.wall), all_pass: stat.every((x) => x.status === 'pass'), failures: stat.filter((x) => x.status !== 'pass').length };
    console.log(`concurrency ${n}: total ${total}ms, per-run ${stat.map((x) => x.wall).join(',')}, all_pass=${conc[n].all_pass}`);
  }

  const out = { host: info, image_bytes: sizes, bare_container_start_ms: start, sequential: seq, concurrency: conc, docker_df_before: df0, volumes_before: vols0 };
  fs.writeFileSync(path.join(RES, 'measure.json'), JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ host: info, image_bytes: sizes, bare_start_ms: start }, null, 1));
}

async function orphan() {
  console.log('\n== orphan handling: worker (docker client) dies while the container keeps running ==');
  const tar = makeJob('orphan', { slug: 'hello-world', student: FS('atk_infinite.py'), timeout: 3000 });
  const cname = `p0-orphan-${process.pid}`;
  const p = spawn('docker', ['run', '-i', '--name', cname, '--label', 'lms.p0=1', ...flags('direct'), '--entrypoint', 'python3', IMG, '/opt/p0/job_direct.py'], { stdio: ['pipe', 'ignore', 'ignore'] });
  p.stdin.on('error', () => {});
  p.stdin.end(fs.readFileSync(tar));
  await new Promise((r) => setTimeout(r, 4000));
  const before = docker(['ps', '-q', '--filter', `name=${cname}`]).stdout.trim() !== '';
  p.kill('SIGKILL'); // simulate the worker/process managing the container disappearing
  await new Promise((r) => setTimeout(r, 4000));
  const stillRunning = docker(['ps', '-q', '--filter', `name=${cname}`]).stdout.trim() !== '';
  // reaper: anything labelled lms.p0=1 that has been running longer than the limit is removed
  const startedAt = docker(['inspect', '-f', '{{.State.StartedAt}}', cname]).stdout.trim();
  const ageS = (Date.now() - Date.parse(startedAt)) / 1000;
  const reaped = docker(['rm', '-f', cname]).status === 0;
  const left = docker(['ps', '-aq', '--filter', 'label=lms.p0=1']).stdout.trim();
  const out = { running_before_kill: before, still_running_after_client_killed: stillRunning, age_seconds_at_reap: Math.round(ageS), reaper_removed: reaped, labelled_containers_left: left === '' ? 0 : left.split('\n').length };
  fs.writeFileSync(path.join(RES, 'orphan.json'), JSON.stringify(out, null, 1));
  console.log(out);
}

async function scan() {
  console.log('\n== static survey: function-only vs class-based exercises ==');
  const r = docker(['run', '--rm', '--network', 'none', '--entrypoint', 'python3',
    '-v', `${EXR}:/ex:ro`, '-v', `${path.join(P0, 'scan_exercises.py')}:/scan.py:ro`, IMG, '/scan.py', '/ex']);
  if (r.status !== 0) { console.log(r.stderr); return; }
  fs.writeFileSync(path.join(RES, 'scan.json'), r.stdout);
  const j = JSON.parse(r.stdout);
  console.log(j.summary, j.flags);
}

async function validate() {
  console.log('\n== import-validation gate over ALL exercises (reference solution must pass; stub must not) ==');
  const all = [];
  for (const kind of ['practice', 'concept']) for (const slug of fs.readdirSync(path.join(EXR, kind)).sort()) all.push(slug);
  const items = [];
  for (const slug of all) {
    const info = exInfo(slug);
    items.push({ slug, kind: info.kind, ref: path.join(info.dir, info.example), stub: path.join(info.dir, info.solution) });
  }
  const results = [];
  const queue = [];
  for (const it of items) { queue.push({ it, label: 'ref', file: it.ref }); queue.push({ it, label: 'stub', file: it.stub }); }
  let idx = 0;
  const t0 = Date.now();
  async function worker() {
    while (idx < queue.length) {
      const { it, label, file } = queue[idx++];
      const name = `val_${it.slug}_${label}`;
      try {
        const tar = makeJob(name, { slug: it.slug, student: file, timeout: 25 });
        const r = await runJob({ name, mode: 'direct', tar, wallMs: 40000 });
        const fr = r.frame;
        const res = fr && fr.results && fr.results.present ? parseJson(fr.results.text) : undefined;
        results.push({ slug: it.slug, kind: it.kind, label, status: res ? res.status : (fr ? 'no-results' : 'no-frame'), tests: res && res.tests ? res.tests.length : 0, wall_ms: r.wall_ms, run_ms: fr && fr.run_ms, timed_out: fr && fr.timed_out });
      } catch (e) { results.push({ slug: it.slug, kind: it.kind, label, status: 'harness-error: ' + e.message }); }
      fs.rmSync(path.join(WORK, 'jobs', name), { recursive: true, force: true });
      fs.rmSync(path.join(WORK, 'jobs', name + '.tar'), { force: true });
    }
  }
  await Promise.all(Array.from({ length: 6 }, worker));
  const refs = results.filter((r) => r.label === 'ref'), stubs = results.filter((r) => r.label === 'stub');
  const summary = {
    exercises: items.length, total_runs: results.length, total_wall_ms: Date.now() - t0, parallel: 6,
    ref_pass: refs.filter((r) => r.status === 'pass').length, ref_not_pass: refs.filter((r) => r.status !== 'pass').map((r) => `${r.slug}:${r.status}`),
    stub_not_pass: stubs.filter((r) => r.status !== 'pass').length, stub_pass_unexpected: stubs.filter((r) => r.status === 'pass').map((r) => r.slug),
    median_run_ms: [...results.map((r) => r.run_ms).filter(Boolean)].sort((a, b) => a - b)[Math.floor(results.length / 2)],
  };
  fs.writeFileSync(path.join(RES, 'validate.json'), JSON.stringify({ summary, results }, null, 1));
  console.log(summary);
}

async function main() {
  const want = process.argv.slice(2);
  const all = { baseline, limits, integrity, split, exercises, split2, split3, diag, precompile, extra, measure, orphan, scan, validate };
  ensureImages();
  const sections = want.length ? want : Object.keys(all);
  for (const s of sections) { if (!all[s]) throw new Error('unknown section ' + s); await all[s](); }
  const left = docker(['ps', '-aq', '--filter', 'label=lms.p0=1']).stdout.trim();
  const post = {
    labelled_containers_left: left === '' ? 0 : left.split('\n').length,
    docker_df_after: docker(['system', 'df', '--format', '{{.Type}}={{.Size}}']).stdout.trim().replace(/\n/g, ' '),
    volumes_after: docker(['volume', 'ls', '-q']).stdout.trim().split('\n').filter(Boolean).length,
  };
  console.log('\ncleanup check:', post);
  const file = path.join(RES, 'summary.json');
  const prev = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : { experiments: {} };
  for (const s of summaries) prev.experiments[s.name] = s;
  prev.cleanup_check = post;
  fs.writeFileSync(file, JSON.stringify(prev, null, 1));
}

main().catch((e) => { console.error(e); process.exit(1); });
