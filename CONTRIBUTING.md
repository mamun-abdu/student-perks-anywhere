# Contributing

## Report what happened to you

The quickest way to help is a [report](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=report.yml). Say which offer you tried, your country, and whether it worked. A rejection is as useful to know about as an approval.

Don't attach your student ID, documents, email address or any codes. Saying what kind of proof you used is enough.

## Suggest a new entry

[Open an issue](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=suggest.yml) or send a pull request, with one perk per submission. An entry gets added if:

- it's free or clearly discounted for students, or a free course or tool that's useful to them;
- students outside the US and EU can apply, going by the official terms;
- every detail can be checked on the provider's own page.

No referral links, coupon sites or ways around eligibility checks.

## Fix an outdated entry

[Flag it](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=outdated.yml) with a link to the new terms if you have one. If an offer has ended or no longer fits, it can move to `left_out` with a one-line reason.

## Edit the data

For listing changes, edit only `data/perks.json`, then regenerate the README. The website is built from the same file when changes reach `main`.

1. Add or change an entry. Copying a similar one is the easiest start. Use a unique `id` and one entry per pull request. Don't copy `top`, `top_reason`, `featured` or `sources` unless they apply to the new entry.
2. Write `"Not stated"` for anything the official page doesn't cover, including `value`.
3. Set the filter fields below. The section and subsection ids are listed near the top of the data file.
   - `section`, and `sub` if the section has subsections
   - `price`: `free` or `discount`
   - `proof_types`: one or more of `none`, `email`, `id`, `github`, `application`, `unknown`
   - `card_required`: `no`, `yes` or `unknown`
   - `difficulty`: `easy` (sign up and start), `medium` (verification or a cohort) or `hard` (competitive selection)
4. Keep `claim` to one plain sentence and don't start `get` with the entry's name. The script handles sorting.
5. Set `"status": "official"` after checking the provider's page.
6. Set `last_verified` to the date you checked the link (`YYYY-MM-DD`) if it returned HTTP 200. Otherwise use `"unverified"`. Don't copy this date from another entry.
7. Run:

```sh
python3 scripts/validate.py
python3 scripts/perks.py build
python3 -m unittest discover -s tests
```

Commit `data/perks.json` together with the regenerated `README.md`. CI fails if the README is out of date. Both commands need only Python 3.10 or later. If you change the code, also run `ruff check`, `ruff format` and `prettier --write site`.

## Work on the website

The source is in `site/`. To preview it:

```sh
python3 scripts/perks.py site
python3 -m http.server -d _site
```

Filters live in the URL, so a link like `?cat=ai/ml&price=free` opens the same view for anyone. Each category also has its own page, such as `/ai/`, with its own link preview. The images in `docs/share` are made separately, so mention it in your pull request if a change affects one.
