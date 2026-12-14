<script setup lang="ts">
withDefaults(
  defineProps<{
    rows?: number
    title?: boolean
  }>(),
  { rows: 3 },
)
</script>

<template>
  <div class="skeleton" aria-label="Loading">
    <span v-if="title" class="head"></span>
    <span v-for="row in rows" :key="row" class="line" :style="{ width: `${100 - row * 12}%` }"></span>
  </div>
</template>

<style scoped>
.skeleton {
  display: grid;
  gap: 8px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.head {
  width: 55%;
  height: 22px;
  border-radius: 7px;
}

.line {
  height: 12px;
  border-radius: 6px;
}

.head,
.line {
  background: linear-gradient(90deg, var(--paper-2), var(--bg-2), var(--paper-2));
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}
</style>
