# MultiGolem agent guide

## Before editing

- Check `gradle.properties` for the Minecraft target and loader versions. Read the relevant design and implementation notes in `docs/superpowers/` and the target's validation notes. [Minecraft 26.3 validation](docs/26.3-validation.md) records the checks and limits for the 26.3 port.
- Follow the source-set guides in `src/` and the [multiloader boundary rules](docs/multiloader/boundary-rules.md). Keep shared behavior in `src/common`, shared client code in `src/commonClient`, and loader wiring in the matching Fabric or NeoForge source set. Verify changed Minecraft APIs and mixin targets against the version you're building.

## Build and verify

- Use JDK 25 and install the texture generator dependencies with `python -m pip install -r requirements.txt`. On systems with only `python3`, use `python3 -m pip install -r requirements.txt` and set `PYTHON=python3` for Gradle. An activated virtual environment also supplies a `python` command.
- From the repository root, run `bash ./gradlew build` on Linux or `gradlew.bat build` on Windows (use `.\gradlew.bat build` in PowerShell). This builds both loaders and runs the repository's tests and verification gates. Use the [verification matrix](docs/multiloader/verification-matrix.md) to choose runtime checks and report their results separately from the build.
- New common `*Config.java` and `*Resolver.java` classes require matching `*Test.java` files in `src/test/java`.

## Handoff and release

- Follow the [release guide](docs/release.md) for release preparation, approval, publishing, and marketplace recovery.
- Record decisions, verified milestones, and pending work in the relevant feature or port notes. Use `CHANGELOG.md` for player-facing changes and `INTERNAL_CHANGELOG.md` for maintainer-facing changes.
- Get explicit authorization before pushing a `v*` tag or manually running a workflow that publishes or edits a live listing.
