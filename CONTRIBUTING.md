# Contributing

## Report what happened to you

The quickest way to help is a [report](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=report.yml). Say which offer you tried, your country, and whether it worked. A rejection is as useful to know about as an approval.

Don't attach your student ID, documents, email address or any codes. Saying what kind of proof you used is enough.

## Suggest a new entry

[Open an issue](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=suggest.yml) or send a pull request. An entry gets added if:

- it's free or clearly discounted for students, or a free course or tool that's useful to them;
- students outside the US and EU can apply, going by the official terms;
- every detail can be checked on the provider's own page.

No referral links, coupon sites or ways around eligibility checks.

## Fix an outdated entry

[Flag it](https://github.com/mamun-abdu/student-perks-anywhere/issues/new?template=outdated.yml) with a link to the new terms if you have one. If an offer has ended or no longer fits, it can move to `left_out` with a one-line reason.

## Edit the data

Everything comes from `data/perks.json`. Don't edit the generated parts of the README by hand.

1. Add or change an entry in `data/perks.json`. Copying a similar one is the easiest start. Keep each pull request to one entry, and leave out the `top`, `top_reason` and `featured` fields when copying.
2. Write `"Not stated"` for anything the official page doesn't cover. That includes `value`: only fill it in if the provider gives a figure.
3. Set the fields the website filters on:
   - `section` and, where that section has subsections, `sub`. The ids are listed at the top of the file
   - `price`: `free` or `discount`
   - `proof_types`: one or more of `none`, `email`, `id` (documents or a check like SheerID), `github`, `application`, `unknown`
   - `card_required`: `no`, `yes` or `unknown`
   - `difficulty`: `easy` (sign up and start), `medium` (verification or a cohort) or `hard` (competitive selection)
4. Keep `claim` to one plain sentence, and don't start `get` with the entry's name. Order in the file doesn't matter: the script sorts entries.
5. Set `"status": "official"`. It means the entry matches the provider's own page as of the date in `checked`.
6. Rebuild and check:

```sh
python3 scripts/perks.py build
python3 scripts/perks.py build --check
python3 -m unittest discover -s tests
python3 scripts/perks.py links
```

The script and tests need only Python 3.10 or later. If you change the code, run `ruff check`, `ruff format` and `prettier --write site`.

## Work on the website

The source is in `site/`. To preview it:

```sh
python3 scripts/perks.py site
python3 -m http.server -d _site
```

Filters live in the URL, so a link like `?cat=ai/ml&price=free` opens the same view for anyone. Each category also has its own page, such as `/ai/`, with its own link preview. The images in `docs/share` are made separately, so mention it in your pull request if a change affects one.
