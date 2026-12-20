# Security policy

## Report a vulnerability

[Open a private security report](https://github.com/seedon198/orbit/security/advisories/new) for credential exposure, unintended access to the local service, script injection or a dependency vulnerability affecting Orbit. Keep sensitive details out of public issues, pull requests and discussions.

Include the version or commit, browser, operating system, expected behaviour, impact and minimal steps to reproduce. Use a dummy key and public test coordinates. If private reporting is unavailable, ask the maintainer for a private channel without describing the vulnerability.

If a key may have been exposed, stop Orbit, arrange replacement through [Planet](https://docs.planet.com/develop/authentication/), update your local environment and restart. Deleting a public post does not revoke a key.

## Supported versions

Report against the latest 1.x release or the current main branch. Earlier snapshots, including the restored v1.0.0 tag, have no backport schedule.

## Local use

- Keep the service on loopback. Anyone able to use the local API can make requests with the server’s Planet account. Do not forward the port, run a public tunnel or enable Flask debug mode.
- Keep `.env` outside version control. Remove private coordinates, scene identifiers, URLs, logs and browser request headers before sharing a reproduction.
- Opening the search map reveals tile coordinates to OpenStreetMap. Submitting a search sends geometry and filters to Planet. Loading previews sends the selected scene identifiers and tile requests through the local server to Planet.
- Review the [data flow](docs/api.md) before using sensitive locations. Browser history, developer tools and local server output may retain request details.
