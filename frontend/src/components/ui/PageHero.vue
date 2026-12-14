<script setup lang="ts">
withDefaults(
  defineProps<{
    eyebrow?: string
    title: string
    lede?: string
    size?: 'lg' | 'md'
  }>(),
  { size: 'lg' },
)
</script>

<template>
  <header class="hero" :class="size">
    <div class="copy">
      <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
      <h1 class="display">{{ title }}</h1>
      <p v-if="lede" class="lede">{{ lede }}</p>
      <slot />
    </div>
    <div v-if="$slots.aside" class="aside">
      <slot name="aside" />
    </div>
  </header>
</template>

<style scoped>
.hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-5);
  flex-wrap: wrap;
}

.copy {
  display: grid;
  gap: var(--space-2);
  max-width: 740px;
}

.lg h1 {
  font-size: clamp(34px, 5.5vw, 58px);
}

.md h1 {
  font-size: clamp(30px, 4.4vw, 50px);
}

.lede {
  margin: 0;
  max-width: 62ch;
  color: var(--muted);
  font-size: 15px;
}

.aside {
  display: flex;
  align-items: flex-end;
}
</style>
