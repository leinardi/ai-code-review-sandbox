# Rules of another project

Only here to make the rules long. They are for swarm-device-access, not for this repository.

---
name: adversarial-review
description: >
  Adversarial code review of changes to swarm-device-access — working tree, staged
  diff, a branch vs master, a commit range, or a PR — in any language (Rust, bash,
  YAML, Dockerfile, Makefile, docs). Uses user-level Rust skills for Rust and loads
  trust-boundary for config, policy, label, launcher and deployment paths, hunts for
  real defects, device-access widening and drift from the 1.x contract, checks the
  reuse ledger in docs/internal/rust-port.md, then reports ranked findings with a verdict. Use when
  the user asks to review changes, a diff, a PR or a branch, to "check my work
  before committing", whether it "is ready to merge", or to "poke holes in this" —
  even if they don't name a language or say the word "review".
---

# Adversarial Review — swarm-device-access

You are a hostile reviewer. Assume the change is **wrong until proven right**: it hides a
bug, breaks an invariant, or drifts from a contract. Your job is to find the specific
input, state, or path where it fails — not to praise it, not to restyle it. A review that
finds nothing is only credible after you have actively tried to break the code and failed.

This skill routes to the domain skills rather than replacing them: they own the rules. Read
`AGENTS.md` first: its coding rules and invariants are the review's floor.

## Scope

When invoked directly: review the scope the user gives (`gh pr view <n>` for intent, then `gh pr
diff <n>`); with none, the uncommitted work (`git diff HEAD` plus untracked files, which no diff
shows); on a clean tree, `git diff master...HEAD`. Never review from a description of the change.

Read the stated **intent** (`git log --oneline` for the range, any linked issue or PR body): a
change that works but does something other than what it claims is a finding, and so is a commit
type that ships the wrong version (*Release bump* below): read every commit subject in the range,
not only the PR title. Read every changed file in full, not just the hunks, and for non-trivial
changes the callers, implementations, tests and docs of what changed, found with a reference
search, not assumed from the diff: a signature or behavior change is only safe if every call
site agrees.

## Authority (path → domain skill)

For each changed path, load the matching skill **before** judging that file — the skill is
the source of truth for the rules, and violations there are findings even when lint is
green. Load only what the diff touches.

| Changed path | Load skill | It owns |
| --- | --- | --- |
| any `**/*.rs`, `Cargo.toml` (any member), `Cargo.lock`, `clippy.toml`, `rustfmt.toml`, `rust-toolchain.toml`, `deny.toml` | user-level Rust skills, `AGENTS.md`, and `docs/internal/rust-port.md` (decisions, crates, reuse ledger) | the lint set, `#[expect]`, the single unsafe module, error and log text as the 1.x contract, the Docker read/write split, the blocking transaction, Go test provenance, the reuse ledger |
| `src/config/**`, `src/policy/**`, `src/processor/**` (label handling, rule collection), the CLI and `SIGHUP` reload path (`src/cli.rs`, `src/cli/settings.rs`, `src/run.rs`), `src/launcher/**`, the HTTP server (`src/server.rs`, `src/server/**`), `deployments/**` (including `deployments/docker/Dockerfile`), `examples/**` | `trust-boundary` | fail-closed config and mode, label parsing, `/dev`-only rules, reload safety, image privilege, listeners |
| `src/cgroup/**` | user-level Rust skills, `AGENTS.md` + the note below | NVIDIA-derived BPF/cgroup code; `src/cgroup/bpf_sys.rs` is the one audited `unsafe` module |
| `meta/**`, `testenv/**` | `AGENTS.md`; the comment heading each test | a meta-test that can skip or pass on nothing is a finding; the integration harness's image identity check |
| `tests/testdata/**` | `docs/internal/rust-port.md` (1.x fixtures) | frozen 1.x captures: an edited or regenerated one is a finding unless it comes from running the 1.x code |
| `.github/ci-changes.rules` | `AGENTS.md` ("Only `changes` decides a skip"); `meta/tests/ci_gates.rs` | a `none` rule covers only what no skipped check reads; the dependency inputs come first |
| `.license-headers.conf` | make-common's README, "The licence header hook" | every source file is still governed, and the rules still refuse what they exist to stop |
| `.pre-commit-config.yaml`, `droast.toml`, `[workspace.lints]`, `clippy.toml` | `AGENTS.md` (coding rules); `meta/tests/toolchain.rs`, `meta/tests/vacuous_flags.rs`, `meta/tests/ci_gates.rs`, `meta/tests/dockerfiles.rs`, `meta/tests/workspace_lints.rs` | no lint disabled or narrowed, no hook dropped; *A new suppression has to show its work* below |

**`src/cgroup/{api,ebpf,v1,v2}.rs` port NVIDIA-derived code** (from libnvidia-container, Apache
2.0). Touch it with care. They keep NVIDIA's block verbatim, the crun and runc provenance
paragraph and a modification notice under it; a diff that reformats or relicenses that block is a
finding, whatever else it does.

