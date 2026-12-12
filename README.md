# AI Closet

AI Closet is a browser dress-up room and walkable miniature town. The dresser loads the Blender avatar and fits the catalog wardrobe to its skeleton. A procedural figure keeps the closet playable if the avatar cannot load. The app runs locally in your browser and remembers your outfit on that device.

## Run locally

```sh
npm install
npm run dev
```

Drag the closet avatar to rotate it. Choose clothes by category, then use **Go outside**. Walk with WASD or the arrow keys and drag to orbit the camera. On touchscreens, walk with the left joystick and drag the scene to look around.

## Verify

```sh
npm test
npx playwright install chromium
npm run test:e2e
npm run build
```

Set `AI_CLOSET_URL` to test an existing deployment. Set `AI_CLOSET_SHOTS` to a writable directory to save the closet and city screenshots for both viewports.

## Wardrobe catalog

`src/catalog.js` describes each style, color and slot. The avatar comes from `assets/models/person/person.glb`. The dresser uses the avatar's shoulder, arm, pelvis and leg joints to bind catalog meshes generated in `src/wardrobe.js`. Jeans, trousers, joggers and leather sneakers reuse fitted parts of the source model. The watch and bracelet stay on the avatar. The same skeleton drives the walk in town.

The build bundles the GLB as a URL and leaves the Blender source out of the site. Review captures are in [docs/screenshots](docs/screenshots).

`npm run build` writes the static site to `dist/`. It can be uploaded to a static host without a Git connection.
