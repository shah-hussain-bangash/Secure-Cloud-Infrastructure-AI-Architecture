# Browser-driven keyboard verification

The local Chrome replay uses Playwright keyboard input (Tab, Shift+Tab, Enter, Space and Escape), rather than DOM-dispatched key events. It exercises an isolated FastAPI TestClient workspace behind a loopback-only HTTP proxy. Page requests are restricted to that local server. The script installs nothing and does not connect to any cloud, identity provider, model or GitHub runner.

Task-entry focus is sometimes set programmatically to keep each workflow bounded. Subsequent keyboard actions are browser-driven. This is automated evidence, not a human keyboard review, screen-reader test, physical-device test, full sequential tab-order audit or WCAG conformance assessment. Fixture mode only is covered; prior bearer-role browser results remain separate.

## Recorded paths

- First Tab reaches the skip link; Enter transfers focus to the workspace.
- Module search, forward/reverse tabbing, single-result Enter routing, destination focus and current-link state.
- Compact-menu close after navigation, first Escape clearing search, second Escape closing the menu and returning focus, and Space reopening it.
- Roadmap search, tab order through its filter/reset controls and focus return after reset.
- Native details expansion with Space and collapse with Enter.
- Environment refresh, table-region tab stops, keyboard JSON download, visible export focus outline and reverse tab return.
- No horizontal page overflow or uncaught page-script errors in these sampled paths.

The replay passed 104/104 assertions across 1440, 768, 390 and 320 CSS-pixel viewports. Compact-menu checks apply only below its breakpoint. The installed tools were Python 3.14.8, Playwright 1.65.2 and Chrome 159.0.8154.59. Reference Python/dependency replay, manual acceptance and other browser engines remain pending.

## Reproduce

With Playwright and Chrome already installed, from the repository root:

```powershell
python -m scripts.verify_keyboard_browser --browser-path 'C:\Program Files\Google\Chrome\Application\chrome.exe' --output-dir evidence\keyboard-replay-new
```

The output directory must not exist. Results are JSON; no browser profile or downloaded report is retained after the temporary browser context closes. The recorded restricted execution environment required `--restricted-runtime`, which adds Chrome's no-sandbox flag. Use that option only in an isolated test environment; normal runs keep the browser sandbox enabled. No browser or dependency download occurs automatically.

See `evidence/keyboard-browser-release/results.json` for the final raw record and `evidence/keyboard-browser-verification.md` for regression/package acceptance scope. The dashboard accessibility checklist and R08 retain manual review as pending. Adding these checks does not authorize a merge, live integration or production release.
