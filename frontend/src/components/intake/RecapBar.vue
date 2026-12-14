<script setup lang="ts">
import { RouterLink } from 'vue-router'

defineProps<{
  summary: string
}>()
</script>

<template>
  <section class="recap">
    <div class="copy">
      <p class="eyebrow">Your experience</p>
      <p class="text">{{ summary }}</p>
    </div>
    <RouterLink class="edit" to="/experience">Edit</RouterLink>
  </section>
</template>

<style scoped>
.recap {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-3);
  padding: 14px 16px;
  border: 1px solid #BFDBFE;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
}

.copy {
  display: grid;
  gap: 4px;
}

.text {
  margin: 0;
  color: var(--ink-soft);
  font-size: 12.5px;
  line-height: 1.5;
}

.edit {
  color: var(--accent);
  font-size: 12px;
  font-weight: 600;
  text-decoration: none;
}
</style>
