# CamCab

A personal catalogue of collected cameras and lenses, shown on a rack as 3D models of the real thing. Made for one collector, on a phone.

Tap an item and it floats out under a spotlight. Drag to spin it, pinch or double tap to look closer. Its photo and record are one tap away.

## Run it

```bash
npm install
npm run build
npm start
```

Open http://localhost:3000. To use it from a phone on the same Wi-Fi, open the Network address it prints. `npm run dev` works the same way while you change things.

Add `?demo` to the address for a rack with 27 sample items. They are stored apart from your own.

## AI fill

Optional. Take a photo or type a name, and Claude suggests make, model, year, type and finish. Nothing is sent until you press the button.

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

A key can also go in `.env.local`, see `.env.example`. Without either, the button says so and you fill the form in by hand.

- The route is `src/app/api/identify/route.ts`. It uses Claude Opus 5.6, which needs an organization with 30-day data retention.
- If a safety check declines a photo by mistake, the request is passed to another Claude model (`fallbacks: "default"`).
- The route only answers its own site, but it has no login. Anyone who can open a public deployment can spend your key.

## Where your collection lives

In `localStorage`, in one browser on one device. Browsers allow about 5 MB per site, which is room for roughly 75 photos. There is no export or backup.

On an iPhone, add CamCab to the Home Screen before you start adding items. Safari can clear a site you have not visited for a while. A Home Screen app is not affected, but it keeps its own storage, so it will not see items added in Safari.

## Code

| Folder | What is in it |
| --- | --- |
| `src/lib` | Records, storage, photo compression, app state, the AI contract, the list of known cameras |
| `src/scene` | The rack, the lifted item, finishes, light |
| `src/scene/photo` | Materials, leather and metal patterns, reflections, the studio, loading models |
| `src/components` | The page over the scene: rack list, record, photo, form |
| `src/app` | Page, theme tokens, icons, the AI route |
| `public/models` | The 3D models, two files each |
| `forge` | Python code that builds the models. See [forge/README.md](forge/README.md) |

An entry whose name fits a camera in `src/lib/library.ts` is shown as exactly that camera. Any other entry borrows the closest body of its type, without the names on it. Finish and size work on both.

The scene draws only when something moves. Each item is one mesh and one draw call: up to 17,000 triangles on the shelf, and up to 175,000 for the one that is lifted. The lifted one is drawn a second time from within, near black, so that slits and gaps look dark. It also gets a small volume of its own shape, made in a worker, so that polished parts mirror the parts beside them.
