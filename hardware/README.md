# hardware/ — ASIF | HANDHELD V1 (Rev C)

| Path | Contents |
|---|---|
| [`kicad/`](kicad/) | Support files for the KiCad project (draft BOM, pin maps, guides, ERC/DRC reports, schematic PDF). **The KiCad 10 project itself is at the repository root — open `Handheld_V1.kicad_pro`.** Keep the root project files together. |
| [`bom/`](bom/) | BOM gap analysis (`BOM_gaps.md`) — missing orderable line items. Authoritative draft BOM: `kicad/BOM_draft.csv`. |
| [`verification/`](verification/) | Measurement template + pre-fabrication review checklist. ERC/DRC reports: `kicad/erc.txt`, `kicad/drc.txt`. |
| [`power/`](power/) | Power-system requirements for the external protected manager (blocker H1). |
| [`schematics/`](schematics/) | Pointer to schematic PDF + routed review SVGs (kept inside the KiCad release). |
| [`gerbers/`](gerbers/) | **Intentionally empty — do not fabricate.** Generated only after Phase 8 sign-off. |
| [`assembly/`](assembly/) | Placeholder for pick-and-place/assembly docs (Phase 8). |

**Status:** routed engineering preview — *do not fabricate or power.* See [`docs/PROJECT_STATUS_REPORT.md`](../docs/PROJECT_STATUS_REPORT.md).
