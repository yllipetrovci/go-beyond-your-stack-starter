<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

import { useHealth } from './composables/useHealth'
import { ANALYSIS_KEY } from './composables/useProfileDraft'
import { loadJson } from './lib/storage'

const route = useRoute()
const { health, status, error, load } = useHealth()

// Re-read on every navigation, so a freshly built analysis shows up at once
// and the pill disappears while the journey itself is open.
const savedId = computed(() => {
  if (route.name === 'journey') return null
  return loadJson<number | null>(ANALYSIS_KEY, null)
})
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <RouterLink class="brand" to="/experience" aria-label="Bridgeform home">
        <span class="mark">B</span>
        <span class="wordmark">Bridgeform</span>
      </RouterLink>

      <p class="tagline">Terraform, in the stack you already know.</p>

      <div class="status">
        <RouterLink v-if="savedId" class="pill accent resume" to="/journey">
          Resume last journey →
        </RouterLink>
        <span
          v-if="status === 'ready' && health"
          class="pill"
          :class="{ accent: health.llm === 'configured' }"
        >
          <span class="dot" :class="health.llm === 'configured' ? 'ok' : 'idle'"></span>
          API connected · agent {{ health.llm === 'configured' ? 'ready' : 'offline' }}
        </span>
        <span v-else-if="status === 'loading'" class="pill">
          <span class="dot idle"></span>
          Connecting…
        </span>
        <button v-else class="pill retry" :title="error" @click="load">
          <span class="dot bad"></span>
          API offline · retry
        </button>
      </div>
    </header>

    <main class="content">
      <RouterView />
    </main>

    <footer class="foot">
      <span>Bridgeform · Vue 3 + FastAPI</span>
      <span>Curated bridges, deterministic maturity, agent with graceful fallback.</span>
    </footer>
  </div>
</template>

<style scoped>
.shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  flex-wrap: wrap;
  padding: 12px 24px;
  border-bottom: 1px solid var(--line);
  background: rgb(255 253 248 / 86%);
  backdrop-filter: blur(10px);
}

.brand {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -0.02em;
  text-decoration: none;
}

.mark {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border-radius: 9px;
  background: linear-gradient(135deg, var(--accent), #38BDF8);
  color: #FFFFFF;
  font-family: var(--serif);
  font-size: 16px;
  font-weight: 700;
}

.tagline {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
}

.status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
}

.dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--faint);
}

.dot.ok {
  background: var(--done);
}

.dot.idle {
  background: var(--brush);
}

.dot.bad {
  background: var(--danger);
}

.retry {
  cursor: pointer;
}

.content {
  flex: 1;
  width: min(1240px, 100%);
  margin: 0 auto;
  padding: 32px 24px 56px;
}

.foot {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
  padding: 14px 24px;
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 11px;
}

@media (max-width: 760px) {
  .topbar {
    padding: 12px 16px;
  }

  .tagline {
    display: none;
  }

  .content {
    padding: 24px 16px 44px;
  }
}
</style>
