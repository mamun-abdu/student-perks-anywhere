# Maintaining this list

## What runs on its own

- Every push and pull request checks the data, runs the tests and confirms that the README matches `data/perks.json`.
- Every push to `main` rebuilds and publishes the [website](https://mamun-abdu.github.io/student-perks-anywhere/) from `data/perks.json`.
- Every Monday at 03:17 UTC (09:17 in Dhaka), and on every pull request, [Check links](https://github.com/mamun-abdu/student-perks-anywhere/actions/workflows/link-check.yml) checks every URL in the data. To run it sooner, open that page and choose **Run workflow**.

The link check writes its results to the run summary. If any links are broken, the run fails and GitHub sends an email to the account that last changed the schedule. To receive email, enable **Email** under GitHub's [Actions notification settings](https://github.com/settings/notifications). GitHub disables scheduled workflows in public repositories after 60 days without repository activity; if that happens, re-enable **Check links** from the Actions tab.

## Monthly routine (10 minutes)

1. Open the latest [Check links](https://github.com/mamun-abdu/student-perks-anywhere/actions/workflows/link-check.yml) run. If it failed, read **Broken links** in the summary and open those URLs in a browser. Fix or remove the entries that are actually broken. Unverified links are usually sites that block scripted requests; leave them unless a reader reports a problem.
2. Look through [open issues](https://github.com/mamun-abdu/student-perks-anywhere/issues) and close spam, duplicates and anything already fixed.
3. Review [pull requests](https://github.com/mamun-abdu/student-perks-anywhere/pulls). Check the official source, merge those that pass, and close the rest.

If nothing is broken and there are no useful reports, there's nothing to change.

To update the `last_verified` dates for perk links, run `python3 scripts/check_links.py --update-dates` on a branch. It records today's date when the link returns HTTP 200, marks the other links `"unverified"`, and regenerates the README. The scheduled workflow never changes files.

## Edit the data on GitHub

1. Open [data/perks.json for editing](https://github.com/mamun-abdu/student-perks-anywhere/edit/main/data/perks.json) and find the perk with Ctrl+F.
2. Change its fields, or copy an existing object from the `perks` list to add one. Give a new object a unique `id`, and remove `top`, `top_reason`, `featured` and `sources` from the copy unless they apply. To delete a perk, remove its whole object and the extra comma between objects. An ended offer can instead move to `left_out` with `name`, `url` and `why`.
3. Commit to a new branch and open a pull request. Regenerate `README.md` on that branch before merging. Check out the branch locally, or open a [codespace](https://github.com/mamun-abdu/student-perks-anywhere/codespaces) on it to edit the same file in your browser and run the commands below.

See [Contributing](CONTRIBUTING.md) for the allowed field values. The website rebuilds itself after the change reaches `main`.

## Regenerate, test and commit

Get a local copy with `git clone https://github.com/mamun-abdu/student-perks-anywhere.git`. Before later edits, run `git pull --ff-only` in that directory.

After editing, run:

```sh
python3 scripts/validate.py
python3 scripts/perks.py build
python3 scripts/perks.py build --check
python3 -m unittest discover -s tests
python3 scripts/perks.py site
```

Python 3.10 or later is enough. Review the diff, then commit under your own name:

```sh
git config user.name "Md. Abdullah Al Mamun"
git config user.email "95682988+mamun-abdu@users.noreply.github.com"
git diff --stat
git add data/perks.json README.md
git commit -m "docs: update student perks"
git push
```

## Images

The images in `docs/` don't contain offer counts or specific offers. You don't need to change them when adding or removing entries; the counts in the README and on the website come from `data/perks.json`. If you add a category, add its title and description to `CATEGORIES` in `scripts/images.py` and render its images with Chrome or Chromium, Node.js 22 or later and Pillow. For example, for a category with the id `books`:

```sh
python3 scripts/images.py share/books.png share/og/books.png
```

Run `python3 scripts/images.py` with no arguments to render every image.
