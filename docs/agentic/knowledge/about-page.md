---
type: knowledge
tags: [knowledge]
---
# About page

- The link in the sidebar footer (`initFooter`) shows unless `show_about` is `false`, the same gate as `show_buy_me_a_coffee`. Another pinned action follows that `show_<thing> !== false` form.
- `renderAbout()` in `ui.js` has the API section, which lists what `_write_api` writes ([static API](../patterns/static-api.md)), then the `about_links` when there are any.
- `about_links` is `[{label, href}]`, read through `svc.aboutLinks()`. Both settings are display metadata, so they are not in `_NON_METADATA_FIELDS` ([config object](../patterns/config-object.md)). Links to act on belong on this page, not in the content footer.
