package dev.charles.multigolem.mixin;

import dev.charles.multigolem.GolemVariant;
import dev.charles.multigolem.MultiGolem;
import dev.charles.multigolem.identity.GolemIdentity;
import dev.charles.multigolem.permissions.MultiGolemPermissions;
import dev.charles.multigolem.spawn.GolemAvailabilityGuards;
import dev.charles.multigolem.spawn.SpawnEggStacks;
import dev.charles.multigolem.spawn.SpawnEggVariantSpawner;
import dev.charles.multigolem.spawn.SpawnerVariantMarker;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BaseSpawner;
import net.minecraft.world.level.SpawnData;
import net.minecraft.world.level.block.entity.SpawnerBlockEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.Optional;

@Mixin(SpawnEggItem.class)
public abstract class SpawnEggItemMixin {
    @Inject(
        method = "useOn(Lnet/minecraft/world/item/context/UseOnContext;)Lnet/minecraft/world/InteractionResult;",
        at = {
            @At(value = "INVOKE",
                target = "Lnet/minecraft/world/level/Spawner;setEntityId(Lnet/minecraft/world/entity/EntityType;Lnet/minecraft/util/RandomSource;)V"),
            @At(value = "INVOKE",
                target = "Lnet/minecraft/world/level/Spawner;setEntityData(Lnet/minecraft/world/item/component/TypedEntityData;Lnet/minecraft/util/RandomSource;)V")
        },
        require = 2,
        cancellable = true
    )
    private void multigolem$denyMarkedSpawnerUse(UseOnContext context, CallbackInfoReturnable<InteractionResult> cir) {
        Optional<GolemIdentity> identity = SpawnEggStacks.identityFrom(context.getItemInHand());
        if (identity.isEmpty()) {
            return;
        }

        if (!(context.getPlayer() instanceof ServerPlayer player)) {
            cir.setReturnValue(InteractionResult.FAIL);
            cir.cancel();
            return;
        }

        GolemIdentity requested = identity.get();
        GolemVariant variant = requested.variant();
        if (!GolemAvailabilityGuards.canCreate(MultiGolem.config(), requested)) {
            MultiGolemPermissions.sendCreateDenied(player, variant);
            cir.setReturnValue(InteractionResult.FAIL);
            cir.cancel();
            return;
        }

        if (!MultiGolemPermissions.canCreate(player, variant)) {
            MultiGolemPermissions.sendCreateDenied(player, variant);
            cir.setReturnValue(InteractionResult.FAIL);
            cir.cancel();
        }
    }

    @Inject(
        method = "useOn(Lnet/minecraft/world/item/context/UseOnContext;)Lnet/minecraft/world/InteractionResult;",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;sendBlockUpdated(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/block/state/BlockState;I)V"
        )
    )
    private void multigolem$markSpawnerSpawnData(UseOnContext context, CallbackInfoReturnable<InteractionResult> cir) {
        if (!(context.getLevel().getBlockEntity(context.getClickedPos()) instanceof SpawnerBlockEntity blockEntity)) {
            return;
        }

        BaseSpawner spawner = blockEntity.getSpawner();
        SpawnData data = ((BaseSpawnerAccessor) spawner).multigolem$getNextSpawnData();
        if (data == null) {
            return;
        }

        Optional<GolemIdentity> identity = SpawnEggStacks.identityFrom(context.getItemInHand());
        if (identity.isPresent()) {
            // Both vanilla spawner mutations finish before the block update is sent.
            SpawnerVariantMarker.writeIdentity(data.getEntityToSpawn(), identity.get());
        } else if (SpawnEggItem.spawnsEntity(context.getItemInHand(), EntityTypes.IRON_GOLEM)) {
            SpawnerVariantMarker.clear(data.getEntityToSpawn());
        }
    }

    @Redirect(
        method = "spawnMob(Lnet/minecraft/world/entity/EntityType;Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/core/BlockPos;ZZ)Lnet/minecraft/world/InteractionResult;",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/world/entity/EntityType;spawn(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/entity/EntitySpawnReason;ZZ)Lnet/minecraft/world/entity/Entity;"
        )
    )
    private static Entity multigolem$spawnMarkedVariantOrVanilla(
        EntityType<?> type,
        ServerLevel level,
        ItemStack stack,
        LivingEntity user,
        BlockPos pos,
        EntitySpawnReason reason,
        boolean alignPosition,
        boolean invertY
    ) {
        return SpawnEggVariantSpawner.spawnMarkedOrVanilla(type, level, stack, user, pos, reason, alignPosition, invertY);
    }
}
