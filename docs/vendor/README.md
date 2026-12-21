# Third-party files served from this site

These files are copies of third-party code and fonts. They are served from GitHub Pages together
with the app, so a visitor's browser makes **no requests to other servers** (no Google Fonts,
no CDN, no Google Storage). That keeps visitors' IP addresses away from third parties and means
no outside code can change under the app.

| Folder | What | Source | License |
|---|---|---|---|
| `mediapipe/` | MediaPipe Tasks Vision 0.10.14 (`vision_bundle.mjs` and the `wasm/` files) | `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/` | Apache-2.0 |
| `fonts/` | Outfit and Inter (`fonts.css` + `.woff2` files) | Google Fonts | SIL Open Font License 1.1 |
| `../models/hand_landmarker.task` | MediaPipe hand landmark model (float16, v1) | `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task` (MD5 `FTGEMOo4UWcP6ZFBFqnPrQ==`, identical) | Apache-2.0 |

To update MediaPipe, download the same file names from a newer version on jsDelivr and change
the version above. Don't mix files from different versions: the `.mjs` file and the `wasm/` files must match.
