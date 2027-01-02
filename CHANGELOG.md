# Changelog

## [Unreleased]

### Added

- JustMac.app and Omi Plus.
- Entry validation for required fields, verification dates and duplicate names or URLs.
- Verification dates for each perk's link.

### Changed

- Link checks run weekly, on pull requests and on manual request.
- Issue and pull request templates ask for one perk per submission.
- The README is shorter and repeats less of the excluded offers.

## [1.1.1] - 2026-12-30

### Added

- A monthly link check that lists broken URLs in the workflow summary.
- Separate fields for eligibility, proof and card requirements in the suggestion form.
- A maintenance guide in [MAINTAINING.md](MAINTAINING.md).
- A script for rendering the images, `scripts/images.py`.

### Changed

- The banner, social preview, share images and website previews no longer show counts, dates or specific offers, so they stay the same when entries change. The banner is now a double-resolution image.
- The README's "Start here" count and the website's search and sharing descriptions are generated from the data.
- Link checks now run monthly instead of on every push and pull request, so an external site going down doesn't block unrelated changes.

## [1.1.0] - 2026-12-30

### Changed

- The README opens with the banner, the website link, the badges and the ten "Start here" picks, followed by the contents.
- "Student offers that don't work the way people say" now sits after the categories, just before "Left out, and why".
- Each README entry shows its price, proof, card and difficulty tags on the line under the description.
- "Country limits: not stated" is no longer repeated in every entry's details.
- The website hero no longer links to the myths page. The link is in the top nav and the footer.

### Added

- A List/Table switch on the website for screens 1024px and wider. Table columns sort on click, the header stays in view while scrolling, and the choice is kept in the URL and in the browser.

## [1.0.1] - 2026-12-30

### Changed

- The website uses a static SVG map instead of the WebGL globe, which cut page blocking time and raised the mobile Lighthouse score.
- Lint config, generator tests and a changelog were added, and CI installs ruff with pip.

## [1.0.0] - 2026-12-30

### Added

- 202 student offers in 10 categories, checked against official terms.
- A searchable website with filters for price, proof, card and difficulty.
- A page and link preview for each category.
- [Student offers that don't work the way people say](https://mamun-abdu.github.io/student-perks-anywhere/myths/), with 18 offers and their sources.
- Share images for each category in `docs/share`.
- Prefilled "Suggest an offer" links.
- Unit tests and linting in CI.

[1.0.0]: https://github.com/mamun-abdu/student-perks-anywhere/releases/tag/v1.0.0

[1.1.1]: https://github.com/mamun-abdu/student-perks-anywhere/releases/tag/v1.1.1

[1.1.0]: https://github.com/mamun-abdu/student-perks-anywhere/releases/tag/v1.1.0
