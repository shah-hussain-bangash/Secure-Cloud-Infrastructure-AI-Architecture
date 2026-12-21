# Microsoft Edge keyboard and layout replay

On 21 December 2026 the installed **Microsoft Edge 159.0.4402.72** passed the existing browser-driven keyboard suite against the unchanged selected application source:

`6a7d942859a51741c98d18fa9953e6f0abcb94dab641e0f8ffc4c37658b387ce`

| CSS width | Assertions passed | Recorded page script errors |
| --- | --- | --- |
| 1440 | 89 / 89 | 0 |
| 768 | 93 / 93 | 0 |
| 390 | 93 / 93 | 0 |
| 320 | 93 / 93 | 0 |
| Total | 368 / 368 | 0 |

This extends the Chrome replay with another installed browser application. Both are Chromium-based; this result does not establish independent-engine compatibility.

## Executed workflow

The existing runner exercised native navigation and search, responsive navigation behavior, workflow fixture controls, R01–R10 delivery controls and asynchronous focus, local operations controls, and offline cloud snapshot comparison/filter/export/clear. Task-entry focus is set programmatically; subsequent actions use browser keyboard input. Geometry assertions cover measured desktop-browser CSS frames rather than physical devices.

The runner created an isolated temporary fixture database and a loopback HTTP server. It restricted page requests to that fixture server, used generated data and closed its browser, server and temporary workspace afterward. No production service, external identity provider, real cloud account or model provider was used. The runtime used Python 3.14.8 / Playwright 1.65.2 as a separate browser controller; it does not replace strict Python 3.12 application acceptance. The restricted-runtime flag was false; the runner did not request its optional no-sandbox mode.

## Reproduce without installation

From the repository in PowerShell, using the already installed Python 3.14 browser controller:

```powershell
py -3.14 -m scripts.verify_keyboard_browser --browser-path "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --output-dir evidence/edge-cloud-snapshot-keyboard-new --enterprise-delivery --operations --cloud-snapshots
```

The output directory must be new. Use module invocation (`-m scripts.verify_keyboard_browser`) so repository imports resolve from the root. An initial direct-file invocation failed to resolve `scripts` before creating the test workspace or running browser assertions; the module invocation above completed successfully. No runner assertions or application files were changed for this replay. The existing Python 3.14 controller emitted a Starlette/httpx deprecation warning; no dependency changes were made.

## Evidence and limits

- [Source-bound raw results](../evidence/edge-cloud-snapshot-keyboard/results.json)
- [Replay provenance and checksums](../evidence/edge-keyboard-provenance.json)
- [Earlier Chrome and application verification](../evidence/cloud-snapshot-verification.md)
- [Keyboard input method and limitations](91-Delivery-Workbench-Keyboard-and-Async-Focus.md)

The source-selection ID was unchanged before and after the replay. Existing application tests, reviewer ZIP and R01/R04 proof records were not regenerated or promoted by this additional browser result. This document and current evidence remain outside the explicit selected application catalog to preserve source identity and avoid self-referential proof hashes.

No manual accessibility, screen-reader, physical-device, Firefox/Safari, bearer-role or enterprise acceptance is established by this fixture keyboard run. Eight enterprise gates remain pending. Overlapping suites are not added as independent coverage. Integrations remain disconnected and spending stays zero.
