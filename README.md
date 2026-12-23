# LVR-Prover research homepage

This branch contains the public website only. The [research repository](https://github.com/plumsirawit/learned-variable-recurrence/tree/main) and [engineering experiments](https://github.com/plumsirawit/learned-variable-recurrence/tree/track-d-engineering) have separate working branches. Do not merge the static site into those branches.

Serve this directory with `python3 -m http.server 8000` and open http://localhost:8000. There is no build step. GitHub Pages serves the root of `gh-pages`.

## Updating the snapshot

* Choose a reviewed report revision. Check the dataset split, units, attempts, controls and uncertainty. Link to that revision in the page and record the snapshot date.
* Edit `results.json` for the interactive figures. Each study has an array of variants. Within each variant, rows correspond to the series labels and columns to the two methods in `names`. Set a common axis maximum across all variants in a study.
* Check all switches, theme, small-screen navigation, the illustrative proof and external links. Keep the static summary in index.html useful when JavaScript or the data file is unavailable.
* Update only the website branch. The site never imports run logs or unreviewed experiment outputs automatically.

The trefoil is a procedural illustration drawn in Canvas. Rotation starts automatically unless the visitor prefers reduced motion. It pauses offscreen and can be controlled by mouse, touch or keyboard. The proof walkthrough uses prepared states. No model runs on the page. Code is MIT licensed. The DM Sans and [Fira Sans](https://github.com/google/fonts/tree/main/ofl/firasans) subsets use the SIL Open Font License. See fonts/OFL.txt and fonts/FiraSans-OFL.txt.

## Join Us

The [recruitment page](join/index.html) is served at `/learned-variable-recurrence/join/`. Each track has a direct email link. The optional form prepares a local email draft. Sending happens in the applicant’s mail app. Keep form data out of URLs sent to the site, storage and logs. Test the mobile menu, theme, three recipients and subjects, character encoding, copy fallback and JavaScript-free email links when editing the page.
