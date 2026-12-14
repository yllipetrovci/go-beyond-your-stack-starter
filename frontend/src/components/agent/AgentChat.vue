<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'

import { agentChat, agentChatStream, ApiError, deleteConversation, listConversations, resumeConversation } from '../../api/client'
import type { ChatSession, ChatTurn } from '../../types/agent'
import type { AnalysisConcept } from '../../types/analysis'
import { sanitizeSvg } from '../../lib/sanitizeSvg'
import ErrorNotice from '../ui/ErrorNotice.vue'

const props = defineProps<{
  open: boolean
  analysisId: number
  stackLabel: string
  concept: AnalysisConcept | null
}>()

const emit = defineEmits<{
  close: []
}>()

const turns = ref<ChatTurn[]>([])
const input = ref('')
const sending = ref(false)
const statusMessage = ref('Talking to the model…')
const error = ref('')
const conversationId = ref<string | null>(null)
const compactedNote = ref(false)
const revealed = ref<Set<number>>(new Set())
const followups = ref<string[]>([])
const lastSent = ref('')
const scroller = ref<HTMLElement | null>(null)
const sessions = ref<ChatSession[]>([])
const showSessions = ref(false)

const scopeKey = computed(() => props.concept?.code ?? 'all')
const storageKey = computed(() => `bridgeform.chat.${props.analysisId}.${scopeKey.value}`)
// Server filters by concept; 'global' selects unscoped (assistant-home) sessions.
const scopeFilter = computed(() => props.concept?.code ?? 'global')

const starters = computed(() =>
  props.concept
    ? [
        `Explain ${props.concept.title} simply`,
        `Draw ${props.concept.title} as a diagram`,
        'Why does this matter for my goal?',
      ]
    : [
        'What should I learn first?',
        'Draw the Terraform lifecycle',
        'VPC vs subnet — what is the difference?',
      ],
)

const drawHint = computed(() =>
  props.concept
    ? `Draw ${props.concept.title} as a diagram`
    : 'Draw the Terraform lifecycle',
)

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      error.value = ''
      showSessions.value = false
      if (turns.value.length === 0) void restore()
      void loadSessions()
      void nextTick(() => scrollDown())
    }
  },
)

watch(
  () => [props.analysisId, scopeKey.value],
  () => {
    turns.value = []
    followups.value = []
    conversationId.value = null
    compactedNote.value = false
    revealed.value = new Set()
    sessions.value = []
    showSessions.value = false
    if (props.open) {
      void restore()
      void loadSessions()
    }
  },
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.open) emit('close')
}

function loadStoredId(): string | null {
  try {
    return window.localStorage.getItem(storageKey.value)
  } catch {
    return null
  }
}

function storeId(id: string): void {
  try {
    window.localStorage.setItem(storageKey.value, id)
  } catch {
    // Private mode: conversation simply won't resume. Chat still works.
  }
}

async function restore(): Promise<void> {
  const stored = loadStoredId()
  if (!stored) {
    greet()
    return
  }
  try {
    const resumed = await resumeConversation(stored)
    conversationId.value = resumed.conversation_id
    turns.value = resumed.history
    followups.value = resumed.suggested_followups
    if (turns.value.length === 0) greet()
  } catch {
    greet()
  }
}

function greet(): void {
  const scope = props.concept ? ` about **${props.concept.title}**` : ''
  turns.value = [
    {
      role: 'assistant',
      content: `Hi! Ask me anything${scope} — ideas, comparisons, what to learn next. Just say “draw it” when you want a diagram you can open in draw.io.`,
      diagram: null,
      quiz: null,
    },
  ]
  followups.value = [...starters.value]
}

async function loadSessions(): Promise<void> {
  try {
    const response = await listConversations(props.analysisId, scopeFilter.value)
    sessions.value = response.conversations
  } catch {
    sessions.value = []
  }
}

