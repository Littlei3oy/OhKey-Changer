# Code signing policy

**Status:** Windows files are not signed yet (Windows may show "Windows protected your PC" - click
More info > Run anyway). The rest of this page is how signing will work once Oh!Key has a certificate;
the build is prepared for [SignPath](https://about.signpath.io/).

## What is signed
Only files built by GitHub Actions (`.github/workflows/release.yml`) from this public repository,
from a version tag `vX.Y`:

- `OhKey.exe` (64-bit and 32-bit), inside `OhKey-Changer_vX.Y-exe-x64.zip` / `-x86.zip`
- `OhKey-Setup-vX.Y.exe`

Nothing built on a personal computer is ever signed. The macOS build and the Python zip are not
covered by this policy.

## How a release is made
1. The change is on `main` of this repository, with a new `VERSION`.
2. A version tag `vX.Y` starts GitHub Actions. It checks the tag against `VERSION`, runs the tests and
   builds everything on GitHub's own machines.
3. `OhKey.exe`, then the Setup that contains it, are sent to SignPath. An approver checks and approves
   each signing request by hand.
4. The signed files are checked and published on
   [Releases](https://github.com/Littlei3oy/OhKey-Changer/releases). If signing fails or is not
   approved, no files are published.

## Team
| Role | People |
|---|---|
| Authors (committers) and reviewers | [Littlei3oy](https://github.com/Littlei3oy) |
| Approvers (each release signing request) | [Littlei3oy](https://github.com/Littlei3oy) |

Changes from anyone else come as pull requests and are reviewed by a reviewer before they are merged.
Two-factor authentication is required on GitHub and SignPath for every account above.

## Privacy
Oh!Key reads the keys you type only on your computer, to fix words typed in the wrong keyboard
layout. What you type is not sent anywhere.
Logging is off by default; if you turn it on, the log stays on your computer.

It uses the network only for:
- **Update check:** at start, every 6 hours, when you open the Oh!Key window (at most every 10 minutes) and when you open Settings it asks GitHub
  (`api.github.com/repos/Littlei3oy/OhKey-Changer/releases/latest`) for the newest version.
  Turn it off: Settings > Updates > "Look for new versions by itself".
- **Update:** when you click Update, it downloads the new Setup from GitHub Releases
  and checks it against the SHA-256 GitHub gives for that file. If they differ, or GitHub gives none, the file is deleted and nothing runs.
- **v4.0 and older only:** "Report a wrong fix" in the right-click menu opens a GitHub issue page filled in with
  up to 15 recent wrong fixes from your log. It was taken out in v4.1.
- **Camera Viewer (off until you turn it on, not released yet):** it downloads go2rtc, a free open-source program (MIT licence), once from
  `github.com/AlexxIT/go2rtc` and checks its SHA-256. While its window is open, go2rtc asks Xiaomi for the key of your camera and takes the picture
  straight from the camera in your home. Pictures and passwords are never sent to us, and other computers cannot watch through yours.
- **Links:** contact links and web pages open in your browser only when you click them.

## Uninstall
Windows Settings > Apps > Oh!Key > Uninstall.
