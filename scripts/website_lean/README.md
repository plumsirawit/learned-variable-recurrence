# Lean on the website

These files run the two Lean services behind section 3 of the website: the tactic checker used by the live search demo, and the Lean playground. Both use Lean v4.37.0-rc2 and Mathlib `0c200c9b`, the versions the models were trained on. Host addresses, tokens and keys are not in this directory. Supply them through the environment and files named below.

## Tactic checker (`/lean/check`)

- `leancheck_server.py` runs on the web server. It is the public endpoint and a small in-memory queue. It applies a per-client token bucket of 1,000 tactic runs per minute (`LEANCHECK_RUNS_PER_MIN`), refuses commands such as `#eval`, and never sends `sorry`, `admit` or `native_decide` to Lean. Workers authenticate with a bearer token, of which the server stores only the SHA-256 (`LEANCHECK_TOKEN_SHA256`). They connect from the addresses in `LEANCHECK_WORKER_ALLOW`.
- `leancheck_worker.py` runs on the compute host and pulls jobs outbound. Nothing listens there. Each job is one fresh `lean` process under bubblewrap: no network, no home directory, a private 256 MiB `/tmp`, read-only Lean and Mathlib. It runs inside a user cgroup scope (8 GB, 2 cores, 64 tasks) with a 75 s wall clock. Each candidate is checked as a whole theorem: the path tactics, then the candidate.
- `nginx-lean.conf` holds the proxy and rate-limit block.

## Lean playground (`/playground/`)

- [lean4web](https://github.com/leanprover-community/lean4web) at commit `65748d82` (Apache-2.0), with `lean4web-65748d82-lvr.patch` applied to `client/`. The patch:
  - serves the client under `/playground/`;
  - restyles it to match the site: palette per light and dark theme, Fira Sans, keyword colour, and the LVR-Prover header;
  - adds menu links back to the site.
- Copy `mark.svg` and the Fira Sans files from the website into `client/public/`. The fonts are under the SIL OFL, licence included. Build with `VITE_COLLAB=false npm run build:client`.
- The two `lean4monaco` files that hard-code `/infoview/` are rewritten to `/playground/infoview/` before building:
  - `dist/infowebview.js`;
  - the import map in `dist/webview/webview.js`.
- `playground_session.sh` replaces lean4web's `server/bubblewrap.sh`. Each session is one `lean --server`:
  - under bubblewrap, with no network and read-only Lean, Mathlib and project;
  - inside a user scope of 8 GB, 2 cores and 1,024 tasks;
  - limited to one hour.
  At most six sessions run at once (`LVR_PLAYGROUND_SESSIONS`). Set `LVR_LEANBOX` to the install directory.
- The lean4web server listens on a Unix socket on the compute host. An outbound reverse SSH tunnel exposes it to the web server on `127.0.0.1:8014`. On the web server, the tunnel account may only forward that port.
- `nginx-playground.conf` serves the built client and proxies the API and websocket. It allows three websocket sessions per visitor and six in total. Applying settings restarts the editor, which briefly holds two connections.
- Fonts in the playground: Fira Code 6.2 (SIL OFL 1.1) for the editor and goal panel, falling back to JuliaMono for Unicode coverage, and Fira Sans for the chrome. `lean4monaco`'s `dist/leanmonaco.js` also registers the two Fira Code files (`/playground/fonts/FiraCode-{Regular,Bold}.woff2`) with the infoview iframe.
- The page must not declare a `color-scheme` meta tag. If its colour scheme differs from the infoview iframe's, browsers paint an opaque white backdrop behind the goal panel.
