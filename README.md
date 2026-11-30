# Qun Dai's homepage

Static personal homepage published at <https://brightest66.github.io/>.

## Publishing and repository stars

In **Settings → Pages → Build and deployment**, the publishing source must be
**GitHub Actions**. The `Update stars and deploy Pages` workflow runs on pushes to
`main`, on manual dispatch, and hourly at minute 17 (UTC; scheduled runs may be delayed).

The workflow stages public files in `_site`, queries the GitHub API using the
workflow's `GITHUB_TOKEN`, and writes star counts into the staged HTML before
deploying it. No token or browser API request is needed by visitors. Generated
counts are deployed without creating commits. If a count cannot be fetched or
validated, the build fails and the previous successful site stays online.

The footer's “Last updated” date tracks homepage content edits and should be
updated when editing the page; hourly star refreshes leave that date unchanged.

Run the updater tests locally with:

```sh
python3 -m unittest discover -s tests -v
```
