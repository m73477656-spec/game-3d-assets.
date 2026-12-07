# Ground Grassland — maintenance and updater verification

This note records the working release and verification procedure. Read it before changing the generator or updater.

## Repository details that must not be “corrected”

- Repository full name: `m73477656-spec/game-3d-assets.`
- The repository name ends with a literal period.
- Default branch: `main`.
- Generator: `Tools/Blender/generate_ground_soil.py`.
- Windows launcher: `Tools/Windows/RUN_GROUND_SOIL.bat`.
- Automated test: `.github/workflows/test-ground-grassland-updater.yml`.

The trailing period is significant. Standard GitHub checkout previously failed because the checkout path was interpreted incorrectly. Do not reintroduce a normal `actions/checkout` step without explicitly proving it works for this repository.

## Working download mechanism

Use the GitHub Contents API with the repository's period URL-encoded as `%2E`:

```text
https://api.github.com/repos/m73477656-spec/game-3d-assets%2E/contents/Tools/Blender/generate_ground_soil.py?ref=main
```

The request must:
- use `curl.exe --path-as-is` so the encoded period stays intact;
- send `Accept: application/vnd.github.raw+json`;
- use no-cache headers;
- check the HTTP status and curl exit code;
- validate the downloaded source/version before replacing the cached generator.

The current BAT already implements this mechanism using a PowerShell script stored as `-EncodedCommand`. Do not replace it with a simpler raw GitHub URL. A previous raw/CDN download returned stale version 2.4.0 even though the repository source had advanced to 2.4.1.

## Version-only control release (no generator changes)

When asked to publish a version-only test release:

1. Fetch the current generator from the repository's default branch with GitHub `fetch_file`. Record the current blob SHA.
2. Change only the `VERSION = "x.y.z"` line. Do not reformat the file or make any other edits.
3. Compare the old and new contents. The diff must contain exactly that one version-line change.
4. Update the file with GitHub `update_file`, passing the SHA obtained in step 1.
5. Confirm the new source in GitHub and confirm the version line.
6. The push should trigger the workflow below because the generator path is included in its path filter.

Never say a version-only release is complete until the GitHub source and diff have actually been checked.

## Real Windows updater test

Workflow file: `.github/workflows/test-ground-grassland-updater.yml`.

It runs on `windows-latest` and deliberately avoids checkout. It:
1. Downloads the current BAT and expected generator from the encoded-dot Contents API URL.
2. Extracts the single PowerShell `-EncodedCommand` directly from the BAT.
3. Executes that exact payload with `powershell.exe -NoProfile -ExecutionPolicy Bypass -EncodedCommand ...`.
4. Checks that the updater created the cached generator.
5. Compares the downloaded generator against the repository copy (normalizing CRLF/LF only).
6. Checks that the updater's output announces the exact repository version.
7. Prints a `PASS` line only after all checks pass.

For each release, inspect the latest Actions run and its job logs. A green badge alone is not enough: confirm the log contains the announced version and the final `PASS` message.

The successful 2.4.2 control test reported:

```text
Latest generator downloaded: VERSION = 2.4.2
PASS: BAT updater downloaded VERSION 2.4.2 and the downloaded file matches GitHub exactly.
```

Successful version 2.4.2 run: https://github.com/m73477656-spec/game-3d-assets./actions/runs/47879214708

Workflow runs: https://github.com/m73477656-spec/game-3d-assets./actions

## What the test proves — and what it does not

The Windows Actions test proves that the updater payload currently embedded in the repository BAT can run on a hosted Windows runner, download the current generator, announce the right version, and retrieve byte-for-byte identical source after line-ending normalization.

It does **not** prove that Blender generation ran successfully, nor that the user's individual PC has the same BAT/cache/network state. For local confirmation, the user runs the BAT and checks both lines:

```text
Latest generator downloaded: VERSION = x.y.z
[Ground Grassland] Generator version x.y.z
```

The local launcher uses this cache path:

```text
%LOCALAPPDATA%\GroundGrassland\generate_ground_soil.py
```

and writes output under:

```text
%USERPROFILE%\Documents\GroundGrassland\Materials-Textures\Ground_Grassland
```

## Important release rule

For a generator-only change or a version-only bump, do not ask the user to download a new BAT. The stable auto-updating launcher is designed to fetch the latest generator each run. A new BAT is needed only when the launcher/updater itself changes, or when the user's installed BAT is known to be an older broken launcher. Avoid repeated downloads; verify the repository BAT and updater test first.
