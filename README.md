# Group 104 v2 • SQLite and LMDB

Open START.html in a browser to read the results, screenshots and Python files without installing Python. The matching Word report is titled Recovering Deleted Orders in SQLite and LMDB. Keep any documents with student IDs or signatures outside the public repository.

## Extra checks for Table V and access control

The extra/ directory contains the small disposable access test results and the 100,000 and 250,000 order runs. Run python scale.py to validate all 90 recorded restore rows and regenerate scale.csv. Run python extra.py extra_new after installing requirements to repeat the additional tests. Then run python scale.py extra_new results nosql to combine them with the recorded 500,000-order runs. Substitute sql_new and kv_new for results and nosql if you repeated the main runs. Use a fresh extracted copy to avoid replacing the summary files. For a live Windows screenshot use ./capture.ps1 -Script extra.py -Run extra_new with the desired Python executable via -Python.

# Recovering deleted orders in SQLite and LMDB

The two experiments generate the same 500,000 synthetic orders in temporary local databases. No database server, account or private data is needed. All deletes target the generated copies. Run with ordinary Python (assertions enabled).

## Inspect the recorded run

Open results/ for SQLite and nosql/ for LMDB. Each contains an intermediate and a final PNG capture of the live Windows Forms runner, a transcript, events.json and runs.csv. Open timing.svg in a browser. The 20 conference sources are linked in sources.md.

Run `python analyse.py` in this folder to check the 30 recorded restores, compare the three stage hashes across engines and rebuild summary.csv and timing.svg. Only the standard library is needed for analysis. The summary uses milliseconds, while runs.csv uses seconds. The chart scale is fixed to the recorded run.

## Reproduce in fresh directories

Tested on Windows 11 with Python 3.12.16, SQLite 3.55.0 and py-lmdb 3.0.0 (LMDB 0.9.36). SQLite is supplied with Python. For Windows PowerShell, from the extracted folder run

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe benchmark.py sql_new
    .\.venv\Scripts\python.exe keyvalue.py kv_new
    .\.venv\Scripts\python.exe analyse.py sql_new kv_new

For live window captures, replace the two benchmark commands with

    .\capture.ps1 -Python .\.venv\Scripts\python.exe -Script benchmark.py -Run sql_new
    .\capture.ps1 -Python .\.venv\Scripts\python.exe -Script keyvalue.py -Run kv_new

Choose new run names each time. Analysis replaces the root summary and chart, so use a separate extracted copy for reruns. Locked temporary LMDB files can remain after Windows cleanup. Timing varies with cache state and machine load.

## Interpretation

The base archive predates all corrections. The target is after events 1â€“3. The fourth event deletes every tenth order. False in the target column is expected for both base-only paths. Each reproduces the base hash while leaving 50,000 prices stale. Replay must return the target hash. Each additional over-replay control must reproduce the damaged hash. These controls are asserted inside the benchmark scripts. The JSON history is written after the fault and models a known cutoff. It is unsuitable for live disaster recovery.

The report uses exact byte lengths, median capture, median restore and median time including validation. Replay reuses the image capture time. Its capture adds JSON serialization and writing. The verified interval includes all restore work, a digest scan and amount checks, plus SQLite integrity_check. The benchmark does not force a cold cache or measure service downtime.

OpenAI Codex assisted with implementation, execution, analysis and documentation.
