# Versioned Deploy

dbdocs ships its own lightweight versioning — no mike, no plugins. A deploy is
just a directory layout any static host serves as-is, and the SPA reads a
`versions.json` to render a version dropdown.

## The layout

```
target/site/             # your output_dir
  versions.json          # [{version, title, aliases}]
  1.2/index.html         # one generated site per version
  1.1/index.html
  latest/  ──▶ a copy of whichever version the "latest" alias points at
```

## Deploy a version

```bash
dbdocs deploy --version 1.2 --alias latest
```

This generates the site into `target/site/1.2/`, updates `target/site/versions.json`, and —
because `--alias latest` was given — copies the build into `target/site/latest/`. An
alias is *moving*: deploying `1.3 --alias latest` shifts `latest` off `1.2` and
onto `1.3` automatically.

!!! note "Label format"
    Both `--version` and `--alias` must match `[A-Za-z0-9._-]+` and cannot be
    `.` or `..`. No spaces, slashes, or other path separators are allowed —
    invalid values raise a `DeployError` before anything is written.

| Want to…                        | Command                                            |
|---------------------------------|----------------------------------------------------|
| Deploy and tag as latest        | `dbdocs deploy --version 1.2 --alias latest`       |
| Deploy a beta (no alias)        | `dbdocs deploy --version 1.3-beta`                 |
| Give a version a display title  | `dbdocs deploy --version 1.2 --title "1.2 (LTS)"`  |
| Remove a version + its aliases  | `dbdocs deploy --version 1.2 --delete`             |

When `--delete` is used, all aliases associated with the version are read back
from `versions.json` and validated against the same label rules before any
directory is removed.

## Publishing to GitHub Pages

`--push` is **opt-in** (off by default, since it's outward-facing). It builds the
version straight into the root of the `gh-pages` branch, next to the versions already
there, and pushes:

```bash
dbdocs deploy --version 1.2 --alias latest --push
```

The work happens in a temporary checkout, so your branch, your uncommitted edits and
your local output directory are left alone. The branch is created on first use, and
the push is never forced: if someone else published in the meantime, dbdocs stops with
a `DeployError` and you run it again. The site root redirects to `latest` (your
`default_version`) unless you've put your own `index.html` there.

!!! tip "CI is the friendlier path"
    The [GitHub Action](./github-action.md) publishes on every merge and comments the
    column impact on pull requests, so nobody has to remember to.

## Custom domain

Point a `CNAME` at your Pages site (this project uses `dbdocs.datnguye.me`).
Keep a `CNAME` file in the published output so GitHub Pages preserves the domain
across deploys.
