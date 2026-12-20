# MultiGolem V1 Playtest Checklist

Run a Fabric server with this mod installed. Open a client and connect (modded or vanilla). Work through each row. A failed row blocks release.

## Creation

- [ ] Build T-pattern of copper blocks + carved pumpkin → copper golem spawns, 60 HP.
- [ ] Same with redstone blocks → redstone golem, 90 HP.
- [ ] Same with gold blocks → gold golem, 130 HP.
- [ ] Emerald → emerald golem, 200 HP.
- [ ] Diamond → diamond golem, 350 HP.
- [ ] Netherite → netherite golem, 600 HP.
- [ ] Iron blocks (vanilla) → iron golem, 100 HP. Vanilla behavior unchanged.
- [ ] Single copper block + pumpkin → vanilla copper golem (chest-bearer). MultiGolem does not interfere.
- [ ] Pumpkin on a single block (not in any recipe shape) → nothing happens (vanilla behavior).

## Combat baselines

- [ ] Copper golem vs zombie on Hard: copper survives ~10 zombie hits and kills the zombie in 2–4 swings.
- [ ] Netherite golem vs Warden: netherite wins 1v1 with HP to spare; kills warden in ~6 swings.

## Drops

- [ ] Kill each variant in creative; verify matching material drops (3–5 for most; 2–3 netherite scrap for netherite) plus 0–2 poppies.
- [ ] Kill a vanilla iron golem; verify vanilla 3–5 iron ingots + poppies.

## Healing

- [ ] Damage a copper golem; right-click with copper ingot → heals 25 HP, consumes 1 ingot.
- [ ] Damage a redstone golem; right-click with Redstone Dust → heals 25 HP, consumes 1 dust.
- [ ] Right-click redstone golem with iron ingot → no heal.
- [ ] Right-click copper golem with iron ingot → no heal.
- [ ] Right-click iron golem with copper ingot → no heal.
- [ ] Right-click iron golem with iron ingot → vanilla heal works.
- [ ] Set `allow_golem_healing: false` and restart. Re-test: no variant accepts heals; iron also rejects.

## Anger toggle

- [ ] Set `copper.anger_on_hit: false` and restart. Attack copper golem: takes damage but does not retaliate.
- [ ] Set back to `true`. Attack copper golem: retaliates as normal.

## Save/load and mod removal

- [ ] Save a world with one of each variant. Quit and rejoin. Verify each retains its variant and stats.
- [ ] Uninstall the mod. Load the world. Verify: server boots; all variant golems now appear as plain iron golems with 100 HP; HP of any over-100 entity is clamped. No crashes.
- [ ] Reinstall the mod. Load the world. Verify: variants are restored, stats recompute, drops work again.

## Config robustness

- [ ] Delete `config/multigolem.json`. Start server. Verify it's recreated with defaults.
- [ ] Corrupt the config file (replace contents with `{not json`). Start server. Verify: server starts, defaults used, file is NOT overwritten.
- [ ] Set `netherite.max_health: 100000`. Verify: warning logged, value clamped to 2048.

## Vanilla client compatibility

- [ ] Run the modded server. Connect with a vanilla MC 26.4.1 client.
- [ ] Verify the vanilla client doesn't get kicked at login.
- [ ] Have a modded player create a copper-variant golem on the same world; verify the vanilla client sees it as an iron golem (appearance) but reacts correctly to its stats (e.g., dies in copper-golem hit counts, drops copper ingots when killed).

---

# V2 — v0.2.0

## Textures (modded client)

- [ ] Copper golem displays with copper-tinted skin.
- [ ] Repeat for redstone, gold, emerald, diamond, netherite.
- [ ] Iron golem displays as vanilla (no change).

## Textures (vanilla client)

- [ ] Vanilla client connects to V2 server; sees all variants as iron golems.
- [ ] Modded player and vanilla player share the same world; modded sees colors, vanilla sees iron — no desync.

## Copper lightning heal

- [ ] Stand near copper golem in thunderstorm OR strike with channeling trident — golem takes no damage AND heals.
- [ ] Set `copper_lightning_heal_amount: 0` — lightning still doesn't damage, but no heal either.
- [ ] Set `copper_lightning_immune: false` — lightning damages normally.

## Gold speed + vanity

- [ ] Gold golem moves visibly faster than iron.
- [ ] Sprint-dust particles emit when gold golem walks.
- [ ] Sunlight-shine particle appears when gold golem is stationary outdoors during day.
- [ ] No shine particle indoors or at night.

## Emerald villager aura

- [ ] Damage emerald golem; stand near a villager; verify heal every 2s.
- [ ] Move villager out of 8-block range; heal stops.
- [ ] Wandering trader nearby with `emerald_count_wandering_traders: true` — heal proceeds.
- [ ] Zombie villager nearby — no heal triggered.
- [ ] Particle emits with each heal tick.

