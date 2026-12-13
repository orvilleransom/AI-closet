# AI Closet repository instructions

Read this file before changing anything in this repository. Check for more-specific `AGENTS.md` files in the directory you will edit; narrower instructions add to this guide. Preserve the documented model and asset contracts in `assets/models/person/README.md`.

## Current project scope

This repository currently contains a Blender person asset and its supporting Python scripts, GLB export, validation scripts and review renders under `assets/models/person/`. It does not currently contain a website/app, `package.json`, a root build script, or configured CI. Do not invent or assume an application, deployment target, test command, asset pipeline or runtime dependency that is not present in the repository.

Before extending the project, state whether the task concerns the Blender source, the exported GLB, a render/evidence artifact, or a future application integration. Keep changes within that scope.

## Model source and output contract

- Read `assets/models/person/README.md` before modifying the model or its exports. It records axis conventions, scale assumptions, wardrobe slots, rig expectations, validation commands and known limitations.
- `assets/models/person/person.blend` is the editable Blender scene; `assets/models/person/person.glb` is the exported runtime asset. Keep them in sync when a model change affects the exported geometry, rig, materials or animation data.
- `build_person.py` and its imported modules are source for the generated scene. Do not edit generated GLB/render files by hand as a substitute for changing the source.
- Preserve the GLB's Y-up orientation, +Z facing direction, floor-level origin, skeleton/joint naming, skinned wardrobe, and the `userData.wardrobe_slot` contract documented in the README. Coordinate any intentional contract change with consumers before changing it.
- Do not silently remove, rename or re-parent armature bones, mesh nodes, wardrobe slots or material properties that downstream viewers may rely on.
- New poses, garment variations, rig features or geometry edits need fit/clearance validation, not just a successful export.

## Rebuild and validation

Use the Blender version specified by the asset README (currently Blender 4.2.5). Do not substitute an arbitrary Blender version when comparing production output.

- Rebuild into a fresh, empty temporary directory using `PERSON_OUTPUT`. Do not point a first validation build at the tracked asset directory; that risks overwriting the current known-good GLB and renders before comparison.
- Follow the README for the background Blender build command and the separate GLB validation setup for `validate.mjs`.
- Run the clearance check from the saved blend using `check_clearance.py` when changing the fit, rig, hands, sleeves, trousers or other intersecting geometry.
- Validate the generated GLB with the Khronos glTF validator and inspect it in a real browser/Three.js viewer. Check actual rendering, materials, all skinned mesh primitives, rig behavior and relevant poses. A script exiting successfully is not by itself proof that the model looks right.
- Compare output renders against the existing review set when changing silhouette, proportions, wardrobe or pose. Include new evidence only when it genuinely demonstrates the change.
- Preserve the previous known-good source and outputs until the replacement has passed all applicable checks. Never commit an empty, partial, stale or corrupted `.blend` or `.glb`.
- If Blender, a browser, validator dependencies or reference evidence cannot be run, report the exact missing capability and keep the work unverified rather than guessing.

## File hygiene and privacy

- Keep source scripts readable and deterministic where possible. Record any random seeds or nondeterministic build inputs that affect the output.
- Use temporary output folders for previews and validation. Commit only deliberate, reviewed deliverables; do not commit caches, temp exports, crash files or unrelated renders.
- Do not add raw personal reference photos, private source uploads, contact details or identifying metadata. Use only reference material that the project owner has explicitly approved for repository storage.
- Do not embed credentials, access tokens or private file URLs in scripts, Blender files, GLB metadata or documentation.
- Avoid adding dependencies or a full app framework until a concrete consumer requires them. If a new app is introduced, document its runtime, build/test commands and deployment contract in the same PR.

## Shared-repository coordination

Several agents and collaborators may contribute. Keep one clear owner for each model or asset change.

1. Before editing, inspect the current branch, latest commits, open PRs/issues and the asset README. State the change's scope and expected outputs in the issue/PR.
2. Use a separate branch per task, preferably `agent/<issue-number>-<short-slug>`; if there is no issue, use a unique `agent/<short-slug>-<initials-or-date>` name. Start from the latest `main`.
3. Do not assign simultaneous agents to the same Blender scene, export, script or render set. Split unrelated work by file/scope; serialize edits to `person.blend` and `person.glb`.
4. Treat model/source/export as one coordinated deliverable. If a contributor changes the source scene, do not let another contributor independently export the old or intermediate scene to the canonical GLB.
5. Before overwriting tracked outputs, fetch the newest source and compare against changes already merged. When using GitHub APIs, fetch the current blob SHA before each file update.
6. Keep commits small and task-focused. Never force-push, rewrite shared history, or delete another contributor's branch.
7. Open a focused PR with source and generated-output details, the exact Blender version/command, validation evidence, preview links where available, and all limitations. Keep it draft until evidence is ready.
8. Do not merge a model or asset change until a maintainer reviews the output evidence and all applicable checks pass. A successful script/build is not visual approval.
9. At handoff, post `READY:`, `BLOCKED:` or `QUESTION:` with the exact branch/commit, validation performed and the next required action.

## Definition of done

An asset change is complete only when the source and intended exports are coherent, all relevant geometry/rig/GLB/browser checks pass, the output has been inspected visually, repository writes are verified, and the PR records the exact commit and evidence. Do not claim a published/app-integrated result because a model file was committed.
