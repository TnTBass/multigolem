# MultiGolem release guide

## Local Linux build

Use JDK 25 and install the texture generator dependencies in a dedicated Python virtual environment. PowerShell 7 is needed for the CurseForge metadata test. Run from the repository root with `JAVA_HOME` set to your JDK.

```bash
python3 -m venv .gradle/release-venv
source .gradle/release-venv/bin/activate
export PATH="$JAVA_HOME/bin:$PATH"
python -m pip install -r requirements.txt
bash ./gradlew build
```

The full build generates textures, builds both loaders, runs the Fabric project’s JUnit suite from `src/test/java`, and runs the root verification gates. For a focused JUnit run, use `bash ./gradlew :fabric:test`. NeoForge coverage comprises compilation, packaging, shared behavior exercised by the Fabric JUnit suite, and the manual NeoForge checks below.

## Release prep and version

1. Choose the patch, minor, or major version and set `mod_version` in `gradle.properties`. Keep the `<major>.<minor>.<patch>+mc<minecraft-version>` format, such as `0.8.2+mc26.3`. The release tag prepends `v`.
2. Move approved player-facing entries from `CHANGELOG.md` under the new version heading. A dated heading such as `## 0.8.2+mc26.3 — 2026-09-21` works. Keep maintainer notes in `INTERNAL_CHANGELOG.md`.
3. Run these commands from the release candidate with its version set in `gradle.properties`. Their output is the exact notes preview for GitHub, Fabric marketplaces, and NeoForge marketplaces, respectively.

   ```bash
   version=$(sed -n 's/^mod_version=//p' gradle.properties)
   python scripts/extract-changelog-section.py --section "$version"
   python scripts/extract-changelog-section.py --section "$version" --loader fabric
   python scripts/extract-changelog-section.py --section "$version" --loader neoforge
   ```

   Both marketplaces start with the public notes and automatically tailor the standard “Updated compatibility to Minecraft … for Fabric and NeoForge.” bullet. When a loader needs different copy, commit the complete notes for that loader in `changelogs/<version>/fabric.md` or `changelogs/<version>/neoforge.md`. Use the full version without the leading `v`. The public section is required even when both overrides exist, and a present override must contain non-whitespace text. Run all three previews to validate the candidate.

### How the changelog gate detects changes

`checkChangelog` combines paths changed since the merge base with `BASE_REF`, `GITHUB_BASE_REF`, or `main` (in that order, preferring the matching `origin/` ref), plus staged, unstaged, and untracked paths. It falls back to the root commit when no merge base is available. It skips Dependabot actors and branches and ignores generated entity and item texture PNG changes in the unstaged diff. Changes to loader or shared source sets, Gradle build configuration, workflows, or the README require a changed changelog file. The public-facing rule specifically requires `CHANGELOG.md` for changes in the common or Fabric source sets or the README. At least one changed changelog file must contain an Unreleased bullet or a versioned heading. A separate style gate checks the public Unreleased notes on ordinary builds and the matching version on tag builds. Release notes extraction also requires the exact release section to be non-empty.

## Verify both packaged jars

1. Run the full build from the release candidate. For release workflow changes, also run the publishing source check, Python fixtures, and CurseForge metadata test.

   ```bash
   python scripts/check-multiloader-release-sources.py
   for test_script in scripts/test-*.py; do python "$test_script" || exit 1; done
   pwsh -NoProfile -File scripts/test-upload-curseforge.ps1
   ```

2. Inspect the two primary jars using the [verification matrix](multiloader/verification-matrix.md). Use the exact packaged `fabric/build/libs/multigolem-fabric-<version>.jar` and `neoforge/build/libs/multigolem-neoforge-<version>.jar` in separate client and dedicated server instances for the target Minecraft version. GitHub Releases also carry both matching `-sources.jar` files.
3. Exercise both loader paths with the [playtest checklist](playtest-checklist.md). Check startup, creation, healing, variant abilities and drops, permissions, marked spawn eggs and spawners, and saved golems across reloads. With a modded client, check variant rendering, ModStatus, server customizations, and Golempedia. Connect an unmodded client to each modded server to verify the iron golem rendering fallback and server-side gameplay, including creation, stats, and drops. Use the [verification matrix](multiloader/verification-matrix.md#runtime-verification) for loader-specific coverage.
4. Record the exact commit, Minecraft and loader versions, jar filenames, automated results, and each runtime scenario that actually ran, including deferred or blocked checks, in the relevant port or feature handoff. Identify development runs as such.

## Approval and publishing

Send Tyler the exact public and applicable loader-specific notes, candidate commit, and verification results. Wait for explicit approval before pushing the release commit or tag, or manually publishing. If the candidate changes, reverify the new commit and send the updated notes and results for approval.

After approval, publish the verified commit by pushing it and its `v<version>` tag. The [tag release workflow](../.github/workflows/release.yml) checks out that tag, runs the full build and CurseForge metadata test, validates the four artifacts and all three notes previews, creates the GitHub Release, and uploads both primary jars to Modrinth and CurseForge.

Check each loader on [GitHub Releases](https://github.com/TnTBass/multigolem/releases), [Modrinth](https://modrinth.com/mod/multigolem/versions), and [CurseForge](https://www.curseforge.com/minecraft/mc-mods/multigolem/files). Verify the expected version, exact jar name, loader, Minecraft target, dependencies, and notes where each destination shows them. Confirm both sources jars are attached on GitHub and record the resulting links.

## Retry one marketplace upload

If a marketplace job fails, check both listings for the selected version and loader, including any pending entry, before deciding which upload is missing. After Tyler approves the specific retry, use the [retry marketplace upload workflow](../.github/workflows/retry-marketplace.yml) on the default branch. Enter the existing GitHub Release tag and select one marketplace and one loader. [GitHub workflow dispatch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)

The retry reads notes at the release tag and downloads that loader’s exact primary jar from the GitHub Release. It performs a single marketplace upload with the original artifact. If GitHub lacks that asset, stop and resolve the missing original artifact before retrying. Verify the recovered listing and record its link. For another missing upload, repeat only for that loader and destination.

Use the separate [Modrinth metadata](../.github/workflows/update-modrinth-metadata.yml), [Modrinth listing](../.github/workflows/sync-modrinth-listing.yml), and [CurseForge changelog](../.github/workflows/update-curseforge-changelog.yml) workflows for edits to existing listings or files, with approval for those live edits.
