# Keep hero text readability under a bounded CI guard

Historical palette checkpoint: the supplied-reference redesign extends this model
with solid control backgrounds and a non-overlap check for its decorative photo.
See [current design](navy-gold-reference.md); numbers below describe the recorded
pre-redesign revision.

Rendered inspection found the existing headline is already white. Its computed
palette contrast is at least 9.157:1 against the authored gradient bounds; the
suspected dark inherited headline was not an application defect. The stylesheet
remains unchanged in the final diff.

The new browser guard checks five text styles at six normal dashboard widths:
the headline, its accent line, eyebrow, description and secondary link. It reads
computed colors, font size and weight from installed Chrome. The authored radial
layer fades from a lighter opaque color to transparent over an opaque darker
base. All component values remain between those bounds. For the supported lighter
opaque text, the brighter background endpoint gives the lower contrast ratio.

The [W3C contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
uses 4.5:1 for ordinary text and 3:1 for large text. The guard compares unrounded
values; displayed evidence may round for readability. It checks authored colors,
not screenshot antialiasing. This does not establish WCAG conformance.

The model is intentionally narrow. Unsupported text opacity, filters, text
backgrounds and unmodelled hero background layers fail these checks. The
blueprint caption is excluded because its decorative grid is outside this model.
The CTA, other dashboard sections, focus contrast, forced colors and user color
preferences need separate assessment. This is not a general gradient/image
contrast scanner or complete rendering/compositing analysis.

## Verify the verifier

In an isolated generated page, controlled DOM mutations introduce dark headline
text, translucent headline text and an unmodelled background. Each must be
rejected. Original inline attributes are restored in finally blocks; an exact
resample must match the original measurement before the rest of the suite runs.
These are injected verifier tests, not reproduced application defects.

At implementation `ccdae8174090c5ad7671bc1df892e690a626ee13`,
[hosted run 52689730337](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52689730337)
passed 626 browser checks: 610 existing plus 16 new assertions, including four
negative/restoration checks. Thirty text samples passed across six widths.
Local validation passed 392 unit tests and 21 focused tests; page-error and
owned-server cleanup checks passed. The application tree matches PR #44.

The [source-bound receipt](../../evidence/hero-palette-guard-20261230.json) records
baseline and final acceptance, sample ratios and negative-check scope. Existing
layout, keyboard, review and persistence checks remain in the same workflow.
No new application endpoint, dependency, telemetry or storage is introduced.

This adds CI coverage rather than changing the visual design. Existing genuine
screenshots remain indexed; no new screenshot is claimed for an unchanged UI.
Screen-reader, actual zoom, device and independent manual acceptance stay pending.
PR #44 remains a prerequisite; nothing is merged or deployed by this milestone.