## Diamond lightning

- [ ] Approach diamond golem with creeper at 12 blocks → no zap (creeper in `ignored_target_types`).
- [ ] Approach with skeleton at 12 blocks → zap; verify cooldown timing (30–60s before next).
- [ ] Hit something with diamond golem when cooldown ready → swing summons lightning.
- [ ] Block line-of-sight with a wall — passive zap doesn't fire through wall.
- [ ] Lightning bolt hits diamond golem — no damage (self-immunity).
- [ ] **Bystander immunity (default targeting):** spawn two diamond golems with a hostile mob (e.g., skeleton) near both, within passive aura range. Diamond A zaps the hostile. Verify (a) bolt hits hostile, not bystander diamond B; (b) incidental AoE lightning doesn't damage diamond B (self-immunity); (c) diamond B's cooldown is not consumed or reset; (d) no chain reaction.
- [ ] **Direct-hit immunity (forced):** use `/summon lightning_bolt ~ ~ ~` directly on a diamond golem. Verify (a) no damage; (b) cooldown unchanged.
- [ ] **On-attack with dying target (strict):** hit a mob whose HP < diamond golem's per-swing damage; vanilla swing kills it; verify on-attack lightning does NOT fire and cooldown is NOT consumed.
- [ ] **On-attack with filtered target:** have diamond golem swing at a creeper (in `ignored_target_types`); verify cooldown is NOT consumed.
- [ ] Set `diamond_target_mode: BOSSES_ONLY`; restart; verify normal hostiles aren't zapped.

## Netherite fire/lava + ignite

- [ ] Netherite golem stands in lava — no damage.
- [ ] Hit by ghast fireball — no damage.
- [ ] Magma block — no damage.
- [ ] Hit a mob — mob catches fire for 5 seconds.
- [ ] Set `netherite_ignite_seconds: 0`; hit a mob; no fire is applied.
- [ ] Hit a vanilla fire-immune mob (blaze) — no fire effect, no error.
- [ ] **Hit another netherite-variant golem** — no fire effect on target (netherite ignite skips netherite-variant targets).
- *Lava-walking is not in V2 — no row for this release.*

## `ignored_target_types`

- [ ] Default: copper/redstone/gold/emerald/diamond/netherite ignore creepers in melee.
- [ ] Default: iron attacks creepers (vanilla behavior preserved).
- [ ] Set `iron.ignored_target_types: ["CREEPERS"]` → iron now ignores creepers too.
- [ ] Unknown value in list (`"DRAGONS_AND_CASTLES"`) → warning logged at startup, value dropped, other entries preserved.

## Save/load + migration

- [ ] V1 config (no V2 fields) loads into V2 server; defaults appear in file after first run.
- [ ] World with active diamond cooldown saved, server restarted — cooldown still active when world loads.
- [ ] V2 client connects to V1 server — variant textures don't appear (V1 doesn't sync the attachment), no crash, no errors logged.

## Vanilla parity preserved

- [ ] Existing V1 playtest checklist (all rows) still passes — V2 adds, doesn't break.

---

# V3 — village natural spawns

## Village variant rolls

- [ ] Set `village_spawning.weights` to `{"iron":0,"copper":1,"redstone":0,"gold":0,"emerald":0,"diamond":0,"netherite":0}`. Trigger a villager-called golem spawn. Copper variant spawns.
- [ ] Repeat forced one-at-a-time weights for Redstone, Gold, Emerald, Diamond, and Netherite. Each target variant can spawn from villagers.
- [ ] Set `netherite: 1` and all other recognized weights to `0`. Villagers can spawn Netherite.
- [ ] Restore default weights. Over repeated village spawns, Iron, Copper, Redstone, Gold, Emerald, and Diamond are possible outcomes; Diamond is rare and Netherite does not spawn unless configured.

## V2 behavior on village-spawned variants

- [ ] Village-spawned non-iron variant starts at configured full health.
- [ ] Textures render correctly on a modded client.
- [ ] Healing with the matching ingot works.
- [ ] Variant-specific drops use the village-spawned variant.
- [ ] Copper lightning heal works.
- [ ] Redstone overcharge and death pulse work.
- [ ] Gold speed and particles work.
- [ ] Emerald villager aura works.
- [ ] Diamond lightning behavior works.
- [ ] Netherite fire immunity and configured ignite behavior work.
- [ ] Set `village_spawning.weights.netherite` to `1` and all other village weights to `0`.
- [ ] Set `netherite_ignite_seconds: 2` and `netherite_village_ignite_seconds: 0`.
- [ ] Trigger villager-called Netherite spawn; hit mob; no fire.
- [ ] Spawn/build Netherite via non-village path; hit mob; fire for 2 seconds.
- [ ] Existing/legacy Netherite golems with no stored origin use base `netherite_ignite_seconds`.
- [ ] `ignored_target_types` applies.
- [ ] `anger_on_hit` applies.

