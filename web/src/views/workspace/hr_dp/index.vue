<!-- 人力行政部工作台（骨架占位页） -->
<template>
  <div class="art-full-height hr-dp-placeholder">
    <header class="page-header">
      <div>
        <span class="page-eyebrow">HR Operations</span>
        <h1>{{ $t('menus.workspace.hr_dp') }}</h1>
        <p>功能开发中</p>
      </div>
    </header>

    <ElCard shadow="never" class="placeholder-card">
      <ElEmpty :image-size="140" :description="$t('menus.workspace.hr_dp')" />
    </ElCard>
  </div>
</template>

<script setup lang="ts">
  defineOptions({ name: 'HrDpWorkbench' })
</script>

<style lang="scss" scoped>
  .hr-dp-placeholder {
    padding: 20px;

    .page-header {
      margin-bottom: 20px;

      .page-eyebrow {
        font-size: 12px;
        letter-spacing: 1px;
        color: var(--el-color-primary);
        text-transform: uppercase;
      }

      h1 {
        margin: 8px 0;
        font-size: 24px;
        font-weight: 500;
        color: var(--art-text-gray-900);
      }

      p {
        font-size: 14px;
        color: var(--art-text-gray-600);
      }
    }

    .placeholder-card {
      :deep(.el-empty) {
        padding: 80px 0;
      }
    }
  }
</style>
