<script setup lang="ts">
withDefaults(
  defineProps<{
    value: string | number
    label: string
    tone?: 'default' | 'accent' | 'done' | 'brush' | 'learn'
  }>(),
  { tone: 'default' },
)
</script>

<template>
  <div class="stat">
    <b :class="tone">{{ value }}</b>
    <span>{{ label }}</span>
  </div>
</template>

<style scoped>
.stat {
  display: grid;
  gap: 1px;
}

.stat b {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.stat b.accent {
  color: var(--accent);
}

.stat b.done {
  color: var(--done);
}

.stat b.brush {
  color: var(--brush);
}

.stat b.learn {
  color: var(--learn);
}

.stat span {
  color: var(--faint);
  font-size: 10px;
  letter-spacing: 0.07em;
  text-transform: uppercase;
}
</style>
