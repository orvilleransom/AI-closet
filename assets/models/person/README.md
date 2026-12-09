# AI Closet person asset

A stylized Blender 4.2.5 avatar fitted to the supplied December 8 walk-around. The standing model is about 1.79 m high, an assumed display scale since the photos contain no calibrated height measurement. Blender uses metres and Z-up. The GLB is Y-up, faces +Z, and has its origin at floor level between the feet.

| File | Use |
| --- | --- |
| `person.blend` | Editable armature, body, clothes, accessories, and neutral studio |
| `person.glb` | Three.js asset with the 20-joint skeleton and skinned wardrobe |
| `renders/comparison.jpg` | Front, three-quarter, side and back with subject crops from corresponding photos |
| `renders/turntable.mp4` | Continuous neutral-light rotation |
| `build_person.py` | Rebuilds the Blender scene, GLB and four stills without needing the photographs |

Load the GLB with Three.js `GLTFLoader`. Mesh nodes expose `userData.wardrobe_slot` with values `body`, `head`, `sweater`, `pants`, `shoes`, `bracelet`, and `watch`. Three.js can add material primitives beneath a named node, so toggle the slot node's visibility to hide the whole garment. Replacement meshes should use the same bind pose and joint names. The current rig supports simple body posing and garment swaps. New cuts and more extreme poses need their own fit checks. There are no facial or finger bones.

## Reference coverage

All 42 primary images from the upload batch, IMG_2722 through IMG_2763, were converted with pillow-heif and reviewed in a contact sheet. The full contact sheet and source files were kept in the working reference folder. Only the subject crops needed for the comparison are published here.

| Photos | Coverage |
| --- | --- |
| 2722–2724 | Straight-on or close to it. The face is visible and 2722 gives the clearest head-to-shoes silhouette. 2724 is useful for the upper fit and face with partial shoes. |
| 2725–2733 | Progressively more oblique front/three-quarter views, with the face and hair visible. Most stop above the shoes. 2730 shows the fringe, brow, crewneck and sleeve drape. |
| 2734–2738 | Profile through rear three-quarter. The nose, jaw and hair profile are clearest in 2734–2736. The head becomes cropped or turned away toward 2738. |
| 2739–2743 | Back and rear three-quarter views of the sweatshirt. The face and feet are outside the frame. |
| 2744–2749 | Side to front detail of the lower torso, right wrist and trousers. 2748–2749 show the sneakers, and 2745 and 2748 confirm the watch and bracelet share the right wrist. |
| 2750–2755 | Lower front through three-quarter and side. 2750–2754 cover trousers, stance and shoes. The side detail in 2755 clips the nearer shoe. |
| 2756–2757 | Rear lower body and heels, with one or both shoes partly clipped. |
| 2758–2760 | Upper back through rear three-quarter, useful for the nape and hairstyle. The face is turned away. |
| 2761–2763 | Rear/side wrist and sleeve detail, plus a motion-blurred shoe frame. |

CPU COLMAP registered 29 of 42 views and triangulated 4,117 sparse points. Reprojecting the points showed useful landmarks on the face, hands and shoes and extensive room coverage. The black torso and trousers had too few consistent points to reconstruct their surfaces. The body and outfit were therefore hand fitted to the front and side silhouettes. The HEIC primary images were used for that comparison, with no claim of a calibrated depth reconstruction.

## Review rubric and rounds

Full points require the silhouette, fit and visible features to hold up in all four views. Technical full points require a valid Three.js asset, reproducible render, checked skinning across articulated poses, and clean deformation topology. Half credit represents a recognizable approximation with obvious discrepancies.

| Criterion | Max | R1 | R2 | R3 | R4 | R5 | R6 | R7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Proportions and silhouette | 24 | 17 | 17 | 18 | 19 | 19 | 19 | 19 |
| Outfit cut, color and fit | 22 | 12 | 14 | 16 | 17 | 17 | 17 | 18 |
| Shoes, watch and bracelet | 14 | 6 | 9 | 11 | 11 | 11 | 11 | 11 |
| Head fidelity in the available views | 18 | 3 | 10 | 12 | 12 | 12 | 12 | 12 |
| Topology, rig and Three.js validity | 14 | 8 | 9 | 11 | 11 | 13 | 13 | 13 |
| Overall likeness | 8 | 4 | 5 | 6 | 6 | 6 | 6 | 6 |
| **Total** | **100** | **50** | **64** | **74** | **76** | **78** | **78** | **79** |

R1 set the body, garment envelopes and rig. R2 used the face views, corrected accessory placement and removed visible skin clipping in the neutral pose. R3 refined the hair, fabric tone and sneaker soles and removed glTF warnings. R4 improved shoulder slope, crewneck and localized cloth folds. R5 repaired the shared body and trouser deformation and laid pocket stitching against the garment. R6 reduced knee clipping. R7 cleared it in the front and back raster ray checks and in the turntable.

This is a usable stylized likeness at 79/100. The head still simplifies the eye sockets, mouth, stubble and individual curl shapes. The clothing reconstructs the silhouette and major gathers and simplifies lived-in fold detail. The sneakers approximate stitching and cupsole construction. Forearm and knee bending use a simple rig with no corrective shapes.

For the next likeness pass, the highest-value additional photos would be:

- Full-height front, both profiles and back in the same relaxed stance, shot level at mid-torso with a longer focal length. Include measured standing height or a ruler in the same plane.
- Eye-level close-ups of a neutral front, both three-quarter angles, both profiles and the back of the head under even light. These would resolve the jaw and nose projection, fringe thickness and nape.
- Close-ups of each shoe from overhead, outer side and heel, plus the watch face, strap clasp and bracelet links. For fabric, add front and back photos under diffuse daylight to separate true colors and seam details from indoor lighting.

## Checks

Run Blender in background with `PERSON_OUTPUT` pointing to an empty output directory and `--python-exit-code 1 -P assets/models/person/build_person.py`. To run `validate.mjs`, use a temporary directory with `three` and `gltf-validator` installed, copy the script there and pass the path to the GLB as its first argument. It checks format, triangle budget, skin weights, wardrobe slots, metre-scale bounds and sleeve response to a joint rotation. Open the saved blend in background with `--python-exit-code 1 -P assets/models/person/check_clearance.py` to rerun the neutral knee clearance check.

The final GLB has 47,954 triangles. Khronos validation reported zero errors and zero warnings. Chromium rendered 23 skinned primitives in both a rest and bent-arm/raised-leg pose. The back still and the browser pose were visually checked for earlier clipping. The Blender knee check found zero exposed skin rays in its sampled region.