function newChat(): void {
  conversationId.value = null
  try {
    window.localStorage.removeItem(storageKey.value)
  } catch {
    // Private mode: nothing stored anyway.
  }
  compactedNote.value = false
  revealed.value = new Set()
  error.value = ''
  showSessions.value = false
  greet()
  void loadSessions()
  void nextTick(() => scrollDown())
}

async function openSession(id: string): Promise<void> {
  error.value = ''
  try {
    const resumed = await resumeConversation(id)
    conversationId.value = resumed.conversation_id
    storeId(resumed.conversation_id)
    turns.value = resumed.history
    followups.value = resumed.suggested_followups
    compactedNote.value = false
    revealed.value = new Set()
    showSessions.value = false
    if (turns.value.length === 0) greet()
  } catch (cause) {
    error.value = messageFor(cause)
  }
  void loadSessions()
  void nextTick(() => scrollDown())
}

async function removeSession(id: string): Promise<void> {
  try {
    await deleteConversation(id)
  } catch (cause) {
    error.value = messageFor(cause)
    return
  }
  if (conversationId.value === id) {
    newChat()
    return
  }
  void loadSessions()
}

function timeAgo(iso: string | null): string {
  if (!iso) return ''
  // Server timestamps are UTC; SQLite round-trips them without an offset marker.
  const stamped = /[zZ]|[+-]\d{2}:?\d{2}$/.test(iso) ? iso : `${iso}Z`
  const seconds = Math.max(0, Math.round((Date.now() - new Date(stamped).getTime()) / 1000))
  if (seconds < 60) return 'just now'
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return days === 1 ? 'yesterday' : `${days}d ago`
}

async function send(text?: string): Promise<void> {
  const message = (text ?? input.value).trim()
  if (!message || sending.value) return
  lastSent.value = message
  sending.value = true
  statusMessage.value = 'Understanding your question…'
  error.value = ''
  input.value = ''
  // Optimistic user turn so the chat feels instant, then a live assistant
  // turn that fills token-by-token like ChatGPT.
  turns.value = [...turns.value, { role: 'user', content: message, diagram: null, quiz: null }]
  const assistantIndex = turns.value.length
  turns.value = [...turns.value, { role: 'assistant', content: '', diagram: null, quiz: null }]
  void nextTick(() => scrollDown())
  try {
    let streamed = false
    const response = await agentChatStream(
      {
        analysisId: props.analysisId,
        message,
        conceptCode: props.concept?.code,
        conversationId: conversationId.value ?? undefined,
      },
      {
        onStatus: (status) => {
          statusMessage.value = status
        },
        onToken: (token) => {
          streamed = true
          const next = [...turns.value]
          const current = next[assistantIndex] ?? { role: 'assistant', content: '', diagram: null, quiz: null }
          next[assistantIndex] = { ...current, content: `${current.content}${token}` }
          turns.value = next
          void nextTick(() => scrollDown())
        },
      },
    )
    conversationId.value = response.conversation_id
    storeId(response.conversation_id)
    // Server history already contains the full reply + diagram/quiz.
    turns.value = response.history.length ? response.history : turns.value
    followups.value = response.suggested_followups
    if (response.compacted) compactedNote.value = true
    void loadSessions()
    if (!streamed) statusMessage.value = 'Talking to the model…'
  } catch (cause) {
    // If nothing streamed, fall back to the non-streaming endpoint once
    // (e.g. proxies that buffer SSE), then surface the error.
    if (turns.value[assistantIndex]?.content === '') {
      try {
        const response = await agentChat({
          analysisId: props.analysisId,
          message,
          conceptCode: props.concept?.code,
          conversationId: conversationId.value ?? undefined,
        })
        conversationId.value = response.conversation_id
        storeId(response.conversation_id)
        turns.value = response.history
        followups.value = response.suggested_followups
        if (response.compacted) compactedNote.value = true
        void loadSessions()
        return
      } catch (fallbackCause) {
        error.value = messageFor(fallbackCause)
        // Remove the empty assistant bubble so retry looks clean.
        turns.value = turns.value.filter((_, i) => i !== assistantIndex)
        return
      }
    }
    error.value = messageFor(cause)
  } finally {
    sending.value = false
    statusMessage.value = 'Talking to the model…'
    void nextTick(() => scrollDown())
  }
}

