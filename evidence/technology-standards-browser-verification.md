# Technology standards dashboard — Windows and browser verification

19 December 2026. Application revision `1e49e76b1ff41c7f836d6379b31de39c337ef4c1`. Windows Python unittest discovery passed **195/195 in 10.501 seconds**. The existing Starlette TestClient deprecation warning did not fail the suite.

An isolated local Microsoft Edge session using disposable synthetic data passed **48/48 sampled checks**. The browser verified the summary, unapproved standards, exception count, navigation focus, modernization/evaluation/retirement filters, reset, exact in-memory export contents, clearing stale content after a failed refresh, recovery after refresh, and sampled layout bounds.

| View | Measured CSS viewport | Client / scroll width | Checks |
|---|---|---|---|
| desktop | 1440 × 844 | 1425 / 1425 | 12/12 |
| tablet | 768 × 844 | 753 / 753 | 12/12 |
| narrow | 390 × 844 | 375 / 375 | 12/12 |
| filtered-modernize | 1440 × 844 | 1425 / 1425 | 12/12 |

Thirteen elements were sampled per view; none exceeded the measured content bounds. Captures are 1600 × 950 outer screenshots with the measured inner CSS frame. Preview inspection showed the responsive catalog, focus outline, and modernization filter. This is not a physical-device test, comprehensive browser/accessibility audit, actual OS download verification, production acceptance or independent architecture approval. No real vendor support information or operational changes were tested.

[Raw checks](technology-standards-browser-results.json) · [Runner](../scripts/verify_technology_standards_browser.py)

## Actual screenshots

### desktop

![desktop actual local browser capture](screenshots/technology-standards/desktop.png)

### tablet

![tablet actual local browser capture](screenshots/technology-standards/tablet.png)

### narrow

![narrow actual local browser capture](screenshots/technology-standards/narrow.png)

### filtered-modernize

![filtered-modernize actual local browser capture](screenshots/technology-standards/filtered-modernize.png)

