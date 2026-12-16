# Tutorial: run your first study as a new researcher

This walkthrough uses the local browser interface and the built-in synthetic
A/B/C practice demonstration. It takes a few seconds with small populations.
Synthetic results are never human evidence.

1. **Install and start** (see [PLATFORM.md](PLATFORM.md)):

   ```sh
   scripts/install.sh
   ~/.local/bin/iel-workbench-serve
   ```

   Open `http://127.0.0.1:8765`. The header reports whether the pinned native
   IdentityOS persistence layer is available.

2. **Create a draft experiment.** On *Study workspace*, keep plugin
   `Synthetic A/B/C practice demonstration`. Enter a study ID (e.g.
   `SYNTH-ABC-1`), a title and description. Set development population size
   `8` and confirmation population size `8` (or keep defaults 80/160 for the
   recorded demo). Click **Create experiment draft**. Nothing has executed yet.

3. **Freeze the protocol.** Select the experiment in the list, review the JSON,
   limitations and evidence class, then click **Freeze protocol**. The frozen
   protocol SHA-256 appears. Draft changes and execution are refused before
   this step; confirmation requires the freeze.

4. **Run development.** Click **Run development split**. A real worker
   subprocess launches; the active-run card and *Runs & recovery* page stream
   progress and structured logs. Inspect the paired contrast table (observed
   effect, known-truth expected effect, absolute error, bootstrap 95% CI, CI
   coverage), cost accounting and deliberately misspecified analyses.

5. **Verify and export.** In the job detail panel click **Verify integrity**;
   every hashed artifact and the frozen protocol are checked. Click **Export
   package** to write a directory containing the frozen protocol, results,
   report, manifest and README.

6. **Reproduce.** Click **Reproduce & compare**. A new job reruns the same
   frozen protocol from scratch. On completion it compares scientific content
   against the original, ignoring only environment, elapsed time, local store
   path, timestamp and job ID. The result is shown as matched or disagreed.

7. **Inspect a confirmation run and failures.** Run the confirmation split.
   Confirmation evaluates the five prespecified gates. With a small population
   some gates can fail from sampling noise alone; failures are displayed in red
   and no threshold is changed after seeing them. With the recorded 80/160
   populations the synthetic demo's confirmation gates all pass.

8. **Compare runs.** Use *Compare* to choose any two completed runs; the page
   reports scientific equality and differing top-level sections.

9. **Cancel and recover.** A running job can be cancelled with SIGINT from the
   UI; it is recorded as interrupted, never completed. If the server restarts
   while a worker has vanished, the job is recovered as interrupted with
   partial artifacts preserved. Start a new run from the frozen protocol; old
   jobs are never overwritten.

10. **Extend.** Drop an external plugin file on `IEL_PLUGIN_PATH`, restart the
    server, and it appears in the plugin selector and diagnostics page. See
    [EXTENSIONS.md](EXTENSIONS.md).

## Command-line equivalent

```sh
export IEL_WORKBENCH_HOME=/tmp/iel-tutorial
python -m workbench lab-new --plugin abc-practice --study-id TUT-1 \
  --title "Tutorial study" --options '{"development_size":8,"confirmation_size":8}'
# copy the returned experiment id, then:
python -m workbench lab-freeze --experiment <id>
python -m workbench lab-run --experiment <id> --split development
python -m workbench lab-verify --job <job-id>
python -m workbench lab-export --job <job-id>
python -m workbench lab-reproduce --job <job-id>
python -m workbench lab-compare <job-a> <job-b>
```