function scrollDown(): void {
  const el = scroller.value
  if (el) el.scrollTop = el.scrollHeight
}

function toggleAnswer(index: number): void {
  const next = new Set(revealed.value)
  if (next.has(index)) next.delete(index)
  else next.add(index)
  revealed.value = next
}

function download(name: string, content: string, mime: string): void {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = name
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function copyXml(xml: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(xml)
  } catch {
    // Clipboard unavailable — download remains available.
  }
}

function safeSvg(svg: string): string {
  return sanitizeSvg(svg)
}

/** Tiny safe renderer: escape, then **bold**, ```code``` and line breaks. */
function render(text: string): string {
  const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  const parts = escaped.split(/```/)
  return parts
    .map((part, i) => {
      if (i % 2 === 1) {
        const newline = part.indexOf('\n')
        const code = newline === -1 ? part : part.slice(newline + 1)
        return `<pre class="code">${code.replace(/^\n+|\n+$/g, '')}</pre>`
      }
      return part
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`\n]+)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>')
    })
    .join('')
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}
</script>

<template>
  <Transition name="fade">
    <div v-if="open" class="overlay" @click.self="emit('close')">
      <aside class="panel" role="dialog" aria-modal="true" aria-label="Ask Bridgeform">
        <header class="panel-head">
          <div>
            <p class="eyebrow">Ask Bridgeform · {{ concept ? concept.code : 'your path' }}</p>
            <h2 class="display">{{ concept ? concept.title : 'Learning assistant' }}</h2>
            <p class="sub">
              {{ concept ? `Scoped to this lesson · ${stackLabel}` : `Knows your ${stackLabel} background and progress` }}
            </p>
          </div>
          <div class="head-actions">
            <button
              class="icon-btn"
              :aria-expanded="showSessions"
              aria-label="Conversation history"
              title="Past conversations"
              @click="showSessions = !showSessions"
            >
              ☰
            </button>
            <button class="close" aria-label="Close assistant" @click="emit('close')">×</button>
          </div>
        </header>

        <div v-if="showSessions" class="sessions" aria-label="Past conversations">
          <button class="btn primary small wide" @click="newChat">＋ New chat</button>
          <ul v-if="sessions.length">
            <li v-for="session in sessions" :key="session.id" :class="{ on: session.id === conversationId }">
              <button class="session" @click="openSession(session.id)">
                <b>{{ session.preview || 'New conversation' }}</b>
                <span>{{ session.turn_count }} msgs{{ timeAgo(session.updated_at) ? ` · ${timeAgo(session.updated_at)}` : '' }}</span>
              </button>
              <button
                class="icon-btn danger"
                :aria-label="`Delete conversation ${session.preview || 'new conversation'}`"
                @click="removeSession(session.id)"
              >
                ×
              </button>
            </li>
          </ul>
          <p v-else class="empty">No saved chats here yet — start a fresh one above.</p>
        </div>

        <div ref="scroller" class="body">
          <div v-for="(turn, i) in turns" :key="i" class="turn" :class="turn.role">
            <div class="bubble" v-html="render(turn.content)"></div>

            <div v-if="turn.quiz" class="quiz">
              <p class="eyebrow">Practice check · never moves progress</p>
              <p class="question">{{ turn.quiz.question }}</p>
              <ol>
                <li v-for="(option, oi) in turn.quiz.options" :key="oi">
                  <span class="letter">{{ String.fromCharCode(65 + oi) }}</span>
                  <span>{{ option }}</span>
                </li>
              </ol>
              <button class="btn ghost small" @click="toggleAnswer(i)">
                {{ revealed.has(i) ? 'Hide answer' : 'Show answer' }}
              </button>
              <p v-if="revealed.has(i)" class="answer" role="status">
                <b>{{ String.fromCharCode(65 + turn.quiz.answer) }}.</b>
                {{ turn.quiz.explanation }}
              </p>
            </div>

            <div v-if="turn.diagram" class="diagram">
              <p class="eyebrow">{{ turn.diagram.title }}</p>
              <div class="svg" v-html="safeSvg(turn.diagram.svg)"></div>
              <div class="dlactions">
                <button
                  class="btn ghost small"
                  @click="download(`${turn.diagram.title}.svg`, turn.diagram.svg, 'image/svg+xml')"
                >
                  SVG
                </button>
                <button
                  class="btn ghost small"
                  @click="download(`${turn.diagram.title}.drawio`, turn.diagram.drawio_xml, 'application/xml')"
                >
                  draw.io
                </button>
                <button class="btn ghost small" @click="copyXml(turn.diagram.drawio_xml)">
                  Copy XML
                </button>
              </div>
            </div>

            <button
              v-if="turn.role === 'assistant' && !turn.diagram && !sending"
              class="btn ghost small drawit"
              @click="send(drawHint)"
            >
              ✎ Draw it
            </button>
          </div>

          <div v-if="sending && !turns[turns.length - 1]?.content" class="turn assistant">
            <div class="bubble thinking" aria-label="Thinking">
              <span></span><span></span><span></span>
            </div>
            <p class="thinking-note">{{ statusMessage }}</p>
          </div>
          <p v-else-if="sending" class="thinking-note" role="status">{{ statusMessage }}</p>

          <p v-if="compactedNote" class="compact" role="status">
            ✦ Long chat compacted — I kept the key points and dropped the rest.
          </p>

          <ErrorNotice v-if="error" :message="error" small @retry="send(lastSent)" />
        </div>

        <footer class="panel-foot">
          <div v-if="followups.length && !sending" class="chips">
            <button v-for="chip in followups.slice(0, 3)" :key="chip" class="chip" @click="send(chip)">
              {{ chip }}
            </button>
          </div>
          <form class="askrow" @submit.prevent="send()">
            <input
              v-model="input"
              maxlength="1000"
              placeholder="Ask anything — try “draw the VPC layout”…"
              aria-label="Ask the learning assistant"
              :disabled="sending"
            />
            <button class="btn primary" type="submit" :disabled="!input.trim() || sending">
              {{ sending ? '…' : 'Ask' }}
            </button>
          </form>
        </footer>
      </aside>
    </div>
  </Transition>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  justify-content: flex-end;
  background: rgb(15 23 42 / 42%);
  backdrop-filter: blur(2px);
}

