<script setup lang="ts">
defineProps<{
  stackLabel: string
  summary: string
}>()
</script>

<template>
  <section class="card summary">
    <p class="eyebrow">Your experience, written down</p>
    <p class="title">{{ stackLabel }}</p>
    <p class="bio">{{ summary }}</p>
    <hr />
    <ul class="checklist">
      <li><span>✓</span> Becomes the description on your profile</li>
      <li><span>✓</span> Sets your starting maturity per concept</li>
      <li><span>✓</span> Personalizes the agent's explanations</li>
    </ul>
  </section>
</template>

<style scoped>
.summary {
  display: grid;
  gap: 5px;
  padding: var(--space-4);
}

.title {
  margin: 2px 0 0;
  font-family: var(--serif);
  font-size: 20px;
}

.bio {
  margin: 4px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.55;
}

.checklist {
  display: grid;
  gap: 7px;
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  color: var(--muted);
  font-size: 12px;
}

.checklist span {
  margin-right: 5px;
  color: var(--done);
  font-weight: 700;
}
</style>
