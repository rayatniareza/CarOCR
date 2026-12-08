# Refinement protocol and pre-run failure analysis

The owner approved the 1600×1000 search window `(90,250,410,340)` and the
prior four `wire` and three `qr` source results. Freeze those seven by source
hash. Neither other-source labels nor feature recognizability are inferred.

Pre-refinement investigation (existing crop review, candidate geometry and
previous detector measurements; image-quality descriptions are diagnostic):

| Source | Why the previous experiment abstained |
|---|---|
| 001 | Upright orientation unresolved. Primary crop includes background instead of the feature; alternate crops produced chip-like lines/color. Strong fitted lines do not prove a card outline. |
| 004 | Same leading boundary has QR geometry and three finders at 0°, versus chip-like evidence in its 180° hypothesis. Upright orientation unresolved; the two crops inspect different physical patches. |
| 005 | QR geometry in one orientation, absent in the other. Top candidate's card occupies only 566 of 1000 canvas rows; strip-like normalization and unresolved upright orientation prevent a family proposal. |
| 006 | Primary candidate largely magnifies a patterned square rather than the whole card (6% source-area boundary); warm texture produces spurious chip geometry. Alternate boundaries and orientations disagree, including a dual positive. |
| 010 | Upright rear candidate with strong boundary evidence, but the pale/washed-out feature has neither QR geometry nor an eligible previous chip contour. Low contrast is observable; glare versus exposure or blur is unresolved. |
| 012 | Chip-like panel/geometry appears in one orientation, absent in the opposite; rear side and orientation are both unestablished. Short canvas footprint adds geometry doubt. |
| 015 | QR and chip evidence overlap in the leading region. Weak support on one leading outer edge (0.23), unresolved rear/orientation and a bright patch make chip versus matrix evidence unreliable. |

Before delivery: run all candidates with individually attributable image
representations, report raw evidence gains separately from safe source coverage,
test and verify the seven frozen labels, and leave the no-candidate failure
distinct. Never use majority votes. Keep the existing side/upright gate for
new automatic proposals. Require raw plus a second representation agreeing
on the leading candidate and reject opposing evidence in upright candidates.
Regression labels remain pinned even if experimental variants disagree; show
the unpinned results separately. Different representations of the same pixels
are stability checks, not independent votes.

Chip controls isolate HSV, LAB, union, connected-region versus contour
proposals, and contact-pad gating. Experimental white balance, illumination,
CLAHE and reflection masking are diagnostic copies; original RGB is retained.
QR controls isolate grayscale, CLAHE, adaptive and Otsu thresholding, scaling,
sharpening, finder triples and OpenCV geometry; no payload APIs are called.
Include a synthetic UI test before opening the real read-only review.
