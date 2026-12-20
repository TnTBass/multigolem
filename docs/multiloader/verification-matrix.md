# Multiloader Verification Matrix

## Build and automated checks

- Run from the repository root with JDK 25 and the Python dependencies listed in `requirements.txt`.
- Full verification builds both loader jars and runs the root verification gates. Run `bash ./gradlew build` on Linux or `.\gradlew.bat build` in PowerShell.
- For a focused JUnit run, use `:fabric:test`. The Fabric project runs the suite in `src/test/java`. NeoForge builds its own jar and has no separate configured JUnit suite.
- Run `checkCommonSourceSetsLoaderNeutral` for the shared import scan. The root build also runs `checkUnitTestCompanions`, which requires matching tests in `src/test/java` for common `*Config.java` and `*Resolver.java` classes.

## Runtime verification

- Smoke-test shared gameplay or client changes on both loaders. Exercise both loader paths for changes to networking, permissions, persistence, mixins, packaging, or Minecraft compatibility. For a loader-specific fix, exercise the affected loader and check the other loader if shared behavior changes.
- Use the [playtest checklist](../playtest-checklist.md) for gameplay scenarios and the loader-specific checks below for release prep. Record the loader, Minecraft version, whether the run used a development instance or packaged jar, and what was exercised.

### Fabric

- Jar metadata inspection: verify Fabric jar includes `fabric.mod.json`, Fabric mixin JSON files, icon assets, generated build metadata, Fabric entrypoints, and ModMenu entrypoint.
- Permissions default/provider override checks: verify tier create/heal nodes default to allowed, `multigolem.admin.bypass` defaults to false, provider denials are respected, and OP is not an implicit bypass.
- ModStatus payload checks: verify version/build payload fields, legacy/structured decode, timeout/state transitions, and mismatch display state.
- Server customizations payload checks: verify payload field order, defaults, limits, and client snapshot update/reset behavior.
- Vanilla-client compatibility: verify the server only sends custom payloads to clients that advertise support.
- Manual playtest checklist: run existing Fabric client/server checklist before release prep.
- Release-source checks: verify Fabric jar and sources jar names are loader-suffixed before publishing paths depend on them.

### NeoForge

- Jar metadata inspection: verify NeoForge jar includes `META-INF/neoforge.mods.toml`, NeoForge mixin declarations if present, icon assets, generated build metadata, and NeoForge entrypoints.
- Permissions default/provider override checks: verify registered NeoForge permission nodes match Fabric defaults unless an implementation-time API limitation is reviewed and documented.
- ModStatus payload checks: verify NeoForge version/build lookup feeds the same common payload contract.
- Server customizations payload checks: verify NeoForge transport preserves the common payload field contract and limits.
- Vanilla-client compatibility: verify NeoForge sends custom payloads only when the client supports them.
- Manual playtest checklist: run NeoForge singleplayer, dedicated server, vanilla-client fallback, permissions, ModStatus, customizations, save/load, marked eggs, and zombie golem scenarios before release prep.
- Release-source checks: verify NeoForge jar and sources jar names are loader-suffixed before publishing paths depend on them.
