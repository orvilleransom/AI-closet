# AI Closet person asset

A stylized Blender 4.2.5 avatar fitted to the supplied December 8 walk-around. The standing model is about 1.79 m high, an assumed display scale since the photos contain no calibrated height measurement. Blender uses metres and Z-up. The GLB is Y-up, faces +Z, and has its origin at floor level between the feet.

| File | Use |
| --- | --- |
| `person.blend` | Editable armature, body, clothes, accessories, and neutral studio |
| `person.glb` | Three.js asset with the 52-joint skeleton and skinned wardrobe |
| `renders/comparison.jpg` | Front, three-quarter, side and back with subject crops from corresponding photos |
| `renders/hands.jpg` | Dorsum, palm, side, four finger poses and relaxed reference crops |
| `renders/turntable.mp4` | Continuous neutral-light rotation |
| `build_person.py` | Rebuilds the Blender scene, GLB and four stills without needing the photographs |

Load the GLB with Three.js `GLTFLoader`. Mesh nodes expose `userData.wardrobe_slot` with values `body`, `head`, `sweater`, `pants`, `shoes`, `bracelet`, and `watch`. Three.js can add material primitives beneath a named node, so toggle the slot node's visibility to hide the whole garment. Replacement meshes should use the same bind pose and joint names. The current rig supports simple body posing and garment swaps. New cuts and more extreme poses need their own fit checks. Each hand has five three-segment digit chains and a thumb metacarpal control. There is no facial rig.

## Reference coverage

All 42 primary images from the upload batch, IMG_2722 through IMG_2763, were converted with pillow-heif and reviewed in a contact sheet. The full contact sheet and source files were kept in the working reference folder. Only the subject crops needed for the comparison are published here.

| Photos | Coverage |
| --- | --- |
| 2722–2724 | Straight-on or close to it. The face is visible and 2722 gives the clearest head-to-shoes silhouette. 2724 is useful for the upper fit and face with partial shoes. |
| 2725–2733 | Progressively more oblique front/three-quarter views, with the face and hair visible. Most stop above the shoes. 2730 shows the fringe, brow, crewneck and sleeve drape. |
| 2734–2738 | Profile through rear three-quarter. The nose, jaw and hair profile are clearest in 2734–2736. The head becomes cropped or turned away toward 2738. |
| 2739–2743 | Back and rear three-quarter views of the sweatshirt. The face and feet are outside the frame. |
| 2744–2749 | Side to front detail of the lower torso, right wrist and trousers. 2748–2749 show the sneakers, and 2745 and 2748 show the bracelet and watch band in close-up. |
| 2750–2755 | Lower front through three-quarter and side. 2750–2754 cover trousers, stance and shoes. The side detail in 2755 clips the nearer shoe. |
| 2756–2757 | Rear lower body and heels, with one or both shoes partly clipped. |
| 2758–2760 | Upper back through rear three-quarter, useful for the nape and hairstyle. The face is turned away. |
| 2761–2763 | Rear/side wrist and sleeve detail, plus a motion-blurred shoe frame. |

CPU COLMAP registered 29 of 42 views and triangulated 4,117 sparse points. Reprojecting the points showed useful landmarks on the face, hands and shoes and extensive room coverage. The black torso and trousers had too few consistent points to reconstruct their surfaces. The body and outfit were therefore hand fitted to the front and side silhouettes. The HEIC primary images were used for that comparison, with no claim of a calibrated depth reconstruction.

## Claude review revision

The watch is on the left wrist and the chain on the right as requested in review. The revised silhouette uses a relaxed A-pose, a fitted raglan cut, wider palms with defined fingers, and a roughly 24.5 cm head from crown to chin. The garment includes collar and cuff ribs, diagonal raglan stitching, a sleeve patch pocket, and recessed trouser pocket mouths. The shoes have distinct cupsoles, panels, heel tabs, laces, and eyelets. Blender uses subtle skin subsurface scattering and procedural micro-roughness. The GLB carries the skin and cloth vertex tints and its own exportable PBR parameters.

### Comparison cameras

The front, three-quarter, and profile references report 24 mm equivalent in EXIF. The Blender camera uses the corresponding diagonal field of view for the 4:3 source frame, with a 24.96 mm lens on a 36 mm horizontal sensor. For IMG_2722, IMG_2730, IMG_2734, IMG_2753, and IMG_2755, I estimated relative camera positions from the registered COLMAP poses, scaled the reconstruction against the front framing, and kept the same lens for the comparison. The three-quarter upper and side upper yaws are approximately 45° and 83°. The back frames did not register in the same COLMAP model, so the rear pose was matched by eye. Camera roll, the subject's stance and lighting remain approximate.

