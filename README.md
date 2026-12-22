# CamCab

A personal catalogue of collected cameras and lenses, shown as 3D models on a rack. Made for one collector, on a phone.

Tap an item and it floats out under a spotlight. Drag to spin it. Its photo and record are one tap away.

## Run it

```bash
npm install
npm run build
npm start
```

Open http://localhost:3000. To use it from a phone on the same Wi-Fi, open the Network address it prints. `npm run dev` works the same way while you change things.

Add `?demo` to the address for a rack with 26 sample items. They are stored apart from your own.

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
| `src/lib` | Records, storage, photo compression, app state, the AI contract |
| `src/scene` | The rack, the five models, finishes, light, the lifted item |
| `src/scene/models` | One file per template, built in code from simple shapes |
| `src/components` | The page over the scene: rack list, record, photo, form |
| `src/app` | Page, theme tokens, icons, the AI route |

The scene draws only when something moves. Each item is one mesh and one draw call, 1,700 to 2,700 triangles on the shelf and up to 12,400 when lifted.
