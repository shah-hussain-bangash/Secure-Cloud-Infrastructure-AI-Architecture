# Accessibility baseline and focus refinement

19 December 2026 � Source baseline `42603146b5342a7bcb30d31a04bd39e050aa0c8c`.

The shared focus ring was too light against several light surfaces in the custom local screening. It now uses dark teal on light surfaces and light cyan in the dark sidebar, retaining a three-pixel outline and three-pixel offset. The dashboard adds an **Accessibility review** area with seven explicitly pending human review tasks. No acceptance controls or independent sign-off are fabricated.

## Executed checks

The custom rendered-DOM probe passed **13/13 categories in each of four CSS frames: 52/52 category results**. The existing Windows Python regression passed **239/239**, with no added unit-test count. The categories cover loaded fixture data, language, main/h1 structure, unique IDs, field/action names, reference integrity, table header scope, image-alt presence, tabindex, supported text contrast, sampled CSS focus outlines and document overflow.

| Width (CSS px) | Fields with names | Actions with names | Tables checked | Focus targets sampled | Supported text-color combinations |
|---:|---:|---:|---:|---:|---:|
| 1440 | 24 | 226 | 34 | 280 | 76 |
| 768 | 24 | 227 | 34 | 281 | 76 |
| 390 | 24 | 227 | 34 | 281 | 76 |
| 320 | 24 | 227 | 34 | 281 | 76 |

These are overlapping observations, not independent totals or compliance percentages. The extra compact-layout action is the navigation toggle. The fixture contains one pending generated case and draft, exposing dynamic review fields; all roadmap details are expanded. Bearer-only token entry and other unexercised states are outside this run.

[Before summary](../evidence/accessibility-baseline-summary.json) records 179 focus-outline screening failures per frame, many sharing the same CSS color. [Final detailed records](../evidence/accessibility-ui/results.json) record no failures in the supported samples. The source change addresses the shared color rule rather than treating repeated elements as separate defects. A first intermediate dark-teal-only attempt was insufficient on the dark sidebar; the surface-specific sidebar rule resolved that finding.

## What the probe can and cannot assess

Text contrast uses computed foreground color, the nearest supported opaque background and the standard relative-luminance ratio. Its reference calculations check black/white = 21 and identical colors = 1. Thresholds are 4.5 for normal text and 3 for large text. CSS outline sampling verifies programmatic focus, at least two pixels of outline width and a 3:1 screening threshold against a supported parent background. Parent background is an approximation of the adjacent outline surface, not pixel-level rendering analysis.

Two text elements and one focus target per frame have complex backgrounds requiring manual contrast review. No img elements exist in this fixture, so image-alt presence is not applicable; CSS background imagery is not covered by that check. Disabled controls are excluded from contrast/focus sampling. Labels use a deliberately bounded DOM-name heuristic, not the complete accessible-name algorithm. Table-header presence/scope does not verify every cell relationship. Offscreen outlines, clipping, occlusion, actual key traversal and screen-reader interpretation require human review.

The seven pending areas are keyboard workflow, screen readers, focus visibility/occlusion, complex backgrounds and states, zoom/reflow, physical devices, and independent acceptance. Passing this baseline does **not** establish WCAG conformance, a professional accessibility audit or production acceptance.

## Reproduce

```powershell
python scripts/verify_roadmap_ui.py --accessibility
python -m unittest discover -s tests -q
```

The harness uses a disposable local database, temporary Chrome profile and the previously documented restricted-runtime flags. It calls no cloud, model or identity provider. The baseline probe initially compared outlines against element backgrounds; this was corrected to the parent surface before recording the published before-summary. Opacity/filter ancestry and unsupported backgrounds are explicitly excluded from color calculations. Python 3.14.8/local dependencies were used; pinned Python 3.12 replay remains pending, and Starlette emitted the existing TestClient deprecation warning.

Primary design references: [W3C text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [W3C control labels](https://www.w3.org/WAI/tutorials/forms/labels/) and [W3C focus visibility](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html).

