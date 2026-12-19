# Workspace navigation search

**19 December 2026 · Local UI enhancement · Source revision `fcaffa731bad2e0a66edd8ebfb6f5e59844ffda6`.**

The portal contains 28 existing destinations across Workspace, Review & assurance and Governance. A compact sidebar search filters those destinations without changing the report contents, API contracts, local case state or external systems.

- Search module labels or common terms such as EUC, physical security, Azure, IAM, technical debt and disaster recovery.
- Case-insensitive multi-token filtering; empty groups are concealed and a match count is announced.
- Clear restores all links. Enter follows the sole matching link using the existing destination navigation. Escape clears an active query first; subsequent Escape retains the compact menu's existing behavior.
- The input is visible only when its script initializes. Navigation remains available without JavaScript. Hidden links are not keyboard destinations; responsive focus restoration ignores hidden links.
- Search is entirely local to navigation labels and explicitly authored aliases. There is no record search, data collection or new network call.

## Verification

The published baseline HTML, CSS, application JavaScript and historic dashboard test were matched with local Git blob hashes before the edit. The old local-assets assertion now explicitly requires the two known local scripts in order rather than allowing arbitrary scripts.

| Check | Result |
|---|---|
| Local syntax checks | Both JavaScript files passed |
| Mock DOM | Passed: 28 links, aliases, case/token matching, hidden groups, no match, reset, sole-result Enter and Escape |
| Full local Linux Python suite | 211/211 passed in 2.290 seconds (includes four new static integration contracts) |
| Windows and actual browser rendering | Pending for this new UI revision; prior 207/207 Windows tests and 48/48 sampled checks remain historical |
| External integration / independent acceptance | None; still pending |

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node scripts/verify_navigation_search.js
```

[Test contracts](../tests/test_navigation_search.py) · [Mock runner](../scripts/verify_navigation_search.js). The mock does not establish real keyboard/browser behavior, layout, accessibility or physical-device acceptance. No actual participant results or production approval are claimed. The earlier fictional task study must pin its original version or revise both comparison conditions before use of this enhancement.