## Scope and config negatives

- [ ] Village-spawned variants are natural defenders, not player-created golems.
- [ ] Existing golems do not change after upgrading to V3.
- [ ] `village_spawning.enabled: false` leaves villager-called spawns as Iron.
- [ ] Fully explicit all-zero weights leave villager-called spawns as Iron.
- [ ] Unmarked vanilla mob spawner iron golems do not roll variants.
- [ ] Unmarked vanilla spawn egg iron golems do not roll variants.
- [ ] Command-spawned iron golems do not roll variants.
- [ ] Malformed `weights` falls back to defaults and logs a warning.

---

# V3.1 - permissions

## Creation permissions

- [ ] With no LuckPerms or permissions provider installed, player-built Diamond and Netherite MultiGolem T-patterns still spawn normally.
- [ ] Denying `multigolem.create.redstone` prevents a player-built Redstone MultiGolem T-pattern from spawning.
- [ ] Denied Redstone creation leaves all T-pattern blocks intact.
- [ ] Denying `multigolem.create.diamond` prevents a player-built Diamond MultiGolem T-pattern from spawning.
- [ ] Denied Diamond creation leaves all T-pattern blocks intact.
- [ ] Denied Diamond creation shows `You do not have permission to create a Diamond golem.`
- [ ] Granting `multigolem.create.diamond` allows Diamond T-pattern creation.
- [ ] `multigolem.admin.bypass` allows Diamond creation even when `multigolem.create.diamond` is denied.
- [ ] Vanilla Iron golem T-pattern creation is unchanged and has no MultiGolem creation permission node.

## Healing permissions

- [ ] With no LuckPerms or permissions provider installed, ingot-based healing still works normally.
- [ ] Denying `multigolem.heal.redstone` prevents Redstone Golem healing with Redstone Dust.
- [ ] Denied Redstone healing does not consume Redstone Dust.
- [ ] Denying `multigolem.heal.netherite` prevents Netherite golem healing.
- [ ] Denied Netherite healing does not consume the netherite ingot.
- [ ] Denied Netherite healing does not play vanilla repair feedback.
- [ ] Denied Netherite healing shows `You do not have permission to heal a Netherite golem.`
- [ ] Granting `multigolem.heal.netherite` allows Netherite healing.
- [ ] Denying `multigolem.heal.iron` prevents vanilla Iron golem iron-ingot healing.
- [ ] `multigolem.admin.bypass` allows healing even when the tier-specific heal node is denied.

## Scope negatives

- [ ] Village natural spawns are not permission-gated.
- [ ] Command-spawned golems are not permission-gated.
- [ ] Unmarked vanilla spawn egg golems are not permission-gated.
- [ ] Unmarked vanilla mob spawner golems are not permission-gated.
- [ ] Existing golems, drops, stats, abilities, targeting, and anger behavior are unchanged.

---

# V4 - marked spawn eggs

## Spawn egg behavior

- [ ] Unmarked vanilla iron golem spawn egg still spawns a vanilla-owned iron golem.
- [ ] Copper Golem Spawn Egg spawns a copper MultiGolem `IronGolem`.
- [ ] Redstone Golem Spawn Egg spawns a redstone MultiGolem `IronGolem`.
- [ ] Gold Golem Spawn Egg spawns a gold MultiGolem `IronGolem`.
- [ ] Emerald Golem Spawn Egg spawns an emerald MultiGolem `IronGolem`.
- [ ] Diamond Golem Spawn Egg spawns a diamond MultiGolem `IronGolem`.
- [ ] Netherite Golem Spawn Egg spawns a netherite MultiGolem `IronGolem`.
- [ ] Zombie Golem Spawn Egg spawns a zombie MultiGolem `IronGolem` and it is immediately hostile.
- [ ] Denied normal marked egg use does not consume the egg.
- [ ] Denied normal marked egg use may arm-swing; overlay denial feedback appears and no golem spawns.
- [ ] Egg-spawned MultiGolem variants are not player-created.

## Creative tab and client fallback

- [ ] Creative tab entries appear in an integrated modded client.
- [ ] Creative tab entries appear for a modded client connected to a modded dedicated server.
- [ ] Vanilla client fallback behavior is acceptable and no registry-sync-breaking entries are introduced.
- [ ] Vanilla client shows the vanilla iron golem spawn egg icon for marked stacks with no missing-texture error.
- [ ] Exact `minecraft:custom_data` model selection works for every variant.
- [ ] The stack factory is the sole writer to spawn egg `minecraft:custom_data`.