### Review rubric and scores

Claude's independent review put the original delivery at about **55/100**. The first column below is my allocation of that baseline across the rubric. The revision scores are self-assessments.

| Criterion | Max | Reviewed baseline | R1 | R2 | R3 | R4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Proportions and silhouette | 24 | 16 | 16 | 17 | 17 | 17 |
| Outfit cut, color and fit | 22 | 10 | 11 | 15 | 15 | 15 |
| Shoes, watch and bracelet | 14 | 6 | 7 | 9 | 10 | 10 |
| Head fidelity in the available views | 18 | 6 | 8 | 9 | 9 | 11 |
| Topology, rig and Three.js validity | 14 | 12 | 9 | 12 | 13 | 13 |
| Overall likeness | 8 | 5 | 5 | 6 | 6 | 6 |
| **Total** | **100** | **55** | **56** | **68** | **70** | **72** |

R1 refit the head, torso, sleeves, hands, shoes, and accessories, but introduced upper sleeve and shoulder clipping. R2 fixed that clipping and the hand/hip fit and calibrated the comparison views. R3 refined the jaw and eye contours, stubble, brows, lips, and laces, and repeated the clearance and browser checks. I lowered the early R3 estimate after inspecting its face crops. R4 used triangulated facial landmarks from ten registered front and oblique photos to extend the eye-to-mouth and eye-to-chin distances, narrow the jaw corners, and place the nose and lids. The landmarks guided a hand sculpt rather than generating a scan.

The face is still visibly stylized beside the photos. The model simplifies curl direction, eye and lid shape, asymmetry, and stubble. The hands, fabric folds, and shoe wear still read as simplified geometry. The height is an assumption, and the armature has no finger or facial articulation. A measured height and level full-body rear view would help lock scale and camera matching. The existing face views support further sculpt refinement.

## Checks

Run Blender in background with `PERSON_OUTPUT` pointing to an empty output directory and `--python-exit-code 1 -P assets/models/person/build_person.py`. To run `validate.mjs`, use a temporary directory with `three` and `gltf-validator` installed, copy the script there and pass the GLB path as its first argument. Open the saved blend in background with `--python-exit-code 1 -P assets/models/person/check_clearance.py` to rerun the rest-pose clearance checks at the knees and under the sweatshirt.

The revised export has 49,526 triangles. Khronos validation reported zero errors and zero warnings. Chromium rendered all 25 skinned primitives in both the rest and the original bent-arm/raised-leg pose. The Blender clearance check found zero exposed skin rays in the sampled knee and sweatshirt regions.

## Hands-first review

The wrist-to-middle chain is 18.9 cm, the palm is 9.6 cm wide, and the middle finger is 8.2 cm long. The five digits connect to a closed skin surface. Nails, knuckle shape, thenar and palm pads, and packed tangent-space skin creases are visible in close-up. Each hand uses 2,559 triangles. The pose sheet distinguishes the relaxed reference photographs from rig-only fist, curl, spread and pointing tests. The watch stays on the left and the gold chain on the right as requested for the avatar.

The hair now has sculpted loose locks and an embedded strand normal map. The head is larger and warmer, with adjusted brows, lids, lips, nose and jaw shading. I shortened and broadened the neck near the collar and flattened the trouser seat around the pocket openings.

| Criterion | Max | Reviewed baseline | First hands | Refined hands | Final |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hands and reference likeness | 30 | 13 | 18 | 21 | 23 |
| Face and hair | 23 | 14 | 14 | 14 | 15 |
| Neck and collar fit | 7 | 3 | 3 | 5 | 5 |
| Sweatshirt and trousers | 16 | 13 | 13 | 13 | 13 |
| Shoes and wristwear | 9 | 8 | 8 | 8 | 8 |
| Rig, posing and GLB | 15 | 14 | 12 | 12 | 14 |
| **Total** | **100** | **65** | **68** | **73** | **78** |

The baseline is my allocation of Claude's independent overall estimate of 65. The hand silhouettes, pose changes and wristwear hold up in the close-up. The skin and nails are still smoother than the photos, and the face and curls are a stylized approximation. The source photos provide relaxed views rather than closed-fist or spread views.

The latest model has 49,194 triangles, 52 joints and zero glTF validator errors or warnings. Browser and Node checks cover both finger rigs, wrist rotation, and the original raised-leg and bent-arm Three.js pose. The posed trouser shell test found no intersecting sampled hand vertices. To reproduce the hand close-ups, open the final blend with `PERSON_HAND_OUTPUT` set and run `--python-exit-code 1 -P assets/models/person/render_hands.py`.
