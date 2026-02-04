# Homebrew Distribution Design

## Overview

wdyd will be distributed via a personal Homebrew tap that installs from PyPI using system Python. The release workflow is: tag release → publish to PyPI → manually update Homebrew formula → users get updates via `brew upgrade`.

**Design Decisions:**
- **Tap Type**: Personal tap (`faizmokh/homebrew-tap`) for full control and faster updates
- **Install Source**: PyPI with wheels (fast installs, no build requirements)
- **Python Handling**: System Python via `python@3.11` dependency
- **Version Tags**: Simple version only (no "v" prefix, e.g., `0.2.0`)
- **Formula Updates**: Manual process for maximum control

## Architecture

### Components

1. **PyPI Publishing**: GitHub Actions automatically build and publish to PyPI when version tags are pushed
2. **Personal Homebrew Tap**: Existing repository at `/Users/faizmokh/Developer/homebrew-tap` contains the formula
3. **Formula Design**: Depends on `python@3.11`, uses pip to install from PyPI
4. **Manual Update Workflow**: After each PyPI release, manually update the formula

### User Installation

```bash
# One-time tap add
brew tap faizmokh/tap

# Initial install
brew install wdyd

# Future updates
brew upgrade wdyd
```

## Release Workflow & CI/CD

### New Workflow: `.github/workflows/publish.yml`

```yaml
name: Publish to PyPI

on:
  push:
    tags:
      - '[0-9]+.[0-9]+.[0-9]+'  # Matches 0.1.0, 1.2.3, etc.

permissions:
  contents: read
  id-token: write  # Required for trusted publishing

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Build package
        run: |
          uv build --release
          uv build --release --sdist

      - name: Check package
        run: uv twine check dist/*

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@release/v1
        with:
          skip-existing: true
```

### Local Release Process

```bash
# 1. Update version in pyproject.toml
# 2. Commit and push
git commit -am "Bump version to 0.2.0"
git push

# 3. Create and push tag
git tag 0.2.0
git push origin 0.2.0

# 4. CI automatically publishes to PyPI
# 5. Manually update Homebrew formula
```

## Homebrew Formula

### Formula File: `Formula/wdyd.rb`

```ruby
# typed: false
# frozen_string_literal: true

class Wdyd < Formula
  desc "TUI application for tracking daily work plans and blockers"
  homepage "https://github.com/faizmokh/wdyd"
  url "https://github.com/faizmokh/wdyd/archive/refs/tags/0.1.0.tar.gz"
  sha256 "..."  # Calculate with: shasum -a 256 <file>
  license "TBD"

  depends_on "python@3.11"

  def install
    system "python3.11", "-m", "pip", *std_pip_args, "."
  end

  test do
    system "wdyd", "--help"
  end
end
```

### Key Differences from Existing Formula (kerja.rb)

- **Single URL** (source tarball) instead of per-platform binaries
- **Uses `python3.11 -m pip`** install method
- **Simpler** since pip handles platform-specific wheels from PyPI

## Manual Update Process

### SHA256 Calculation

```bash
# Method 1: Download and calculate (most reliable)
curl -L https://github.com/faizmokh/wdyd/archive/refs/tags/0.2.0.tar.gz | shasum -a 256

# Method 2: Let Homebrew calculate it (easiest)
brew bump-formula-pr --tag=0.2.0 \
  --url=https://github.com/faizmokh/wdyd/archive/refs/tags/0.2.0.tar.gz \
  --no-bump-formula \
  wdyd
```

### Complete Update Workflow

```bash
# After PyPI publish succeeds:

cd /Users/faizmokh/Developer/homebrew-tap

# Update the formula (bump version and SHA256)
brew bump-formula-pr --tag=0.2.0 \
  --url=https://github.com/faizmokh/wdyd/archive/refs/tags/0.2.0.tar.gz \
  --no-bump-formula \
  wdyd

# Verify the formula
cat Formula/wdyd.rb

# Test locally
brew install --formula Formula/wdyd.rb
wdyd --help
brew uninstall wdyd

# Commit and push
git add Formula/wdyd.rb
git commit -m "wdyd 0.2.0"
git push origin main
```

## Trusted Publishing Setup (One-Time)

Configure PyPI trusted publishing to eliminate API tokens:

1. Go to https://pypi.org/manage/account/publishing/
2. Add a new publisher:
   - **PyPI Project Name**: `wdyd`
   - **Owner**: `faizmokh`
   - **Repository name**: `wdyd`
   - **Workflow name**: `publish.yml`
   - **Environment name**: (leave empty)

## Testing

### Testing the Formula Locally

```bash
# Before committing, test installation
cd /Users/faizmokh/Developer/homebrew-tap
brew install --formula Formula/wdyd.rb

# Verify it works
wdyd --help
which wdyd  # Should show /opt/homebrew/bin/wdyd

# Test uninstall
brew uninstall wdyd
```

## Documentation Updates

### wdyd README.md

Update the Installation section:

```markdown
## Installation

### Via Homebrew (recommended)
```bash
brew tap faizmokh/tap
brew install wdyd
```

### Via pip
```bash
pip install wdyd
```

### From source
```bash
git clone https://github.com/faizmokh/wdyd
cd wdyd
uv sync --dev
```
```

### homebrew-tap README.md

Add wdyd to the list of available formulas.

## Release Checklist

```
□ Update version in pyproject.toml
□ Update CHANGELOG.md (if applicable)
□ Commit and push changes
□ Create and push git tag
□ Verify PyPI publish succeeded
□ Update Homebrew formula (bump version, SHA256)
□ Test formula installation locally
□ Commit and push tap changes
□ Verify users can `brew upgrade wdyd`
```

## Potential Gotchas

- **SHA256 Mismatch**: Must match exactly or install fails
- **Tag Format**: Tags without "v" prefix must match workflow regex (`[0-9]+.[0-9]+.[0-9]+`)
- **Python Dependency**: `python@3.11` requires users to have or be able to install it via Homebrew
- **License Field**: Consider adding `license` field to `pyproject.toml` before first release

## Future Considerations

- **Automated Formula Updates**: Could add GitHub Action to auto-update formula via PR
- **Bundled Python**: If standalone executable is needed, consider PyInstaller or similar
- **Multiple Python Versions**: Could support `python@3.12` as alternative
- **Homebrew Core**: Once stable, could submit to official homebrew/core