## Spawners

- [ ] Denied spawner configuration leaves the spawner unchanged and does not consume the egg.
- [ ] Allowed marked egg use on a spawner configures the matching MultiGolem variant.
- [ ] Redstone Golem Spawn Egg configures a spawner that spawns Redstone Golems with attachment/stats.
- [ ] Unmarked vanilla iron golem spawn egg clears any previous MultiGolem spawner marker and remains vanilla-owned.
- [ ] Spawner-spawned variants get attachment/stats and are not player-created.
- [ ] Zombie Golem spawner spawns are immediately hostile.
- [ ] Spawner thread-local cleanup cannot leak across spawn attempts.

---

# Zombie Golem - hostile corrupted golems

## Creation and healing

- [ ] Mossy Cobblestone T-pattern + carved pumpkin spawns a Zombie Golem.
- [ ] Player-built Zombie Golem immediately attacks the creator.
- [ ] Denied `multigolem.create.zombie` leaves all T-pattern blocks intact and no Zombie Golem spawns.
- [ ] Damaged Zombie Golem heals with Rotten Flesh and checks `multigolem.heal.zombie`.
- [ ] Full-health Zombie Golem plus Rotten Flesh is a no-op before permission checks.
- [ ] Damaged Zombie Golem does not heal from Iron Ingot through vanilla fallback.
- [ ] Denied `multigolem.heal.zombie` does not consume Rotten Flesh.

## Combat and conversion

- [ ] Zombie Golem player hit applies Hunger, Nausea, and Poison defaults.
- [ ] Disabled Hunger, Nausea, and Poison effects are skipped independently.
- [ ] Villager hit converts to zombie villager and takes no normal damage.
- [ ] Failed villager conversion roll deals no normal damage.
- [ ] Wandering trader hit converts to zombie villager and takes no normal damage.
- [ ] Failed wandering trader conversion roll deals no normal damage.
- [ ] Trader llamas are ignored.
- [ ] Zombie Golems ignore zombies and zombie villagers.
- [ ] Converted zombie villagers do not attack the Zombie Golem that converted them.
- [ ] Adult villagers convert into adult zombie villagers; baby villagers convert into baby zombie villagers.
- [ ] Zombie Golems ignore other Zombie Golems.
- [ ] Zombie Golems fight vanilla Iron Golems and non-zombie MultiGolems.
- [ ] Vanilla Iron Golems and non-zombie MultiGolems can fight Zombie Golems.

## Zombie-village maintenance

- [ ] One zombie villager qualifies a village-area scan.
- [ ] Regular zombies alone never qualify.
- [ ] One zombie villager plus three regular zombies can reach the default max desired count.
- [ ] Default max is 2 Zombie Golems per qualifying village area.
- [ ] Current live Zombie Golem count is checked before every maintenance spawn attempt.
- [ ] `max_zombie_golems_per_village = 0` disables maintenance spawning while craft and egg paths still work.

---

# Redstone Golem - emergency-control defender

## Creation and healing

- [ ] Redstone Block T-pattern + carved pumpkin spawns a Redstone Golem at 90 HP.
- [ ] Damaged Redstone Golem heals with Redstone Dust and checks `multigolem.heal.redstone`.
- [ ] Denied `multigolem.create.redstone` leaves all T-pattern blocks intact and no Redstone Golem spawns.
- [ ] Denied `multigolem.heal.redstone` does not consume Redstone Dust.
- [ ] Redstone Golem Spawn Egg spawns a redstone MultiGolem `IronGolem`.
- [ ] Redstone Golem Spawn Egg configures a spawner that spawns Redstone Golems.

## Overcharge

- [ ] Force a Redstone Golem to at or below 25% health; overcharge starts.
- [ ] While overcharged, attacks are boosted and Resistance II is applied.
- [ ] While overcharged, movement speed does not increase.
- [ ] Heal above the threshold while active; the active overcharge continues until expiry.
- [ ] After expiry, cooldown prevents immediate retrigger.
- [ ] Heal above the threshold, wait out cooldown, then damage back to 25% or below; overcharge can trigger again.
- [ ] Save/reload during active overcharge or cooldown; state persists and does not retrigger incorrectly.

## Death pulse and combat filtering

- [ ] Kill a Redstone Golem; hostiles within 8 blocks receive Slowness X for 6 seconds.
- [ ] Death pulse skips players, villagers, wandering traders, Iron Golems, non-zombie MultiGolems, Redstone Golems, and creepers by default.
- [ ] Zombie Golems are affected by the Redstone death pulse.
- [ ] Redstone Golems and Zombie Golems can fight each other.
- [ ] Fabric and NeoForge behavior match for creation, healing, overcharge, cooldown, death pulse, and filtering.
