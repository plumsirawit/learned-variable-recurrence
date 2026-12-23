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

Until 1 January 2027, `join/index.html` redirects to the homepage. The working form is preserved in commit `76aee770`.

The recruitment page posts applications to Web3Forms with JavaScript. Each track link selects the track and moves to the form. The original email links remain available when JavaScript is disabled.

The form access key is a public submission identifier. Keep account credentials, inbox contents and applicant data out of the repository. The verified destination and retention period are managed in the Web3Forms dashboard. Review those settings before changing the form owner.

For local checks, mock the submission endpoint before submitting. Test track selection, required fields, email and link validation, the spam trap, duplicate clicks, successful submission and failures. A failed or unconfirmed request should preserve all answers. Avoid logging application data or sending test applications to the real inbox.
