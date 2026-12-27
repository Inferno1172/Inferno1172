## Asset credits

- Technology badges: custom layout with original vector logos from [Devicon](https://github.com/devicons/devicon) (MIT; see `DEVICON-LICENSE.txt`) and [Simple Icons v11.15.0](https://github.com/simple-icons/simple-icons/tree/11.15.0) (CC0-1.0). All trademarks belong to their respective owners. SQL and mmWave radar use generic database and radar symbols rather than product logos.
- Codex badge: vector mark from [vorillaz/devicons](https://github.com/vorillaz/devicons/blob/main/packages/core/export-files/icons/codex-icon.svg) (MIT; see `CODEX-ICON-LICENSE.txt`).
- Contribution snake: generated with [Platane/snk](https://github.com/Platane/snk), with a custom in-bounds path refinement and daily GitHub Actions refresh.
- Activity dashboard: custom SVG charts generated from GitHub's contribution calendar using the workflow's temporary token. No third-party statistics service or coding-hours estimates. Counts reflect the contributions visible to the workflow (which may include anonymized private contributions, depending on GitHub profile settings).

## Maintaining the profile

- Edit `README.md` for layout and copy.
- Edit `scripts/render_activity.py` for the two activity cards, their light/dark palettes, and chart design. It uses the last twelve calendar months, including the current partial month.
- Edit `scripts/refine_snake.py` for snake animation adjustments.
- `.github/workflows/profile-arcade.yml` refreshes all six SVGs daily at 00:17 UTC or on manual dispatch, validates them, and publishes them to the `output` branch. The README links to the generated SVGs; edit the source on `main`, not generated files on `output`.
