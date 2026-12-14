<script setup lang="ts">
withDefaults(
  defineProps<{
    message: string
    retryLabel?: string
    small?: boolean
  }>(),
  { retryLabel: 'Retry' },
)

const emit = defineEmits<{
  retry: []
}>()
</script>

<template>
  <div class="error" :class="{ small }" role="alert">
    <p>{{ message }}</p>
    <slot>
      <button class="btn" @click="emit('retry')">{{ retryLabel }}</button>
    </slot>
  </div>
</template>

<style scoped>
.error {
  display: grid;
  justify-items: start;
  gap: 10px;
  padding: 14px;
  border: 1px solid #FECACA;
  border-radius: var(--radius-sm);
  background: #FEF2F2;
  color: #991B1B;
  font-size: 13px;
}

.error.small {
  gap: 6px;
  padding: 10px;
  font-size: 12px;
}

.error p {
  margin: 0;
}
</style>
