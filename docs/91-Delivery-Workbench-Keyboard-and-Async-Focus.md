# Delivery workbench keyboard and asynchronous focus

The R01-R10 workbench now preserves keyboard context at phase boundaries and during asynchronous work. When Previous or Next reaches its disabled boundary, focus moves to the native phase selector. An atomic status message announces the phase name, position and status; the full detail region is no longer a live announcement.

Loading sets aria-busy on the workbench and clears it for the latest request only. Refresh remains available. If a refresh disables the currently focused phase control, focus returns to that control after success, or to Refresh after an unavailable response. Focus that the user moves elsewhere is preserved. Older responses cannot overwrite a newer result or clear its busy state.

Keyboard activation of Run isolated pilot moves focus to the native pilot-details summary, which remains operable while the request is pending. The button exposes its busy state; the metric says Running. Phase browsing remains available. Completion keeps the user's selected phase and current focus instead of routing automatically to R10. Feedback still states that generated records establish no human acceptance or release approval.

Workbench buttons, selects and the pilot summary have a minimum 44 CSS-pixel height. Detail text and evidence links use larger type. A short note explains that evidence links open another tab. These refinements do not establish full accessibility conformance.

## Browser keyboard replay

With Playwright and Chrome already installed, run:

```powershell
python -m scripts.verify_keyboard_browser --browser-path 'C:\Program Files\Google\Chrome\Application\chrome.exe' --output-dir .local/new-delivery-keyboard-run --enterprise-delivery
```

The output directory must be new. No dependencies or browsers are installed by this command. The runner creates an isolated fixture database and restricts browser requests to its loopback proxy. Task-entry focus is programmatic; subsequent actions use browser Tab, Shift+Tab, Enter, Space, Home, End and arrow input. Controlled request delays and a generated unavailable response exercise pending, retry and stale-response paths; the pilot itself executes against the isolated application.

The runner retains the earlier navigation/environment keyboard paths and adds workbench entry, native selection, phase boundaries, export/download, focus outlines, busy state, pending-pilot navigation, completion focus/selection preservation, error/retry, out-of-order response handling, target heights and page geometry. It records the selected-source identifier and rejects source changes during execution.

The recorded workstation keyboard replay uses its existing Python 3.14.8 / Playwright 1.65.2 installation and Chrome 159. The strict core-quality and fixture/bearer UI suites are separately replayed on pinned Python 3.12.10. This is a programmatic Chromium keyboard check across four CSS widths (1440, 768, 390, 320); it is not manual keyboard review, a screen-reader test, physical-device acceptance, bearer-role keyboard coverage or WCAG certification. R08 human acceptance remains open.

See [current verification](../evidence/delivery-keyboard-verification.md) and [raw keyboard records](../evidence/delivery-keyboard-ui/results.json). Source-bound reference and PostgreSQL proofs are refreshed after selected files change; current verification reports remain outside the selected-source catalog to avoid self-reference.
