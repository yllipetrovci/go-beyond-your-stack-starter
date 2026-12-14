<script setup lang="ts">
import type { AnalysisConcept } from '../../types/analysis'

defineProps<{
  concept: AnalysisConcept | null
  stackLabel: string
  queue: AnalysisConcept[]
}>()

const emit = defineEmits<{
  open: [concept: AnalysisConcept]
}>()
</script>

<template>
  <section v-if="concept" class="card upnext" aria-label="Up next">
    <p class="eyebrow">Up next · continue learning</p>
    <h2>{{ concept.title }}</h2>
    <p class="idea">{{ concept.idea }}</p>
    <div class="meta">
      <span class="pill accent">{{ concept.code }}</span>
      <span class="muted small">~{{ concept.effort_minutes }} min</span>
      <span v-if="concept.anchor_label" class="muted small anchor">
        {{ stackLabel }}: {{ concept.anchor_label }}
      </span>
    </div>
    <button class="btn primary wide" @click="emit('open', concept)">
      Continue lesson →
    </button>
    <p class="rule">You will read the bridge, then pass a short check to unlock progress.</p>
    <div v-if="queue.length" class="queue">
      <p class="eyebrow small">After this</p>
      <ol>
        <li v-for="item in queue.slice(0, 3)" :key="item.code">
          <button class="q" @click="emit('open', item)">
            <span>{{ item.title }}</span><em>~{{ item.effort_minutes }}m</em>
          </button>
        </li>
      </ol>
    </div>
  </section>

  <section v-else class="card upnext" aria-label="Course complete">
    <p class="eyebrow">Course complete</p>
    <h2>Every lesson is mastered.</h2>
    <p class="muted">Review any lesson below, or start a new journey with another goal.</p>
  </section>
</template>

<style scoped>
.upnext {
  display: grid;
  gap: 8px;
  padding: var(--space-4);
  border-color: #BFDBFE;
  background: linear-gradient(160deg, var(--paper) 0%, var(--accent-soft) 180%);
}

.upnext h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: 21px;
  font-weight: 500;
  line-height: 1.2;
}

.idea {
  margin: 0;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.5;
}

.meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.small {
  font-size: 11.5px;
}

.anchor {
  overflow: hidden;
  max-width: 100%;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wide {
  width: 100%;
  margin-top: 4px;
}

.rule {
  margin: 0;
  color: var(--faint);
  font-size: 11px;
}

.queue {
  display: grid;
  gap: 6px;
  margin-top: 4px;
  padding-top: var(--space-3);
  border-top: 1px solid var(--line);
}

.eyebrow.small {
  font-size: 10px;
}

.queue ol {
  display: grid;
  gap: 4px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.q {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 7px 9px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: rgb(255 255 255 / 70%);
  font-size: 12px;
  text-align: left;
}

.q:hover {
  border-color: var(--accent);
}

.q em {
  flex: 0 0 auto;
  color: var(--faint);
  font-style: normal;
  font-size: 11px;
}
</style>
