<!-- Open repository, release, and owner-review follow-ups. -->
# Remaining work

The November 12, 2026 review confirmed that GitHub Actions publishes the site,
`main` is allowed by the `github-pages` environment, and the custom domain has
an approved HTTPS certificate.

## Release gates

- [ ] [#65] **Review the original drafts and CV facts before publishing.**
  The three migrated 2017–2018 posts remain drafts. The Scala post is one
  sentence. The CV lists an Inspur role beginning in 2017 without an end date
  and contains dated experience and technology claims. Confirm which facts are
  current and which articles are ready before changing the CV or publishing the
  posts.

[#65]: https://github.com/john-cd/john-cd.github.io/issues/65

## Hosted verification

The [site build] and [CodeQL] passed on `develop` at `c86cc941`.
The deployment job was skipped on `develop`.

[site build]: https://github.com/john-cd/john-cd.github.io/actions/runs/48695161167
[CodeQL]: https://github.com/john-cd/john-cd.github.io/actions/runs/48695161186