.panel {
  display: flex;
  flex-direction: column;
  width: min(560px, 100%);
  height: 100%;
  height: 100dvh;
  background: var(--paper);
  border-left: 1px solid var(--line);
  box-shadow: -20px 0 60px -30px rgb(15 23 42 / 50%);
  overflow: hidden;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-3);
  padding: 20px 22px 14px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(120deg, var(--paper) 0%, var(--accent-soft) 220%);
}

.panel-head h2 {
  margin-top: 2px;
  font-size: clamp(20px, 2.4vw, 26px);
}

.sub {
  margin: 2px 0 0;
  color: var(--muted);
  font-size: 12px;
}

.head-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.close {
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--paper);
  color: var(--muted);
  font-size: 20px;
  line-height: 1;
}

.icon-btn {
  width: 34px;
  height: 34px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--paper);
  color: var(--muted);
  font-size: 15px;
  line-height: 1;
}

.icon-btn:hover {
  border-color: var(--accent);
  color: var(--ink);
}

.icon-btn.danger:hover {
  border-color: var(--danger);
  color: var(--danger);
}

.sessions {
  display: grid;
  gap: 8px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--paper-2);
}

.sessions .wide {
  width: 100%;
}

.sessions ul {
  display: grid;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
  max-height: 220px;
  overflow-y: auto;
}

.sessions li {
  display: flex;
  gap: 6px;
  align-items: center;
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
}

