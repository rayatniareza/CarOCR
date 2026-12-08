# Prepared normalized-card rectangle editor

`rectangular-roi.html` / `rectangular-roi.js` provide a simplified companion to
`annotate-card.html`, reusing its normalized-image pixel-edge coordinate mapping.
The existing legacy editor and its prior work are preserved.

## Acceptance criteria / browser regression protocol

Before delivery, use a separate **synthetic** session with the same image
dimensions and code; never place regression-test coordinates on the owner's card.

- Image auto-loads with matching PNG SHA-256 and canonical dimensions.
- Left-button drag continuously draws in all four directions. No right-button
  drawing, zero-size rectangles, polygons or rotatable geometry.
- Click selects; interior drag moves; four corners and four edge handles resize.
  Bounds and independent width/height changes are preserved.
- Redraw, deletion, absent status, undo/redo and automatic next-undefined selection.
- Zoom, panning, display scaling and resized viewport do not alter pixel coordinates.
- Crop canvas is the exact integer-pixel source crop. Reading rotation is separate.
- JSON save/reimport retains fields, identity, normalization, geometry and reading
  orientation; bad source identity/bounds are rejected.
- Save persists to the private session folder, also downloads JSON, and reopening
  restores the latest saved annotation. No recognized field values are accepted.
- No off-origin network resources, telemetry, fonts, model downloads or services.
- Open the real session last, with all fields still undefined and owner approval
  pending. The owner approves the reference, not the normalization algorithm.

## Local service

The standard-library `serve-annotation-session.py` accepts a prepared private
session folder. Bind is fixed to 127.0.0.1. A private random URL token protects
reference reads; save requires that token in a header plus a same-origin request.
Host validation, no CORS, restrictive CSP, no directory browsing and no payload
logging limit accidental disclosure.
`--open-browser` also reopens an already-running matching session rather than
trying to bind the same port twice.

Only exact allowlisted files are served. Immutable annotation versions are saved
under `SESSION/annotations/annotation-<UTC>-<random>.json`. Corresponding
`*-template-draft.json` files omit source filenames, hashes and source transforms.
They remain explicitly **not operationally approved**. Browser downloads are an
additional copy, not the authoritative save location.

Coordinates are integer `{x,y,width,height}` in actual normalized image pixels.
They are not CSS coordinates or fractions of the browser viewport.
The editor never modifies the reference image and has no OCR or runtime pipeline
integration. Reading orientation is a separate per-field CCW value.

Keep session manifests, source provenance, real reference PNGs and annotations
outside Git. A prepared session can run entirely from its copied private files.
