# IEL-009 provenance

Integrated into the research workbench from branch `research/iel-009-policy-effect-recovery`
at commit `adc3acf` (original experiment execution commit recorded in
`docs/IEL-009-FINDINGS.md`). The code and archived `frozen.json` / `scored.json`
are unchanged. This is a synthetic experiment; no human records are included.

Run:

```sh
cd research/iel009
python -m unittest -v test_policy_recovery.py
python policy_recovery.py predict /tmp/iel009-frozen.json
sha256sum /tmp/iel009-frozen.json
python policy_recovery.py score /tmp/iel009-frozen.json \
  --expected-sha "$(sha256sum /tmp/iel009-frozen.json | cut -d' ' -f1)" \
  --out /tmp/iel009-scored.json
```
