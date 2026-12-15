---
name: Resume Builder
description: A local-first document workbench for turning parsed resumes into exportable documents.
colors:
  primary: "#1d5fd8"
  primary-deep: "#1747a8"
  accent: "#0f766e"
  accent-ink: "#0b5852"
  accent-soft: "#e9f5f3"
  neutral-bg: "#f8fafc"
  neutral-surface: "#ffffff"
  neutral-subtle: "#f8fafc"
  border: "#e3e9f1"
  border-strong: "#cdd7e4"
  ink: "#17243a"
  ink-soft: "#3d4d64"
  muted: "#5b697c"
  warn: "#945700"
  warn-soft: "#fff6e7"
  danger: "#b42318"
  danger-soft: "#fef3f2"
typography:
  display:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.7rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.94rem"
    fontWeight: 700
    lineHeight: 1.4
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.83rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.7rem"
    fontWeight: 600
    lineHeight: 1.4
rounded:
  sm: "5px"
  control: "7px"
  md: "8px"
  lg: "12px"
  paper: "4px"
spacing:
  sm: "8px"
  md: "12px"
  lg: "18px"
  xl: "22px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.neutral-surface}"
    rounded: "{rounded.md}"
    padding: "0.55rem 0.9rem"
  button-secondary:
    backgroundColor: "{colors.neutral-surface}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
    padding: "0.55rem 0.9rem"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
    padding: "0.55rem 0.9rem"
  input:
    backgroundColor: "{colors.neutral-surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "8px 10px"
  editor-pane:
    backgroundColor: "{colors.neutral-surface}"
    rounded: "{rounded.lg}"
    padding: "18px"
  review-dock:
    backgroundColor: "{colors.neutral-surface}"
    rounded: "{rounded.lg}"
    padding: "16px 18px"
  paper:
    backgroundColor: "{colors.neutral-surface}"
    rounded: "{rounded.paper}"
    padding: "50px 56px 56px"
---

# Design System: Resume Builder

## Overview

**Creative North Star: "The Calm Document Workbench."** The builder is a quiet place to finish a document, not a dashboard. Cool neutral surfaces hold a precise editor rail and a single white sheet of paper. Blue marks actions and focus; teal marks review and document structure. Nothing competes with the resume itself.

The parser page keeps its own established visual language. Builder tokens are scoped to `.builder-shell` and `.paper`, so a change here never restyles parsing, legal pages, or the shared header.

**Key Characteristics:**

- Two-pane workbench: editor rail on the left, review strip above a centered paper preview on the right.
- Genuine hierarchy: large document title, small functional labels, generous space above section headings.
- Warm-free, gradient-free, cool neutral palette with one blue action color and one teal document accent.
- Print is the same paper with all chrome removed.

## Colors

Neutral grounds carry the page; color is reserved for action, focus, status, and document structure.

### Primary

- **Action Blue** (#1d5fd8): Primary print action, focus rings, add buttons, quiet-action hover.
- **Deep Blue** (#1747a8): Primary button hover and quiet text links.

### Secondary

- **Teal** (#0f766e): Review score, section rules in the paper, document title, section index chips.
- **Teal Ink** (#0b5852): Teal text on the soft teal background.
- **Soft Teal** (#e9f5f3): Score metric and section index background.

### Neutral

- **Canvas** (#f8fafc): Page background and subtle panels.
- **Surface** (#ffffff): Editor, review dock, and paper.
- **Border** (#e3e9f1) / **Border Strong** (#cdd7e4): Panel outlines and control strokes.
- **Ink** (#17243a) / **Ink Soft** (#3d4d64) / **Muted** (#5b697c): Text hierarchy; muted still meets AA on light surfaces.

### Status

- **Warn** (#945700) on **Warn Soft** (#fff6e7): notices and issues needing action.
- **Danger** (#b42318) on **Danger Soft** (#fef3f2): remove hover and flash highlight.

**The Reserved Accent Rule.** Blue is only for doing or focusing. Teal is only for structure or assessment. Neither is decoration.

## Typography

System UI faces keep the workbench fast and familiar. The paper uses the same family at a larger, tighter display size so what you edit is what you print.

### Hierarchy

- **Display** (700, 1.7rem, -0.025em): Builder page title.
- **Title** (700, 0.94rem): Editor and review dock headings.
- **Body** (400, 0.83rem, 1.55 line-height): Controls, review rows, paper content at 13.5px.
- **Label** (600, 0.7rem): Field captions and metric labels; never below 11px for functional text.
- **Paper Name** (700, 30px, -0.025em): The document's own display voice.
- **Paper Section** (700, 10.5px, 0.14em tracking, uppercase): Section rules; teal, not gray.

## Layout

The main container follows the shared 1200px shell. Above 1120px the workspace is `minmax(340px, 400px)` for the editor and `minmax(0, 1fr)` for the preview, with a 22px gap. The editor pane sticks 16px from the top and scrolls internally; the paper is capped at 816px and centered. Below 1120px the panes stack and the editor becomes a normal scrolling section. Below 640px the editor fields become single-column and the paper uses 24px side padding.

Spacing rhythm: 8px between tight controls, 12px inside entry cards, 18px between major blocks, 22px between panes. More space precedes a heading than follows it.

## Elevation & Depth

Depth is structural and restrained. Panels have a small offset contact shadow; the paper has a deeper offset shadow so it reads as a sheet lifted off the desk. Zero-offset colored halos are not used as decoration.

**Shadow Vocabulary:**

- Panel: `0 1px 2px rgba(16, 24, 40, 0.04), 0 8px 24px rgba(16, 24, 40, 0.05)`
- Paper: `0 1px 2px rgba(16, 24, 40, 0.06), 0 12px 32px rgba(16, 24, 40, 0.09)`

## Shapes

Panels use 12px corners, controls 7px, buttons and chips 8px, entry cards 9px, and the paper a subtle 4px. Borders are 1px; section rules in the paper are 1px teal-tinted, with a heavier 2px ink rule under the document header. No gradients, no glass, no pill-shaped containers.

## Components

**Buttons.** Three weights share the same 0.55rem/0.9rem padding and 8px radius. Primary is blue with white text; secondary is white with a strong border; quiet is transparent until hover or focus-within. All use a 3px blue focus ring.

**Editor sections.** Numbered chips ("01", "02"...) and uppercase headings group fields. Entry cards show a two-digit index, a derived title, and a quiet Remove action; dashed full-width add buttons close each section. Skills are a first-class section with add/remove support.

**Review dock.** A compact card holding the optional job-description field and a metric row: score, keyword match, missing keywords, and items to fix. Issues appear as small tagged rows. The panel is `aria-live="polite"` and never becomes a dashboard.

**Paper.** A white sheet with a strong header rule, teal section rules, right-aligned entry metadata, tabular dates, and teal bullet markers. Highlighted entries get a soft red wash and inset rule instead of a harsh outline.

## Do's and Don'ts

- Do keep all builder tokens scoped so the parser page stays untouched.
- Do keep functional text at 11px or above and body text at 12px or above.
- Do keep secondary text tinted from the surface hue, never neutral gray on a colored surface.
- Do preserve the plain-text document data flow: the preview is presentation only.
- Don't add kicker or eyebrow labels above headings.
- Don't add gradients, glass effects, or pill-shaped containers.
- Don't rely on shadows with zero offset or colored halos for depth.
- Don't let review chrome appear in print; the paper is the only printed surface.
