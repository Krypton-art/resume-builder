---
version: 1
slug: "templates-builder-html"
primary_target: "templates/builder.html"
related_targets: []
---

## Scope

Surface: Resume Builder at `/builder` and its editor/preview components. Mode: Operate. Audience: privacy-conscious job seekers converting parsed resumes into exportable documents.

## Job

Edit imported or blank resume content, understand review feedback, and export a clean resume without creating an account.

## Proof

Local-first draft storage, deterministic review, print/PDF fidelity, and DOCX export are implemented and tested.

## Constraints

Preserve parser behavior and tests, no build step, no new runtime dependencies, no server-side resume persistence, and keep privacy claims truthful.

## Direction contract

**THESIS:** A calm document workbench: the editor is a precise instrument, the preview is a polished sheet of paper, and review feedback is a quiet sidebar rather than a dashboard. It refuses the generic admin-panel look of equal-weight cards and loud accents.

**OWN-WORLD:** Spacious light workspace, cool neutral surfaces, subtle blue/teal accent used only for focus and status, crisp 1px borders, restrained elevation, and a white paper preview with editorial typography.

**STORY:** The user lands, sees the current resume as a finished document, edits fields in a scannable left rail, reads score and issues in a compact review strip, and exports with obvious print/DOCX actions.

**FIRST VIEWPORT:** Full-height app shell. Left: compact header with New/Import/Backup actions and a grouped editor. Center/right: review strip above a centered paper preview. Primary action is Print / Save PDF at top right; DOCX secondary.

**FORM:** Operate workbench with a two-pane document editor and paper preview; ordered-list position 1 of 1. Seed: none (pinned) - "Modern clean (Recommended)" / "Spacious light workspace, clearer hierarchy, refined typography, subtle blue/teal accent, polished cards and paper preview."

**FINISH:** "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"

## Open decisions

Whether the parser landing page gets a second "Build from scratch" CTA remains deferred.
