# CI and publishing

[GitHub Actions](https://github.com/willtheorangeguy/camera-audio-mod/actions) runs three workflows. Each serves a different check.

| Workflow | Trigger | Result |
| --- | --- | --- |
| CI | Push or pull request | Ubuntu checks Python with Ruff and runs the fixture suite. |
| Docs Lint | Documentation pull request or manual run | The shared workflow checks Markdown, builds strictly and checks links. |
| Docs | Push to the publishing branch affecting documentation or manual run | The shared workflow builds the Material site and deploys it through GitHub Pages. |

## Verify a deployment

```bash
gh run list --workflow docs.yml --limit 3
curl -fsSL https://williamvdg.me/camera-audio-mod/ | grep 'Camera Audio Mod'
```

If a build fails, reproduce it with the [shared preview script](development.md). For a deployment failure, verify the Pages source is GitHub Actions and the caller grants Pages write and OIDC token permissions. The normal test job uses fixtures and has no access to the recording host.
