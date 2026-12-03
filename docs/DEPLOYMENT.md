# Deployment Guide

This guide explains how to deploy the application container to Render with GitHub Actions.

GitHub Actions builds the Docker image, pushes it to `ghcr.io`, and updates the Render service.

## Environment Variables

| Variable | Where Used | Default | Purpose |
| --- | --- | --- | --- |
| `HOST` | Runtime | `0.0.0.0` | Sets the server bind address. |
| `PORT` | Runtime | `8080` | Sets the listening port. |
| `APP_RELOAD` | Runtime | `false` | Enables file-watching reload during local development. |
| `APP_SHOW` | Runtime | `false` | Opens a local browser window on startup. |
| `RENDER_API_KEY` | GitHub Secret | None | Authenticates Render CLI inside GitHub Actions. |
| `RENDER_SERVICE_ID` | GitHub Variable | None | Identifies the target Render web service. |

## Local Docker Verification

1. Build the container image:

```bash
docker build -t binary32-machine .
```

2. Start the container locally:

```bash
docker run --rm -p 8080:8080 binary32-machine
```

3. Open [http://localhost:8080](http://localhost:8080) in a web browser.
4. Press `Ctrl+C` in the terminal to stop the container.

## Prerequisites

1. Install the Render CLI (`render`).
2. Install the GitHub CLI (`gh`).
3. Create a Render account.
4. Verify that you have Admin access on the GitHub repository to write environments and secrets.

## Initial Deployment Setup

1. Push the repository changes to the `main` branch:

```bash
git push origin main
```

2. Wait for GitHub Actions to publish the `ghcr.io` package.

Note: The `Deploy to Render` step fails on this first run because the Render service does not exist yet.

3. Open the `csarch2-case-project-2` package settings on GitHub.
4. Change package visibility to **Public** so Render can pull the image without extra credentials.
5. Authenticate the Render CLI:

```bash
render login
```

6. Create the Render web service from the terminal:

```bash
render services create \
  --name binary32-machine \
  --type web_service \
  --image ghcr.io/toucher-of-grass/csarch2-case-project-2:latest \
  --plan free \
  --region singapore \
  --output json \
  --confirm
```

7. Record the returned `srv-...` service ID and `onrender.com` URL.
8. Create a Render API key (`rnd_...`) in Render Account Settings.
9. Create the `production-deployment` GitHub environment:

```bash
gh api --method PUT \
  -H "Accept: application/vnd.github+json" \
  "repos/Toucher-of-Grass/CSARCH2-Case-Project-2/environments/production-deployment"
```

10. Store `RENDER_API_KEY` and `RENDER_SERVICE_ID` in the `production-deployment` environment:

```bash
gh secret set RENDER_API_KEY \
  --repo Toucher-of-Grass/CSARCH2-Case-Project-2 \
  --env production-deployment \
  --body "rnd_YOUR_KEY_HERE"

gh variable set RENDER_SERVICE_ID \
  --repo Toucher-of-Grass/CSARCH2-Case-Project-2 \
  --env production-deployment \
  --body "srv-YOUR_SERVICE_ID_HERE"
```

11. Trigger the CD workflow manually:

```bash
gh workflow run cd.yml --repo Toucher-of-Grass/CSARCH2-Case-Project-2
```

12. Watch the workflow finish:

```bash
gh run watch --repo Toucher-of-Grass/CSARCH2-Case-Project-2
```

13. Open the `onrender.com` URL and verify all three application tabs.

## Subsequent Deployments

- Any push to `main` starts `.github/workflows/cd.yml` automatically.
- If a commit message includes `#skip`, GitHub Actions skips the deployment job.
- To redeploy without a new commit, run `gh workflow run cd.yml --repo Toucher-of-Grass/CSARCH2-Case-Project-2`.

## Declaration

This deployment strategy was reused from the one I architected for **CSSWENG**.
