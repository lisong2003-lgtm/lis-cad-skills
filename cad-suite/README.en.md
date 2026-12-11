# cad-suite · CAD workflow orchestrator

> Chinese: [README.md](README.md)

`cad-suite` connects twelve CAD skills into one auditable flow:

`drawing evidence -> cad-contract/v1 -> relation/aggregation -> clash review -> specialty quantity take-off -> report`.

The suite does not copy domain algorithms. Each source skill stays independently installable and upgradeable.

## Local or cloud

- **Local/free:** process drawings only on the local machine or NAS. Use this path for company, client, and construction data.
- **Cloud pay-per-run:** `probe` sends only filename, size, and SHA-256; `complete` uploads the file and the server verifies that hash. The default endpoint is `https://43-132-217-234.sslip.io`. Price is CNY 0.5 per run, as returned by the HTTP 402 bill.
- Every output is `final_quantity=false`: a candidate or estimate draft, never a settlement quantity.

## Install order

```bash
python3 scripts/check_install.py          # PARTIAL is valid when modules are not installed yet
python3 scripts/check_install.py --strict # must be READY before release acceptance
```

The release package contains the orchestration layer only. External modules may live in a plain skill directory, a SkillHub namespace directory such as `@user/cad-file-reader`, or any `SKILLS_HOME` root. See [references/module-install.md](references/module-install.md).

Core modules: `cad-file-reader`, five specialty quantity skills, `tufang-suanliang`, `lis-skill-bus`, and `cad-clash-check`. Optional: `cad-block-explode` and `industrial-drawing-reader`.

## Quick local run

```bash
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 scripts/suite_run.py \
  --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out \
  --drawing-unit mm
```

Use `--targets ...` for specialty dispatch, `--prebuilt ...` to reuse existing detail JSON, and `--drawing-unit` whenever the drawing does not declare `$INSUNITS`.

## Paid request flow

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

`complete` requires `--proof`, and the uploaded file must match the SHA-256 bound during `probe`. Retry with the same file and proof; a repeated order is not charged twice. See [references/pay-protocol.md](references/pay-protocol.md).

## Retention and verified tooling

Version 0.4.10 uses per-request workspaces. Uploaded drawings, converted files, intermediate files, and request-local caches are deleted when the request finishes. The derived report is retained for 30 minutes by default and is then cleared; financial audit fields remain. Replaying an expired order returns `410 RESULT_EXPIRED` without charging or rerunning.

This is application-level deletion, not physical SSD erasure or cryptographic destruction. Root access, snapshots, backups, and infrastructure-layer copies are outside that guarantee. Company drawings should remain on the local path.

Windows smoke tests run on GitHub Actions `windows-latest` with synthetic DXF and generated `.cmd` launchers; no Wine and no company drawings. ODAFileConverter 27.11.0.0 and LibreDWG 0.15 `dwg2dxf` were technically tested on a production server with one authorized real drawing. ODA commercial SaaS licensing remains a separate legal gate. TeighaFileConverter is not installed from an untrusted package. The current `sslip.io` endpoint is usable but has ownership-verification risk; a controlled domain is recommended for commercial launch.

## Outputs

Start with `SUITE-REPORT.md` and `run-summary.json`. The machine contract is `contracts/*.contract.json`; quantity dispatch is in `qty-handoff.json`; cross-drawing summaries are in `aggregate.json` and `relation.json`.

See [references/examples.md](references/examples.md), [FAQ](references/faq.md), and [boundaries](references/boundaries.md).

## Safety boundaries

- Local mode never uploads drawings.
- Cloud mode only handles files the user explicitly allows to upload; company drawings and construction records are forbidden.
- Missing values are reported as `unknown`, `degraded`, or `unavailable`; they are never invented.
- Review candidates are not promoted to confirmed evidence.
- Outputs are not quantities for settlement, fabrication, or formal pricing.