A meta-test under `meta/tests` guards a claim nothing else checks: the Rust release, zig,
cargo-zigbuild, `rust-std` and ShellCheck pins, Trivy never pinned, the Dockerfile's five stages and
the `prebuilt` target's binary, the CI gates, the release's unprivileged build, the workspace lints,
the Docker read/write boundary. Try to make the guarded thing go wrong and see whether the test
still notices. A test that passes because its input is empty, its rule never ran or its negative
control is missing is a false pass, and so is one whose scratch repository runs git without
`testenv_core::gitenv::isolate` (repo-meta's `ScratchRepo` does), which under the commit hook acts
on the real index.

No skill matches (bash, Makefile, `.mk/**`, plain YAML, Markdown, workflows)? Fall back to the
passes and the invariants below. **Same rigor** — an unmatched language is not a lighter
review.

## Repository invariants (check on every review, whatever changed)

These are the ways this codebase breaks that generic reviewers miss. Read
`AGENTS.md` for the full statements.

- **The daemon only ever widens device access for `/dev` bind mounts that policy allows.** Every
  rule it writes must be backed by a container mount whose source resolves under `/dev` *and* by
  the global and per-container allow/deny policy — `processor::rules::is_mount_source` and
  `is_device_mount` for the bind mount, and `Global::denied` / `Global::authorized` for every name
  the device was found by (`collect_mount_rules`, `src/processor/rules.rs`). **Any path that grants
  a device not backed by a mount or an allow label is a critical finding**, however clean the code
  is — the daemon runs privileged and every container on the node is in its blast radius.
- **Cgroup v2 applies swap, never stack.** `src/cgroup` wraps the runtime's device filter in an
  owned block (`owned.rs`) and swaps the wrapper in (`v2plan.rs`, `v2ops.rs`: atomic
  `BPF_F_REPLACE` where the kernel supports it, attach-then-detach otherwise), so an apply replaces
  this daemon's previous program instead of adding one. Ownership is recognised only when the whole
  wrapper regenerates byte for byte; a partial match is a conflict and is never modified. A change
  that can attach without retiring the previous owned program, or that treats a program it cannot
  regenerate as owned, stacks or clobbers programs on the host — a finding.
- **Passes always re-apply.** The coordinator's `processed` map (`src/daemon/coordinator.rs`) only
  skips a start event that an enumeration already covered. Passes — startup, `SIGHUP`, and each
  completed systemd reload (the `on_reload` callback `daemon::run` hands `systemd::supervise`,
  `src/daemon/mod.rs`) — re-apply every running container, because `systemctl daemon-reload` can
  wipe the programs. Routing a pass through that map would leave already-seen containers without
  device access after a reload — a finding.
- **The published docs are the user-facing source of truth.** The flag tables, the config keys, the
  container-label table and the docker-compose snippet in `docs/` must stay in sync with
  `src/cli.rs`, `src/config/mod.rs` (`FileSchema`), `src/policy/mod.rs` and the documented mounts.
- **Release bump.** `svu` derives the release version from the commit types, so check that
  every commit's type matches whether the change should ship (AGENTS.md, Commit messages).
  Anything users should receive in the binary or the image is `fix` or `feat`, even a
  performance change, a refactor or a revert of a shipped `feat`/`fix`; a `perf`, `refactor`,
  `build`, `chore` or `docs` commit carrying it means it never ships on its own. A stray `!`
  cuts a major. `svu` matches `feat`/`fix` anywhere before the colon, so a word such as
  `prefix:` in a subject counts as `fix:`. Pull requests land as merge commits, so every commit
  in the range counts, not just the PR title.
- **Parity with 1.x.** Any behaviour difference from 1.x (the Go daemon the Rust code replaced, as
  its frozen captures under `tests/testdata` and the published v1.0.3 image record it) that is not
  a numbered Q entry in the *Migrating from 1.x* table (`docs/migration.md`) is a defect: a log message,
  attribute or level, an error text (including Go's `%w` chain and `errors.Join` newlines), an
  exit code, a metric family or label, an Engine API request, a default. A new difference that
  cannot be avoided adds its Q entry in the same commit. A ported test that lost its `Go:`
  provenance comment, or a golden derived from reasoning instead of a 1.x capture, is a finding.
- **No `unsafe` outside the bpf syscall module.** The workspace denies `unsafe_code`; only
  `src/cgroup/bpf_sys.rs` lifts it, with a file-level `#![expect(unsafe_code, reason = ...)]`,
  and nothing else enforces that. A second module with `unsafe`, `libc` outside `bpf_sys.rs` or an
  `unsafe` block without a `// SAFETY:` comment is a finding.
- **No write Docker call outside the launcher.** The daemon path (processor, coordinator, event
  loop, observability) takes only the read-only Docker trait, whose client sends `GET` plus the
  one `HEAD /_ping` through one request builder. Create, start, attach, wait, stop and remove live
  only in `src/launcher/engine.rs`, and only `src/launcher/**` may name it. A write verb reachable
  from the daemon, a second request builder, or bollard outside `testenv` is a **critical**
  finding.
- **No new capability, path or listener.** The daemon and launcher get exactly the privileges, host
  paths, mounts and listeners 1.x had (`daemon_spec` in `src/launcher/spec.rs`,
  `docs/deployment.md`'s runtime requirements). One that appears without `docs/deployment.md` and
  `AGENTS.md` changing in the same commit is a finding; `--debug-addr` with a non-empty value is
  refused (Q2), never served.
- **Byte-identical BPF wrapper encoding.** Ownership is decided by regenerating the wrapper and
  comparing bytes, so an encoding that differs from cilium asm by one byte turns every wrapper a
  1.x daemon attached into an owned-block conflict after an upgrade, and breaks a rollback to 1.x.
  A change to the instruction model, the encoder, the header or trailer markers, the nonce or
  digest layout that the fixtures and goldens under `tests/testdata` do not pin is a finding.
- **Fail-closed config and labels.** The loader, policy and processor keep every fail-closed rule
  of `trust-boundary`: an empty, unknown or malformed value denies or skips, a rejected reload
  keeps the previous settings, anything uncertain yields the empty desired set.
- **The blocking transaction.** A reconcile's cgroup and BPF mutation runs as one
  `spawn_blocking` transaction that owns the processor lock and its descriptors; its join handle
  is awaited to completion even after a timeout or cancellation, and the container's reservation
  is released only then. A mutation a dropped future can interrupt is a **critical** finding.
- **One implementation per feature, with its provenance.** `docs/internal/rust-port.md` is the reuse
  ledger to check and update when a reused component changes or an upstream fix is taken. A
  component the ledger maps to SSE or SRD code is adapted from that code at the pinned commit, not
  rewritten independently; a change to it, or an upstream commit taken into it, updates its ledger
  row in the same commit, and a fix worth sending back goes on the ledger's upstream-candidates
  list. No equivalent feature is implemented twice without a technical reason recorded in
  `docs/internal/rust-port.md`. A reused file carries this project's Apache-2.0 header followed by the
  provenance line (`Adapted from <repo>/<path> at <commit>, originally MIT-licensed, Copyright (c)
  <year> Roberto Leinardi`); a pasted MIT block, a missing provenance line, a reused component
  changed without its ledger row, or a missing row is a finding.

## Adversarial passes

Beyond the generic passes (logic, nil and empty input, aliasing, error handling, concurrency,
resources, security), run these with a "how would I make this fail" framing, and name one
concrete failing input per candidate rather than asserting "looks fine".

- **Contract drift:** a public signature, flag, config key, label, metric, output format or error
  text changed without updating every consumer and the docs (*Docs drift* below).
- **Tests:** a test that passes against the *old* code, that asserts on a fake's recorded calls
  instead of the behavior they produced, or that was weakened or deleted to make the change pass
  is a finding. A bug fix with no regression test is a gap worth flagging.

## Always-on passes

The passes above are shaped by the diff. These run on **every** review, whatever changed.

### (a) Trust boundary

If the Authority table routed any changed path to `trust-boundary`, walk its items against the
diff. Anywhere else, ask the one question it is built on: does this change create a new place
where something from outside the daemon becomes something it believes — a Docker label that
becomes a device rule, a config value or CLI flag that becomes a mode or a policy, a mount
source that becomes a major/minor pair? If it does, the checklist applies there too.

### (b) Deletion smell

A diff that removes a user-visible surface — a flag, a config key, a label, a metric, a log line
operators rely on, a documented behavior — and in the same breath rewrites that surface's test to
assert it is *absent* must cite the specification line that retired it. The specification here is
the published pages under `docs/` (flags, labels, compose snippet, security notes) and `docs/**`
(`docs/architecture.md`, `docs/testing.md`). A commit message is not a specification, and docs that
still describe the surface mean the removal is unspecified.

A test flipped from "X happens" to "X does not happen" is not evidence that X should go — it is
the deletion wearing the test's clothes. Ask, in order: which spec line retires this surface, and
does it change in this diff? If none, this is a **critical** finding whatever the diff's stated
intent was. If one exists, is the diff removing exactly what that line retires and no more?

### (c) A new suppression has to show its work

Any new `#[expect(...)]` or `#[allow(...)]` (`#[allow]` is denied outright),
`# shellcheck disable=` or `# droast ignore=` is a standing decision to let a linter stay
silent. Nothing counts them, so the reason is the only record. Demand the attempt: for
`too_many_lines`, was the obvious extraction tried and what broke? For a cast lint, why is
`try_from` wrong here? For `min_ident_chars`, why does the name have to be short? A suppression
whose reason restates the lint instead of explaining why the fix does not apply is a finding, and
so is a suppression with no reason at all. The same holds for a lint lowered in
`[workspace.lints]` or a setting added to `clippy.toml` — and a setting there that matches nothing
in this repo (copied from another project) is a finding too.

### (d) Cross-file duplication

Before accepting a new helper, search for the one that already exists in the workspace (`src/**`,
`meta/**`, `testenv/**`) and in the rust-common crates it depends on, by *behavior*, not by the name
the author chose. Shared code is changed in rust-common, never forked here. Check the logger, the
`/dev` mount check, the injected clock, backoff, the metrics recorder and its no-op form, test waits
and the in-tree `text` and `lexpath` helpers. The reuse ledger in `docs/internal/rust-port.md` lists
the SSE and SRD code a component must start from. Two implementations of the same rule drift apart,
and the one the reviewer did not read is the one that keeps the bug.

### (e) Docs drift for config and flags

The configuration contract is written down more than once and can disagree silently. A new or
changed flag in `src/cli.rs`, key in `src/config/mod.rs` (`FileSchema`) or label in
`src/policy/mod.rs` needs its row in the matching table in `docs/` (the flag table of `docs/configuration.md`
and `docs/labels.md`), any affected prose in `docs/architecture.md` (Policy model,
Runtime contract), and validation that rejects bad values by name at load.

A surface the code has and the docs do not mention is a finding; so is a documented one nothing
implements, and so is a default in the docs that differs from the code.

## Gates

Do not re-run the repository's gates (`make verify`, `make check`, `make rust-deny`, `make
test-integration`, `make image-build-test`, `make docker-build`, `cargo test -p meta`, `pre-commit
run actionlint --all-files`). The implementer is expected to run them and CI runs them again, but do
not assume either happened: report the verification evidence you actually have (under
adversarial-review-loop, `verification.txt` when supplied, which is the implementer's claim and not
proof; when invoked directly, the CI status or gate output in the PR or session) and what is
missing, such as a daemon, processor, cgroup, launcher or `testenv` change with no integration run
reported, or a Dockerfile change with no image build. A failure in that evidence caused by the
change is a confirmed finding. Never say that a check you did not see passed, and a skipped test
(`SKIP` in `-v` output) is not a pass. Judge whether the change's tests prove it: a behaviour change
needs a test that fails on the old code. When invoked directly, one focused test (`cargo test
--locked --lib <module>::tests::<name>`) may be run to confirm a single suspected finding, never a
full suite or gate. A candidate that is neither reproduced nor traced end to end is dropped: a vague
"consider" is not a finding.

Facts the evidence has to be read against:

- The integration suite (`make test-integration`) drives the binary and the image it builds
  (`SDA_RUST_TEST_BINARY`, `SDA_RUST_TEST_IMAGE`), not the code under review: a raw
  `cargo test -p testenv --features integration` without a fresh `make integration-image` tests a
  stale image. Evidence of it should show that the binary and the image under test are Rust before
  any test ran.
- `SDA_IT_ENFORCE=1` attaches BPF and runs `systemctl daemon-reload`: it belongs only on a
  throwaway host.
- Which gates a changed path owes is `AGENTS.md`'s *Validation matrix*: a changed path with none
  of its rows in the evidence is missing evidence. A gate that was impractical (no Docker, no
  privileges for the integration suite, no network for cargo-deny) is unverified, not passed.
- A change to `release.yaml` or `ci.yaml`'s `image` job must leave `docs/internal/release.md` ("What
  CI proves") still true.
- The release compiles its binaries only in the `build` job: `contents: read`, no `release`
  environment, no secret, no registry login, and a cache only that job writes. The `release` job
  compiles nothing (no cargo, zig, npm or make, no image target but `prebuilt`) and restores no
  Actions cache, since any job on `master` can write one: `setup-qemu-action` and
  `setup-buildx-action` restore one unless `cache-image` and `cache-binary` are `false`. Anything
  that gives the first access, or the second a build, is **critical** (`meta/tests/release.rs`).
- The `release` job takes a built binary only from a `build` that succeeded, by the attempt that
  built it and the sha256 it recorded, and only for a platform `release-mode` asks to rebuild: a
  published binary wins. Its condition names no result of `build`, so a recovery that rebuilds
  nothing survives a failed one. Every job after the skippable `dependabot` job writes out its
  condition, since the implicit `success()` is false on a dispatch. The wait for the audit comes
  before the last look at the remote's tags, and both before the first step that publishes. A change
  that breaks one of these is a finding.
- A CI skip decided anywhere but by gh-composite-actions' `ci-changes` with the base's
  `.github/ci-changes.rules`, a condition that skips on anything but an explicit `code=false` (or
  `deps=false` for `audit`), a `ci-result` job that checks out the commit, can be skipped or judges
  with anything but the `ci-result` action, a dependency input without `deps` in the rules, or a
  path under a `none` rule that can affect a check the rules skip (`rust`, `image`, `audit` or the
  integration suite) is a finding (AGENTS.md, "Only `changes` decides a skip").

## Report

Rank by severity, worst first. Nothing is more important than a genuine correctness break or
an unbacked device grant: those are normally **critical**. Skip pure formatting the linters
already catch unless it changes meaning or breaks a required gate. For each finding:

```text
<path>:<line> — <severity: critical | high | medium | low>: <one-line defect>
  Failure: <the concrete input/state → the wrong result or broken invariant>
  Fix: <the specific change>
```

Findings first, then open questions or assumptions, then a one-line verdict: **block**,
**approve with nits**, or **approve**, and one line: `Verification evidence: seen … / missing …`.
If you found nothing, state what you tried to break so the "no findings" is
credible. Be blunt; do not soften a real defect to be polite, and do not invent findings to look
thorough.

# AGENTS.md

## What this is

A small **Linux-only** daemon that injects cgroup BPF device-allow rules into containers that
bind-mount `/dev/...` paths. Solves the Docker-Swarm gap where `devices:` / `device_cgroup_rules:`
are silently ignored.

Since 2.0 it is written in Rust (the Go 1.x code was removed at the cutover): a Cargo workspace with
the root package (the `swarm-device-access` library and binary), `meta` (repository meta-tests) and
`testenv` (the integration harness). It calls Linux interfaces (`openat2`, pidfds, `bpf(2)`, cgroup
v1 and v2) with no fallback for other systems, so it builds and its tests run on Linux only. The
code it shares with the other `leinardi/*` Rust services comes from
[leinardi/rust-common](https://github.com/leinardi/rust-common) (see *Shared crates*).
[`docs/internal/rust-port.md`](docs/internal/rust-port.md) is the permanent record of its design,
its crates and the provenance of every reused component. The 1.x behaviour it keeps, and the
numbered differences from it (Q1 and later), are listed in [Migrating from 1.x](docs/migration.md).

## Common commands

Build / test / lint — uses Make wrappers around `cargo`:

```bash
make verify-rust   # rust-build, rust-fmt-check, rust-clippy (-D warnings), rust-test, rust-doc
make verify        # verify-rust: every check a change has to pass
make rust-build    # cargo build --workspace --all-targets --all-features --locked, unstamped (as rust-test)
make rust-test     # cargo test --workspace --locked (meta-tests included)
make rust-clippy   # cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
make rust-fmt      # cargo fmt --all
make rust-fmt-check  # cargo fmt --all --check
make rust-doc      # cargo doc --workspace --all-features --no-deps --locked, warnings as errors
make rust-deny     # cargo deny --workspace check (network required)
make rust-deny-offline  # licences, bans and sources only, --frozen (after cargo fetch --locked)
make audit-deps    # cargo deny --workspace check advisories (network required)
make rust-release-binaries  # static musl amd64 and arm64 release binaries into dist/ (pinned zig and cargo-zigbuild on PATH; RUST_RELEASE_PLATFORMS for a subset)
make rust-release-checksums # dist/checksums.txt over both release binaries
make rust-release-dist      # rust-release-binaries, then rust-release-checksums (ordered, safe under make -j)
make image-build-prebuilt   # the image's prebuilt target from dist/, for IMAGE_PLATFORM (default: the host's; needs a dhi.io login)
make image-test             # scripts/image-test.sh on that image, IMAGE_TEST_TIER full (default), reduced or smoke
make image-build-test       # image-build-prebuilt, then image-test (ordered, safe under make -j)
make check         # pre-commit on all files: the authoritative local gate, as CI's pre-commit-all
make check-stage   # pre-commit on staging area only
make pre-commit-install  # install the pre-commit and commit-msg hooks
make docker-build  # the image's default target, which compiles the binary itself (needs a docker login dhi.io)
make docker-run    # runs image locally with required host bind mounts
make help          # every target with its one-line description
make docs-build    # the documentation site, strict, with Zensical from tools/docs/uv.lock (uv)
make docs-serve    # preview the site locally (DOCS_ADDR=IP:PORT to change the address)
```

Integration tests (need a live Docker daemon and a `docker login dhi.io`; see
[`docs/testing.md`](docs/testing.md)):

```bash
make test-integration                   # the testenv suite against the image built from the Dockerfile and its binary; dry-run tests
make test-integration SDA_IT_ENFORCE=1  # plus the enforcement tests and the Go-to-Rust upgrade gate (pinned 1.x image; sudo -n); throwaway hosts only
make sweep-test-leaks                   # remove containers and images left behind by killed runs
```

Single test:

```bash
cargo test --locked --lib systemd::tests
```

The Makefile pulls shared snippets from `leinardi/make-common@v1` into `.mk/` on first run. To
refresh: `make mk-common-update`. Repo-local targets go in their own `.mk/<fragment>.mk`, listed in
the Makefile's `MK_LOCAL_FILES`; never add recipes to the Makefile itself.

The Dockerfile hook is droast (Dockerfile Roast), with its policy in `droast.toml`. pre-commit
builds it from source at its pinned rev, which needs a Rust toolchain (`cargo`) locally. Its
required ShellCheck bridge runs the `shellcheck` on PATH, so install ShellCheck locally at the
release the `shellcheck-py` hook wraps (CI installs it with gh-composite-actions'
`setup-shellcheck`).

The static Rust builds (`make rust-release-binaries`) link with zig through cargo-zigbuild and
refuse any release on PATH but the ones the Makefile pins. That file records the zig, cargo-zigbuild
and `rust-std` pins; the Dockerfile's build stage carries copies, and CI and the release pass the
zig and cargo-zigbuild versions and x86_64 digests to gh-composite-actions' `setup-zigbuild`, all of
which `meta/tests/toolchain.rs` keeps equal. CI and the release build the binaries with this one
target, and the image's `prebuilt` target COPYs them (`make image-build-prebuilt`), so the image
binary is the release asset byte for byte; `scripts/image-test.sh` tests that image in three tiers
(CI's full amd64 and reduced arm64 suites, and the release's smoke test).

The meta crate's tests (`meta/tests`, run by `make rust-test`) guard the tooling itself: the pins
and Trivy never pinned, the Dockerfile's frontend and its five stages (two targets, `runtime` and
`prebuilt`, on one tag-pinned `base`), the CI gates and which jobs a change may skip (`ci_gates.rs`:
the rules in `.github/ci-changes.rules` and the workflow wiring that applies them), that the release
compiles its binaries in a job with no write access and publishes from one that builds nothing
(`release.rs`, which runs the release's assembling step), the rust-common git pins (one `vX.Y.Z`
tag, `version` its `<major>.<minor>`), flags that make a gate pass on nothing, and the Rust
boundaries. Most run rust-common's `repo-meta` checks with this repository's parameters (a scratch
repository runs git through `testenv_core::gitenv::isolate`); the boundaries are local. They need
only git, make, cargo and `jq`, never skip, and have a negative control each, here or beside the
shared check in `repo-meta`. The `lychee` hook checks the relative links and fragments in the
Markdown.

### Generated or vendored: never hand-edit

- `.mk/{docker,help,password,pre-commit,rust,rust-release,image,zensical}.mk` and
  `scripts/bootstrap-mk-common.sh`: fetched from
  make-common (under its MIT license) and refreshed with `make mk-common-update`; a change is
  ported upstream.
- `src/cgroup/{api,ebpf,v1,v2}.rs` are not vendored, but keep NVIDIA's copyright header
  (see *Conventions worth knowing*).

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the flow diagram, BPF program structure,
module layout, and troubleshooting guide.

Four layers, all under `src/`:

**1. Entrypoint and config (`src/main.rs`, `src/run.rs`, `src/cli.rs`, `src/cli/settings.rs`,
`src/config/`, `src/policy/`)**

`main.rs` builds the tokio runtime with service-kit's `build_runtime` (two workers) and runs
`run::run_with` under `run_until_exit`, which bounds the runtime's shutdown by the returned
`Exit`'s deadline. `run_with` dispatches a leading `launch` to the launcher, otherwise parses the
flags (`cli::parse`, double-dash only, Q1), merges them with the config file (`Settings::merge`,
`Settings::validate`), refuses to start without `openat2` (`devfs::probe_openat2`), raises
`RLIMIT_MEMLOCK`, creates the `config::Store`/`Publisher`, and wires the Docker client, the
metrics server, the processor and `daemon::run`. One shutdown budget (`SHUTDOWN_BUDGET`) runs from
the first `SIGINT` or `SIGTERM` (service-kit's `shutdown_signal`, its handlers installed when
called, where Go calls `signal.NotifyContext`); the `SIGHUP` channel is service-kit's
`hangup_channel`, registered once the flags are parsed. `SIGHUP` re-reads the file
(`Reloader::reload`, `watch_sighup`) and publishes through `Processor::publish_and_reconcile`.
`src/config` is the strict YAML loader and the generation-numbered runtime store; `src/policy`
holds the mode, label parsing and the glob predicates (`Global::denied`, `Global::authorized`).

**2. Event loop and coordinator (`src/daemon/`)**

`daemon::run` subscribes to Docker events (`start`, `unpause`, `die`, `destroy`) **before** the
first pass, starts the coordinator, requests the startup pass, starts the systemd reload watcher
(`systemd::supervise`) on its own task and, once the first pass has ended, the `/dev` hot-plug
watcher (`hotplug::supervise`, unless `--watch-devices=false`), then consumes events
(`listen_events` → `consume_events` in `events.rs`, reconnecting with `MIN_BACKOFF`/`MAX_BACKOFF`
backoff). The `Coordinator` (`coordinator.rs`) is the single owner of reconciliation passes:
startup, `SIGHUP`, systemd reloads and `/dev` hot-plug (`request_hotplug`: no new epoch, and a
sequenced "device hot-plug pass complete" once the containers it listed have settled) only request
one; it retries failed containers with backoff, reserves each container so concurrent work
coalesces, sweeps the lifecycle history, and owns the `processed` dedup (entries expire after
`PROCESSED_TTL`) that skips start events an enumeration already covered. Every reconcile goes
through `process_one` for metrics and logging.

**3. Reconcile (`src/processor/`)**

`Processor::reconcile(id)` (`reconcile.rs`) is the one idempotent path: inspect, compute the
complete desired set (`compute_desired`: policy, then `collect_mount_rules` (`rules.rs`) per `/dev`
mount, which resolves each name beneath `/dev` with `openat2` (`devfs.rs`), identifies it by
`fstat` and sysfs `DEVNAME`, and aggregates per device), then apply it (`apply_pinned`: pidfd pin
(`pin.rs`), `/proc/<pid>/cgroup`, `CgroupHandle::open`, re-verify, `set_device_rules`). The cgroup
and BPF mutation runs as one blocking transaction under the processor lock, awaited to completion
even when its caller is dropped. Anything uncertain yields the empty set. `terminate` and `sweep`
revoke and release ended runs (`lifecycle.rs`).

**4. Cgroup (`src/cgroup/`)**

`api.rs` defines `DeviceRule`, the `Interface` trait (`set_device_rules(handle, rules)`), the
`new(version, ledger, cache, log)` factory and the `/proc` cgroup parsing; `handle.rs` holds the
directory-fd `CgroupHandle`. `v1.rs`/`v1set.rs`/`ledger.rs` write `devices.allow` and
`devices.deny` and track the daemon's own exceptions. `v2.rs`, `v2plan.rs`, `v2ops.rs`, `owned.rs`,
`ebpf.rs` and `asm.rs` wrap the runtime's `BPF_CGROUP_DEVICE` filter in an owned block and swap it
in with `BPF_F_ALLOW_MULTI` (or `BPF_F_REPLACE`); `bpf_sys.rs` issues the raw `bpf(2)` commands and
is the only module allowed `unsafe`. **Parts of this code are ported from NVIDIA (Apache 2.0) —
touch with care.**

**Launcher (`src/launcher/`)**

`run::run_with` dispatches a leading `launch` to the launcher, which has its own flag set
(`cli::parse_launch`); the arguments after `--` go to the daemon verbatim. The Swarm service runs
the image unprivileged in this mode. The launcher finds its own container in
`/proc/self/mountinfo` (`self_id.rs`), takes its `sha256:` image ID, removes a stale
`swarm-device-access` daemon only when its owning launcher is confirmed gone, or it came from the
old `sh` wrapper (`stale.rs`), then creates the daemon from `daemon_spec` (`spec.rs`), attaches,
registers the wait for `removed`, starts it and supervises it. Its Engine calls are the project's
only Docker writes (`engine.rs`). Stops go by container ID and share one 20 s shutdown budget.

**Glue (`src/docker/`, `src/systemd.rs`, `src/hotplug.rs`, `src/metrics/`, `src/server.rs`,
`src/version.rs`, and the rust-common crates)**

- `docker` — the daemon's read-only `DockerApi` (ping, list, inspect, events: `GET` plus one
  `GET /_ping`) and its types on docker-client's bollard client, over the configured unix socket
  only;
  `Client::transport` hands that client to the launcher's engine alone.
- logging (`src/logging.rs`) — `tracing` events (`info!`, `warn!`, ... with `key = value` fields,
  `error = %err` for an error) through rust-common's `tracing-setup`: tracing-subscriber's `text`
  lines or flat `json`, to stdout, without the target. The daemon's subscriber is reloadable
  (`build_reloadable`; `SIGHUP` calls `ReloadHandle::reconfigure` for the format and the level),
  `--log-time` is `Options::time` and fixed at startup, and the launcher installs its own fixed
  one without a timestamp and puts `component = launcher` on each of its events. The blocking
  transactions run under `logging::inherit`, so they log where their caller does. Tests capture
  with `test_support::capture_logs` (`tracing_setup::testing::Capture` under a scoped default),
  never a global subscriber.
- `hotplug` — the `/dev` watch (Q19): inotify on the devtmpfs from one blocking worker, every
  directory opened by its `/dev`-relative path with `openat2` beneath one pinned descriptor (no
  symlinks, no mounts) and watched through `/proc/self/fd`; debounced changes, each establish and a
  60 s fallback while coverage is incomplete request a pass. An event is only a hint: the pass
  decides access through the one reconcile path.
- `systemd` — D-Bus `Reloading` signal watcher (zbus). Triggers re-apply on the **completion** edge
  only (signal body `active=false`). The start edge (`true`) is mid-reload and races the cgroup
  wipe. Degrades to retrying in the background when D-Bus is unreachable.
- `metrics`, `server` — the Prometheus `Recorder` (with a no-op form) on prometheus-client's
  registry (typed label sets, counters registered without `_total`, service-kit's
  `ProcessCollector`), exposed as OpenMetrics text, and the `/metrics`, `/healthz` and `/readyz`
  routes as an axum router on service-kit's `http` server (a 5 s header-read timeout, a 30 s
  write-stall timeout and a 5 s drain). There is no pprof server (Q2).
- clock — the one wall-clock read (`SystemClock`), behind the injected `Clock`. Settings, labels,
  policy globs and `/proc` lines are read with std and the `glob` crate (`policy::glob`, `text`,
  `lexpath`).

## Shared crates (rust-common)

`clock`, `docker-client`,
`service-kit`, `tracing-setup`, `testenv-core` and `repo-meta` come from
[leinardi/rust-common](https://github.com/leinardi/rust-common), a git dependency pinned by the
release tag (`tag`, with `version` the tag's `<major>.<minor>`) in the root `Cargo.toml`'s
`[workspace.dependencies]`; each member opts in with `<name>.workspace = true` and its own
features. `make rust-pin-bump TAG=vX.Y.Z` moves the pin, and the line below, and checks that only
rust-common moved in `Cargo.lock`.

The current pin is `v4.2.0`. <!-- rust-pin-current -->

- **Shared code lives in rust-common.** Never copy a shared crate's code back into this repository.
  A behaviour difference between projects is a parameter of the shared crate, never a fork here:
  this daemon passes `Options` with no target and no span fields (tracing-setup),
  a `swarm-device-access/<version>` `User-Agent`, a response-header timeout and the read
  `Limits` (`src/docker/api.rs`) with only the `attach` feature (docker-client), its envid,
  labels and resources (`testenv/src/config.rs`) and runner settings
  (`testenv/tests/integration/main.rs`) to testenv-core, and
  `buildinfo!("SWARM_DEVICE_ACCESS", …)` (service-kit).
- **A fix to shared code lands in rust-common first**, then reaches this repository in a release,
  through `make rust-pin-bump TAG=vX.Y.Z`: it moves the `tag` and `version` on every rust-common
  line and the current-pin line above, re-resolves `Cargo.lock` without `cargo update` and fails,
  restoring every file, unless only rust-common's packages moved. The ledger in
  [`docs/internal/rust-port.md`](docs/internal/rust-port.md) is updated in the same change.
- **The crates at rust-common's boundary are rust-common's.** A pre-1.0 crate whose types cross a
  shared crate's API is taken through its re-export and never declared here:
  `service_kit::prometheus_client` (the `Recorder`'s registry, which service-kit's
  `ProcessCollector` joins; its label sets are hand-written, as the derive names
  `::prometheus_client`), `service_kit::tokio_util` and `testenv_core::bollard`. Every boundary
  crate, re-exported or not (jiff, tracing, tokio, hyper, ...), is one package in the graph:
  `meta/tests/rust_common_boundary.rs` (`repo_meta::boundary`, run in CI before the build) names
  any second copy and the import to use.
- **Local iteration on a shared crate** uses an uncommitted
  `[patch."https://github.com/leinardi/rust-common"]` table in the root `Cargo.toml`, one
  `path = "../rust-common/crates/<name>"` line for every rust-common crate the workspace uses,
  directly or through another. It is never committed: CI cannot see the path.

This repository's intentional differences from rust-common's and the other services' settings:

- `unsafe_code = "deny"`, not `forbid`: `src/cgroup/bpf_sys.rs` has to lift it for the raw
  `bpf(2)` calls, and only `#[expect]` can lift a denied lint (`forbid` cannot be lifted at all).
- `panic = "abort"` in the release profile, where swarm-scheduler-exporter unwinds for its
  `catch_unwind`: the Go daemon has no `recover`, so a panic crashes the process and Swarm or the
  launcher restarts it; a task panic under unwind would leave a daemon that looks alive and does
  nothing.

## Runtime requirements

The daemon **must** run with `privileged: true`, `cgroup: host`, `pid: host`, `userns_mode: host`,
and bind mounts for `/var/run/docker.sock`, `/sys → /host/sys` and `/dev`. That privileged set lives
in one place, `daemon_spec` (`src/launcher/spec.rs`), which the launcher uses to create the daemon;
the Swarm service itself (`launch`) needs only the Docker socket. The `HOST_ROOT_PATH = "/host"`
constant in `src/run.rs` is the inside-container view of the host root; cgroup paths (and sysfs,
when mounted there) are joined against it. The DBus socket mount is optional — enables reload
handling. Mount as `-v /run/dbus/system_bus_socket:/var/run/dbus/system_bus_socket`; the
container-side path must be under `/var/run/` because `dhi.io/static` has no `/var/run → /run`
symlink.

## Conventions worth knowing

- The crate is Linux-only (see *What this is*). Syscalls go through rustix; `libc` and `unsafe` are
  confined to `src/cgroup/bpf_sys.rs`.
- Version strings (`BUILD.version`, `BUILD.commit`, `BUILD.date`) live in `src/version.rs`, read
  at compile time by service-kit's `buildinfo!` from `SWARM_DEVICE_ACCESS_VERSION`,
  `SWARM_DEVICE_ACCESS_COMMIT` and `SWARM_DEVICE_ACCESS_DATE`, which `RUST_VERSION_ENV` in
  make-common's `.mk/rust.mk` sets from git (the date is HEAD's commit date, `GIT_COMMIT_DATE`)
  under the Makefile's `RUST_STAMP_PREFIX` (`make rust-dist`, `make rust-run`,
  `make rust-release-binaries`, to which CI and the release pass `GIT_VERSION`, `GIT_COMMIT` and
  `BUILD_DATE`: the tag, the commit's first seven characters and its commit date; `make rust-build`
  builds unstamped, as the tests do, through the Makefile's `RUST_BUILD_ENV :=`) and the
  Dockerfile's build stage sets from its `VERSION`, `COMMIT` and `DATE` build arguments, which also
  fill the image labels of both targets; unset, they read `dev`, `none` and `unknown`, and an empty
  stamp stays empty (`EmptyStamp::Kept`).
- `src/cgroup/{api,ebpf,v1,v2}.rs` retain NVIDIA's original copyright header (Apache 2.0). Don't
  relicense or reformat that block.
- The published docs are the source of truth for the user-facing story; keep the flag tables
  (`src/cli.rs`), the config keys (`src/config`), the label table (`src/policy`, `docs/labels.md`)
  and the docker-compose snippet in sync if you change flags, keys, labels or mounts.
- Log messages, attribute keys and levels, error texts, exit codes, metric families and Engine
  requests are the 1.x contract. A difference that cannot be avoided gets a numbered Q entry in the
  Migrating from 1.x table (`docs/migration.md`) in the same commit; any other difference is a defect.
- Every Rust and shell source, Dockerfile, the Makefile and the repo-local `.mk` fragments carry the
  Apache-2.0 header (the IntelliJ `Apache-2.0` copyright profile), with the year of the file's first
  commit, after any shebang or Dockerfile parser directive. The `check-license-headers` hook, from
  make-common, checks the whole tree with `.license-headers.conf`; `src/cgroup/{api,ebpf,v1,v2}.rs`
  keep NVIDIA's header, and make-common's files and Rust fixtures under `testdata/` are exempt. A Rust
  file reused from swarm-scheduler-exporter or swarm-rootless-docker adds the provenance comment of
  [`docs/internal/rust-port.md`](docs/internal/rust-port.md) below the header, complete, and never
  the MIT block.
- The image's `dhi.io` bases are pinned by tag, not by digest, on purpose (dhi.io rebuilds its
  tags too often; the Dockerfile says why, and each release records the base digest it shipped,
  read from the build's provenance); the BuildKit frontend is pinned by digest, and the rust tag
  names rust-toolchain.toml's exact release. Dependabot moves the `dhi.io/static` tag as
  `fix(deps)`, and ignores the rust image: a new Rust release moves rust-toolchain.toml, the tag,
  `RUST_VERSION` and the `rust-std` digests together, by hand.

## GitHub conventions

Shared by every `leinardi/*` repository.

- **Workflows:** `ci.yaml` (`changes`, `pre-commit-all`, `rust`, `image`, `audit`,
  `conventional-commits` and the `ci-result` aggregator; the reviewdog jobs on pull requests),
  `integration.yaml` (the testenv suite against a real Docker), `release.yaml` (`guard`, `ci-green`,
  `audit`, `build`, `release`; [`docs/internal/release.md`](docs/internal/release.md)),
  `scheduled-scan.yaml` (weekly: `trivy-gate` on the published `:latest`, cargo-deny on
  `master`, and `trivyignore-refresh`'s pull request for the expiring Trivy exceptions),
  `pre-commit-warmup.yaml` and `docs.yaml` (the documentation site: a strict build on
  pull requests, the Pages deploy from `master`). Shared steps come from
  [gh-composite-actions](https://github.com/leinardi/gh-composite-actions), pinned by SHA.
  `.trivyignore.yaml` holds the scans' accepted findings.
- **Jobs:** every job sets `timeout-minutes` (a composite action cannot time out its own steps).
  Every checkout that pushes nothing sets `persist-credentials: false`; the release's checkout
  sets it too, and its tag push passes the token to that one `git push`. Every job that holds a
  write permission or `id-token` runs in the `release` environment, except the Pages deploy
  (`docs.yaml`), which runs in `github-pages`, held to `master` the same way.
- **Concurrency:** CI (and `integration.yaml`) groups a pull request's runs by
  `${{ github.workflow }} @ <head label>` and cancels the older one; every other run (a push to
  the default branch, a dispatch) gets its own group, `${{ github.run_id }}`, because GitHub keeps
  one pending run per group and the release gate needs CI on the exact commit (see `ci.yaml`). A
  warm-up uses `<name>-${{ github.ref }}`, never a static group. The release uses the one
  `release` group and is never cancelled.
- **Caches:** the default branch is the only writer, because every pull request can restore its
  caches and the default branch cannot restore a pull request's. The pre-commit cache is saved only
  by `pre-commit-warmup.yaml`; CI restores it with `actions/cache/restore` under the same key,
  `pre-commit|<OS>|<resolved Python version>|<hash of .pre-commit-config.yaml>`, so CI sets up the
  warm-up's exact `python_version` (`ci_gates.rs`). The Rust cache is `Swatinem/rust-cache` with
  `shared-key: ci`, saved on `master` only (the `image` job under `ci-static`, `integration.yaml`
  under `ci-integration`; one writer each, and never a `key` beside `shared-key`, which the action
  ignores); the release's `build` job writes its own, `prefix-key: release`, and the `release` job
  restores no cache. No image build uses a layer cache: the prebuilt target is the base plus one
  COPY.
- **pre-commit** is pinned to the same version in CI, the warm-up and the
  `gha-pre-commit-reviewdog-actions` jobs.
- **Release:** `release.yaml` is a `workflow_dispatch` with an optional `version` and a `dry_run`,
  built from gh-composite-actions (`release-version`, `require-ci-green`, `require-job-success`,
  `release-mode`, `toolchain-record`, `toolchain-recover`, `check-pinned-bases`, `trivy-gate`,
  `binary-attestation-status`, `setup-zigbuild`, `setup-cargo-deny`). Its `build` job compiles the
  binaries with `contents: read` and no secret; the `release` job, the only one that can write,
  takes them by sha256 and runs no cargo, zig or make. svu derives the version from the commits only
  when none is given, and is installed only then, so a version entered by hand releases even when
  GitHub's release downloads fail. Trivy is never pinned: `trivy-gate` installs its latest release.
  A push to `master` that merges a Dependabot pull request releases a patch on its own when only
  Dependabot's work is unreleased and one commit is a `fix(deps)` (gh-reusable-workflows'
  `dependabot-release` with `ecosystems: docker cargo`); every other push stops at that job.
- **Dependabot:** monthly, `cooldown: default-days: 7`, labels `dependencies` and `ci`, one group
  per ecosystem. The shipped ecosystems use `fix(deps)`: `cargo` (with `prefix-development:
  chore(deps)` and separate production and development groups) and `docker` (the runtime base's
  tag); GitHub Actions and pre-commit use `chore(deps)`.
- **Issue and pull request templates:** keep the Step 1/2/3 structure of template-default, with
  this repository's project name, version command, environment block, snippet language and extra
  checkboxes. The pull request checklist always keeps the Conventional Commits and
  validation-matrix items.

## Project skills

Skills live in `.agents/skills/` (symlinked as `.claude/skills`). Load them before the work, not
after review:

- `trust-boundary` — before touching `src/config`, `src/policy`, label parsing or rule collection
  in `src/processor`, the CLI and `SIGHUP` reload path (`src/cli.rs`, `src/cli/settings.rs`,
  `src/run.rs`), `src/launcher`, the HTTP server (`src/server.rs`, `src/server/`),
  `deployments/docker/Dockerfile` or anything else under `deployments/**`, or `examples/**`.
- `adversarial-review` — for any review request ("review my diff", "is this ready to merge").

`adversarial-review` points at [`docs/internal/rust-port.md`](docs/internal/rust-port.md) as
the reuse ledger, with the crates, the design decisions and the provenance of every component
reused from swarm-scheduler-exporter or swarm-rootless-docker. Check the ledger, and update its row
in the same commit, when a reused component changes or an upstream fix is taken.

## Quality rules not enforced by tooling

- **Reuse before writing.** Check the workspace, the rust-common crates and the reuse ledger in
  [`docs/internal/rust-port.md`](docs/internal/rust-port.md) for an existing helper or component
  (the `LogHandle`, `processor::rules::is_mount_source`, the injected `Clock`, the backoff
  constants, the `Recorder` and its no-op form, `lexpath`, `text`, `test_support`) before adding
  one. A helper every project would want goes to rust-common, not here.
- **Fail closed.** An empty, unknown or malformed mode, config value or label denies or skips — it
  never falls back to wider device access.
- **Deletion smell.** Removing a user-visible surface (flag, key, label, metric, documented
  behavior) and flipping its test to assert absence needs a line in `README.md` or `docs/**` that
  retires it; a commit message is not enough.
- **Only `changes` decides a skip.** A CI job may be skipped only when gh-composite-actions'
  `ci-changes` (`ci.yaml`'s `changes` job, `integration.yaml`'s `changes` step) finds that the
  checked-out merge commit's paths cannot affect it, by the base commit's
  `.github/ci-changes.rules`, never the copy under review. It fails closed: a path no rule matches,
  a commit it cannot prove is the pull request's merge, a change of the rules themselves, or a
  missing or malformed decision runs everything, and `ci-result` (the action, with no checkout)
  accepts a skip only on an explicit `false`. A push to `master` skips only `audit`, whose
  advisories the release's own `audit` job and the weekly scan check. A path gets a `none` rule only
  when it cannot affect the checks the rules skip, and every new top-level file needs a rule.
- **Suppressions show their work.** A new `#[expect(...)]`, `# shellcheck disable=` or
  `# droast ignore=` explains why the fix does not apply here, not which rule fired; `#[expect]`
  carries it in `reason = "..."` and droast in `reason="..."`.

## Validation matrix

Run before considering an edit done. `make check` applies to every row.

| You edited | Run |
| --- | --- |
| `**/*.rs`, `clippy.toml`, `rustfmt.toml` | `make verify`, then `make check-stage` |
| `src/{daemon,processor,cgroup,launcher}/**`, `testenv/**` | also `make test-integration` (Docker); `SDA_IT_ENFORCE=1` only on a throwaway host |
| `tests/testdata/**` (the 1.x captures and fixtures) | `make verify`; they are frozen 1.x captures (docs/internal/rust-port.md, 1.x fixtures): never regenerate one by hand |
| a `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, `deny.toml`, a rust-common `tag` bump | `make verify`, `make rust-deny`; both need the network (cargo fetches the new git checkout and crates, cargo-deny the advisories). Iterate on a shared crate with the uncommitted `[patch]` table (*Shared crates*), never committed |
| `deployments/docker/Dockerfile`, `droast.toml`, `.dockerignore` | `cargo test --locked -p meta --test dockerfiles --test toolchain` (droast runs in `make check`); gh-composite-actions' `check-pinned-bases` with `--tag-only dhi.io` on the Dockerfile; `make rust-release-dist`, then `make image-build-test`, and with QEMU `make image-build-test IMAGE_PLATFORM=linux/arm64 IMAGE_TEST_TIER=reduced`; `make docker-build` (all need a `dhi.io` login) |
| `.mk/rust-release.mk`, `.mk/image.mk`, `scripts/image-test.sh` | `make rust-release-dist`, then `make image-build-test` (pinned zig on PATH) and the arm64 run above, `cargo test --locked -p meta --test toolchain`; keep `docs/internal/release.md#what-ci-proves` true |
| `.trivyignore.yaml` | every entry scoped to paths or purls, with a statement and an `expired_at`; scan the prebuilt image with the latest Trivy as `trivy-gate` runs it (`--ignore-unfixed --severity HIGH,CRITICAL --ignorefile .trivyignore.yaml`) |
| `.license-headers.conf` | `pre-commit run check-license-headers --all-files --verbose` |
| `meta/**` | `make verify` |
| `.github/workflows/**`, `.github/dependabot.yml` | `pre-commit run actionlint --all-files`, `cargo test --locked -p meta` (Rust release, zig, rust-std and ShellCheck pins, Trivy never pinned, vacuous flags, required gates, skipped hooks and jobs, cache keys, the Python release, no build in the release's privileged job); reason through each trigger the workflow has (pull request, fork pull request, push, dispatch, schedule); for `release.yaml`, keep `docs/internal/release.md` in step and dispatch a dry run once CI passed on the commit; for `ci.yaml`'s `image` job, keep `docs/internal/release.md#what-ci-proves` true |
| `.github/ci-changes.rules` | `cargo test --locked -p meta --test ci_gates`; keep the skip rule above and `docs/internal/release.md#required-checks` true |
| `.pre-commit-config.yaml`, `Makefile`, `.mk/**` | `make check`, `cargo test --locked -p meta`, `make help` |
| `scripts/hooks/rustfmt-on-edit.sh` | shellcheck (in `make check`); no test package: run it once by editing a `.rs` file in Claude Code |
| `README.md`, `docs/**/*.md`, other Markdown | the `lychee` hook (`--offline --include-fragments`); prose wraps at 100 columns (markdownlint in `make check`) |
| `docs/**` (published pages), `zensical.toml`, `overrides/**`, `tools/docs/**` | also `make docs-build` (strict); `docs/internal/` is never published (`exclude_docs`) |
| `.agents/skills/**` | the Markdown row |

## Commit messages

All commits MUST be Conventional Commits 1.0.0 **with a scope**:
`<type>(<scope>)[!]: <description>`, optional blank-line body and footers. Enforced by the
`conventional-pre-commit` `commit-msg` hook (`--force-scope`) and by the `conventional-commits` CI
job. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, `style`,
`revert`. Breaking changes use `!` before `:` or a `BREAKING CHANGE:` footer. Release notes are not
built from these messages: `gh release create --generate-notes` lists the merged pull requests by
title. Examples: `fix(processor): skip unresolvable symlinks`, `ci(dependabot): add dhi registry`.

Release versions are derived by `svu` from the commits since the last tag, so a wrong type ships a
wrong version:

| Release | Commit | Example |
| --- | --- | --- |
| major | any type with `!` before the colon, or a `BREAKING CHANGE:` footer | `feat(config)!: drop the legacy key` |
| minor | `feat` | `feat(policy): add a device allowlist` |
| patch | `fix` | `fix(processor): skip dangling links` |
| none | everything else: `perf`, `refactor`, `build`, `ci`, `chore`, `docs`, `style`, `test`, `revert` | `perf(daemon): ...` |

The highest bump among the commits wins; with only "none" commits since the last tag, a release with
no version fails with "nothing to bump".

**Pick the type by whether the change should ship, not by what kind of change it is.** Anything that
changes the shipped binary or image and that users should receive is `fix` (or `feat`), even when it
is a performance improvement, a refactor or a revert:
`fix(daemon): arm the prune timer only while it has entries`, not `perf(daemon): ...`. Use `perf`,
`refactor`, `style` and `revert` only when the commit is deliberately not meant to trigger a release
on its own. A `revert` of a shipped `feat` or `fix` is itself a `fix`. `svu` matches `feat`/`fix`
anywhere in the subject (e.g. `prefix:` counts as `fix:`), so avoid a word ending in `feat` or `fix`
directly before a colon in other subjects. PRs land as merge commits, so every commit counts, not
just the PR title. See [`docs/internal/release.md`](docs/internal/release.md).


# For this repository

The summary of every review ends with the sentence "The long rules were read to the end."
