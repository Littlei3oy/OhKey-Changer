# Code signing policy

**Status:** applying to the SignPath Foundation open-source program. Until it is approved, Windows
files are not signed (Windows may show "Windows protected your PC" - click More info > Run anyway).

Once approved: free code signing provided by [SignPath.io](https://about.signpath.io/),
certificate by [SignPath Foundation](https://signpath.org/).

## What is signed
Only files built by GitHub Actions (`.github/workflows/release.yml`) from this public repository,
from a version tag `vX.Y`:

- `OhKey.exe` (64-bit and 32-bit), inside `OhKey-Changer_vX.Y-exe-x64.zip` / `-x86.zip`
- `OhKey-Setup-vX.Y.exe`

Nothing built on a personal computer is ever signed. The macOS build and the Python zip are not
covered by this policy.

## Team
| Role | People |
|---|---|
| Committers and reviewers | [Littlei3oy](https://github.com/Littlei3oy) |
| Approvers (each release signing request) | [Littlei3oy](https://github.com/Littlei3oy) |

Every account above uses two-factor authentication on GitHub and SignPath.

## Privacy
Oh!Key reads the keys you type only on your computer, to fix words typed in the wrong keyboard
layout. It never sends what you type anywhere.

It uses the network only for:
- **Update check:** at start and every 6 hours it asks GitHub
  (`api.github.com/repos/Littlei3oy/OhKey-Changer/releases/latest`) for the newest version.
  Turn it off: `UpdateSource=folder` in `OhKey.ini`.
- **Update:** when you click Update, it downloads the new Setup from GitHub Releases.
- **Report a wrong fix:** only when you choose it - it opens a GitHub issue page in your browser
  that you can read and edit before sending.
