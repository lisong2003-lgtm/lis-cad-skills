# cad-suite · Comprehensive CAD recognition and batch evidence extraction

> Chinese: [README.md](README.md)

`cad-suite` provides one auditable entry point for comprehensive CAD recognition, batch drawing evidence extraction, cross-drawing aggregation, clash candidates, specialty dispatch, and candidate ledgers:

`drawing evidence -> cad-contract/v1 -> relation/aggregation -> clash review -> specialty quantity take-off -> report`.

Domain algorithms stay in external skills. This layer provides contracts, dispatch, audit, and the license gate.

## Download, execution, and pricing

- **Download/install:** free. The package can be inspected without running formal recognition.
- **Local formal execution:** billed per input drawing. Standard price is CNY 0.5 per drawing, as returned by the HTTP 402 bill. Only type, size, and SHA-256 are sent to the license endpoint; drawing bytes are not uploaded.
- **Cloud optional execution:** billed per run. `probe` sends filename, size, and SHA-256; `complete` uploads a file only after the user explicitly allows it. Company drawings and construction records must remain local.
- **Dry-run:** `--dry-run` only prints the billable manifest and fingerprint, without formal recognition or charging.
- Every output is `final_quantity=false`: a candidate or estimate draft, never a settlement quantity.

## Install order

```bash
python3 scripts/check_install.py          # PARTIAL is valid when modules are not installed yet
python3 scripts/check_install.py --strict # must be READY before release acceptance
```

The release package contains the orchestration layer only. External modules may live in a plain skill directory, a SkillHub namespace directory such as `@user/cad-file-reader`, or any `SKILLS_HOME` root. See [references/module-install.md](references/module-install.md).

Core modules: `cad-file-reader`, five specialty quantity skills, `tufang-suanliang`, `lis-skill-bus`, and `cad-clash-check`. Optional: `cad-block-explode` and `industrial-drawing-reader`.

## Local formal run

```bash
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out --drawing-unit mm --dry-run

node scripts/pay-driver.mjs license-probe --files /tmp/cad-suite-sample.dxf
node scripts/pay-driver.mjs license-pay --order <out_trade_no>
node scripts/pay-driver.mjs license-complete --files /tmp/cad-suite-sample.dxf --proof '<payment_proof>'
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out --drawing-unit mm \
  --license-ticket ~/.cad-suite/pay-state/meta.json
node scripts/pay-driver.mjs license-ack
```

Use `--targets ...` for specialty dispatch, `--prebuilt ...` to reuse existing detail JSON, and `--drawing-unit` whenever the drawing does not declare `$INSUNITS`.

## Optional cloud flow

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

The local license flow sends metadata only and issues a short-lived ticket bound to the order, fingerprint, drawing count, and expiry. The cloud `complete` step requires `--proof`, and the uploaded file must match the SHA-256 bound during `probe`. Retry with the same file and proof; a repeated order is not charged twice. See [references/pay-protocol.md](references/pay-protocol.md).

## Retention and verified tooling

Version 0.4.11 uses per-request workspaces. Uploaded drawings, converted files, intermediate files, and request-local caches are deleted when the request finishes. The derived report is retained for 30 minutes by default and is then cleared; financial audit fields remain. Replaying an expired order returns `410 RESULT_EXPIRED` without charging or rerunning.

This is application-level deletion, not physical SSD erasure or cryptographic destruction. Root access, snapshots, backups, and infrastructure-layer copies are outside that guarantee. Company drawings should use the local formal path only.

Windows smoke tests run on GitHub Actions `windows-latest` with synthetic DXF and generated `.cmd` launchers; no Wine and no company drawings. ODAFileConverter 27.11.0.0 and LibreDWG 0.15 `dwg2dxf` were technically tested on a production server with one authorized real drawing. ODA commercial SaaS licensing remains a separate legal gate. TeighaFileConverter is not installed from an untrusted package. The current `sslip.io` endpoint is usable but has ownership-verification risk; a controlled domain is recommended for commercial launch. Production availability must be confirmed by deployment, health checks, order reconciliation, and an authorized real-drawing run; commercial licensing and tax reconciliation remain separate gates.

## Outputs

Start with `SUITE-REPORT.md` and `run-summary.json`. The machine contract is `contracts/*.contract.json`; quantity dispatch is in `qty-handoff.json`; cross-drawing summaries are in `aggregate.json` and `relation.json`.

See [references/examples.md](references/examples.md), [FAQ](references/faq.md), and [boundaries](references/boundaries.md).

## Safety boundaries

- Local formal execution never uploads drawing bytes; only type, size, and SHA-256 are sent to the license endpoint.
- Cloud mode only handles files the user explicitly allows to upload; company drawings and construction records are forbidden in that mode.
- Missing values are reported as `unknown`, `degraded`, or `unavailable`; they are never invented.
- Review candidates are not promoted to confirmed evidence.
- Outputs are not quantities for settlement, fabrication, or formal pricing.
