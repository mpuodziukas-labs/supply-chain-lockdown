# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=b570e80c -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST SP 800-53 Rev 5 | SR-3 | Supply Chain Controls and Processes | Fails planted unpinned dependencies, install scripts, unhashed requirements, redirected indexes and unpinned CI actions. | `python3 evaluate.py` |
| NIST CSF 2.0 | GV.SC | Cybersecurity Supply Chain Risk Management | Scores static supply chain rules against planted bad manifests and clean look-alikes. | `python3 evaluate.py` |
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Runs the rule tests. | `make test` |
| NIST SSDF (SP 800-218) | PW.8 | Test Executable Code to Identify Vulnerabilities | Plants single-line bugs in the rules and requires each to fail a test. | `make mutants` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 2 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