.sessions li.on {
  border-color: var(--accent);
}

.session {
  display: grid;
  gap: 1px;
  flex: 1;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  text-align: left;
}

.session b {
  overflow: hidden;
  font-size: 12.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session span {
  color: var(--faint);
  font-size: 10.5px;
}

.sessions .empty {
  margin: 0;
  color: var(--faint);
  font-size: 11.5px;
}

.body {
  display: grid;
  gap: var(--space-3);
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 18px 20px;
  align-content: start;
}

.turn {
  display: grid;
  gap: 6px;
  justify-items: start;
}

.turn.user {
  justify-items: end;
}

.bubble {
  max-width: 92%;
  padding: 10px 13px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper-2);
  font-size: 13px;
  line-height: 1.55;
}

.turn.user .bubble {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
}

.bubble :deep(strong) {
  font-weight: 700;
}

.bubble :deep(pre.code) {
  margin: 8px 0 2px;
  padding: 10px 12px;
  overflow-x: auto;
  border-radius: var(--radius-sm);
  background: #0f172a;
  color: #e2e8f0;
  font-family: var(--mono);
  font-size: 11.5px;
  line-height: 1.55;
  white-space: pre;
}

.bubble :deep(code) {
  padding: 1px 5px;
  border-radius: 5px;
  background: rgb(24 101 242 / 10%);
  font-family: var(--mono);
  font-size: 0.92em;
}

.turn.user .bubble :deep(strong) {
  color: #fff;
}

.thinking {
  display: flex;
  gap: 5px;
  padding: 14px 16px;
}

.thinking span {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--faint);
  animation: blink 1.1s infinite;
}

.thinking span:nth-child(2) {
  animation-delay: 0.2s;
}

.thinking span:nth-child(3) {
  animation-delay: 0.4s;
}

.thinking-note {
  margin: 0;
  color: var(--faint);
  font-size: 11px;
}

@keyframes blink {
  0%,
  100% {
    opacity: 0.3;
  }
  50% {
    opacity: 1;
  }
}

.quiz,
.diagram {
  display: grid;
  gap: 8px;
  width: 100%;
  padding: 12px 13px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
}

.question {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
}

.quiz ol {
  display: grid;
  gap: 5px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 12.5px;
}

.quiz li {
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.letter {
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  flex: 0 0 20px;
  border-radius: 50%;
  border: 1px solid var(--line);
  background: var(--paper-2);
  font-size: 10px;
  font-weight: 700;
}

.answer {
  margin: 0;
  padding: 9px 11px;
  border-radius: var(--radius-sm);
  background: var(--done-soft);
  color: var(--ink-soft);
  font-size: 12.5px;
}

.diagram .svg {
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: #fff;
  overflow: hidden;
}

.diagram .svg :deep(svg) {
  display: block;
  width: 100%;
  height: auto;
}

.dlactions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.small {
  padding: 6px 12px;
  font-size: 11.5px;
}

.drawit {
  justify-self: start;
}

.chips {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.chip {
  padding: 6px 12px;
  border: 1px solid #bfdbfe;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 11.5px;
  font-weight: 600;
}

.chip:hover {
  background: #dbeafe;
}

.compact {
  margin: 0;
  padding: 8px 11px;
  border-radius: var(--radius-sm);
  background: var(--paper-2);
  border: 1px dashed var(--line-strong);
  color: var(--faint);
  font-size: 11px;
}

.panel-foot {
  display: grid;
  gap: 8px;
  padding: 12px 16px 16px;
  border-top: 1px solid var(--line);
  background: var(--paper-2);
}

.askrow {
  display: flex;
  gap: 8px;
}

.askrow input {
  flex: 1;
  min-width: 0;
  padding: 10px 13px;
  border: 1px solid var(--line-strong);
  border-radius: 999px;
  background: var(--paper);
  font-size: 13px;
}

.askrow input:focus {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
  border-color: var(--accent);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 180ms ease-out;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .thinking span {
    animation: none;
  }
}
</style>
