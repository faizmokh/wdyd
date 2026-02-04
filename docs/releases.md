# Release Process

## Making a Release

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md (if applicable)
3. Commit and push changes
4. Create and push git tag

```bash
git tag 0.2.0
git push origin 0.2.0
```

5. Verify PyPI publish succeeded in GitHub Actions
6. Update Homebrew formula

## Updating Homebrew Formula

After PyPI publish succeeds:

```bash
cd /Users/faizmokh/Developer/homebrew-tap

# Update the formula
brew bump-formula-pr --tag=0.2.0 \
  --url=https://github.com/faizmokh/wdyd/archive/refs/tags/0.2.0.tar.gz \
  --no-bump-formula \
  wdyd

# Test locally
brew install --formula Formula/wdyd.rb
wdyd --help
brew uninstall wdyd

# Commit and push
git add Formula/wdyd.rb
git commit -m "wdyd 0.2.0"
git push origin main
```

## PyPI Trusted Publishing

Trusted publishing is configured in `.github/workflows/publish.yml`.

One-time setup was completed at https://pypi.org/manage/account/publishing/:
- PyPI Project Name: `wdyd`
- Owner: `faizmokh`
- Repository: `wdyd`
- Workflow: `publish.yml`
