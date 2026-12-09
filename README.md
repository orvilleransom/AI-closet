# AI Closet

AI Closet is a browser dress-up room and walkable miniature town. The avatar and the starter wardrobe are procedural Three.js meshes. The app runs locally in your browser and remembers your outfit on that device.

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

`src/catalog.js` describes each style, color and slot. The dresser accepts a GLB URL in an item's `model` field and falls back to its procedural geometry if loading fails. A GLB should use meters, Y up and +Z forward, with its origin at the avatar's feet. The avatar is about 2.7 units tall. This first GLB hook mounts static geometry at the avatar root. Imported garments that need to bend along with the limbs will need skinning support. The bundled procedural garments already follow their corresponding limbs.

`npm run build` writes the static site to `dist/`. It can be uploaded to a static host without a Git connection.
