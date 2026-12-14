<script setup lang="ts">
defineProps<{
  message: string
}>()
</script>

<template>
  <p class="empty">
    <slot>{{ message }}</slot>
  </p>
</template>

<style scoped>
.empty {
  margin: 0;
  padding: 18px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--muted);
  font-size: 12.5px;
  text-align: center;
}
</style>
