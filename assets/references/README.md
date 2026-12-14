# few-pdf2label — Art direction

This directory preserves the approved visual concept and reusable artwork for FewFewSoft. The concept sheet is a reconstruction of the original mockup, not an exact recovery of its obscured pixels. Individual mascot PNGs are extracted from that approved sheet without redrawing. The parcel icon is an earlier approved concept with a warmer outfit palette.

## Integration

- `assets/elfew-pointing.png`: application icon source (face-focused crop) and main PDF viewport background; center and scale proportionally. Keep the artwork independent of PDF zoom, pan, detection and export.
- `assets/elfew-winking.png`: decoration in the content-sized application header above the right panel; maximum proportional contain fit of visible artwork bounds, horizontally centered and bottom-aligned directly on the right panel; ignore transparent peripheral padding at render time.
- `assets/elfew-sleeping.png`: permanent Preview background; proportional centered contain fit, visible through the label during active panning at 90% label opacity.
- `icons/app-icon-master.png`: historical parcel icon, not used by the application.
- `concepts/`: preserve source artwork unchanged.
- `previews/readme-preview.png`: historical promotional mockup, not an actual screenshot. Replace with a final English preview after integration; omit the Haunted by FewFew and Toggle Few background promotional callouts. The in-app artwork is permanent; no toggle is provided.

Generated label pixels and exported PDFs must remain unaffected by the mascot; viewport compositing is presentation-only. Keep original author attribution and links in the project README. Original visual assets and concept artwork are licensed under CC BY 4.0 as described in [the asset license](LICENSE).
