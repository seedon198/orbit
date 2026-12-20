# Contributing to Orbit

Start with the [field guide](docs/README.md) and [open issues](https://github.com/seedon198/orbit/issues). For a substantial new source or change to the timeline, describe the use case in [Discussions](https://github.com/seedon198/orbit/discussions) so others can help identify edge cases.

## Set up a change

Fork Orbit, create a topic branch from `main`, and follow the [installation guide](docs/README.md#installation). You can exercise the interface without Planet credentials. Use public data, fabricated responses or the Aral Sea demo when sharing a reproduction.

| File | Responsibility |
| --- | --- |
| `app.py` | HTTP boundaries, validation and error responses |
| `planet_client.py` | Planet authentication, filters, scene metadata and image requests |
| `static/js/map.js`, `search.js` | Leaflet tools, active area, filters and request lifecycle |
| `static/js/results.js`, `timeline.js` | Scene selection and UTC playback |
| `static/js/demo.js`, `scripts/build_demo.py` | Local NASA replay and static export |
| `templates/index.html`, `static/css/app.css` | Shared app shell and responsive layout |

## Verify locally

Run the offline Python tests in your activated environment.

```sh
python -m pytest -q -W error
```

For viewer changes, install Playwright and start Orbit in one terminal.

```sh
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python app.py
```

In a second terminal with the same environment active, run `python tests/browser_smoke.py`. The script intercepts Planet and OpenStreetMap traffic. Set `ORBIT_URL` if using a different local port, or `ORBIT_CHANNEL=chrome` to run against installed Chrome.

To check the static replay, run `python scripts/build_demo.py` in a fresh checkout. The script refuses to overwrite an existing `build/demo` directory. Move a previous build aside first. Serve it with `python -m http.server 8000 --bind 127.0.0.1 --directory build`. Set `PAGES_URL=http://127.0.0.1:8000/demo/` when running the browser test to check the export too. CI publishes the tested export from main.

## Before opening a pull request

- Include a regression test for a fix and document new behaviour. Preserve the distinction between an empty result and a failed request.
- Check new browser interactions on a narrow screen. Include a replay screenshot when useful.
- Keep credentials, private imagery and sensitive locations out of commits. Follow the [security policy](SECURITY.md) for vulnerabilities.
- For vendored library updates, review the upstream distribution, replace its built assets and license together, update [credits](docs/credits.md), and rerun the browser checks. Dependabot covers Python and GitHub Actions.
- Follow the [code of conduct](CODE_OF_CONDUCT.md). Keep changes focused and explain how reviewers can reproduce the result.
