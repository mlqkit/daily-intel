<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { adminApi, getToken, setToken } from '../../api/admin'

const router = useRouter()
const route = useRoute()

const token = ref(getToken())
const input = ref('')
const error = ref('')
const checking = ref(false)

const authed = computed(() => Boolean(token.value))

const nav = [
  { name: 'admin-dashboard', label: '流量总览', hint: '访问量、来源、地区' },
  { name: 'admin-rss', label: 'RSS 配置', hint: '增删源、手动抓取' },
  { name: 'admin-system', label: '系统状态', hint: '数据量、时区、采集' },
]

async function submit() {
  const value = input.value.trim()
  if (!value) {
    error.value = '请输入管理令牌'
    return
  }
  checking.value = true
  error.value = ''
  setToken(value)
  try {
    await adminApi.health()
    token.value = value
    router.replace({ path: route.path, query: {} })
  } catch (e) {
    setToken('')
    token.value = ''
    error.value = e.status === 401 ? '令牌无效，请检查后重试' : e.message
  } finally {
    checking.value = false
  }
}

function logout() {
  setToken('')
  token.value = ''
  input.value = ''
}
</script>

<template>
  <div v-if="!authed" class="gate">
    <div class="gate-card">
      <p class="kicker">管理端</p>
      <h1>输入管理令牌</h1>
      <p class="desc">
        令牌在后端 <code>.env</code> 的 <code>ADMIN_TOKEN</code> 中配置。仅保存在本机浏览器。
      </p>
      <form @submit.prevent="submit">
        <input
          v-model="input"
          type="password"
          placeholder="ADMIN_TOKEN"
          autocomplete="off"
          aria-label="管理令牌"
        />
        <button type="submit" :disabled="checking">
          {{ checking ? '校验中…' : '进入管理端' }}
        </button>
      </form>
      <p v-if="error" class="err" role="alert">{{ error }}</p>
      <RouterLink to="/" class="back">返回站点</RouterLink>
    </div>
  </div>

  <div v-else class="admin">
    <aside class="side">
      <div class="side-head">
        <img
          class="mark"
          src="/brand/mark-square-128.png"
          alt=""
          width="32"
          height="32"
          aria-hidden="true"
        />
        <div>
          <b>管理端</b>
          <i>情报台后台</i>
        </div>
      </div>

      <nav class="side-nav">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="{ name: item.name }"
          class="side-link"
          :class="{ on: route.name === item.name }"
        >
          <span class="label">{{ item.label }}</span>
          <span class="hint">{{ item.hint }}</span>
        </RouterLink>
      </nav>

      <div class="side-foot">
        <RouterLink to="/" class="side-action">查看站点</RouterLink>
        <button type="button" class="side-action" @click="logout">退出</button>
      </div>
    </aside>

    <div class="content">
      <RouterView />
    </div>
  </div>
</template>

<style scoped>
/* ---------- 令牌门 ---------- */
.gate {
  min-height: 70vh;
  display: grid;
  place-items: center;
  padding: 60px 20px;
}

.gate-card {
  width: 100%;
  max-width: 420px;
  background: var(--paper-2);
  border: 1px solid var(--line);
  border-top: 3px solid var(--ink);
  padding: 32px;
}

.kicker {
  margin: 0 0 8px;
  font-family: var(--font-display);
  font-size: 11.5px;
  letter-spacing: 0.3em;
  color: var(--ink-4);
}

.gate-card h1 {
  margin: 0 0 10px;
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.05em;
}

.desc {
  margin: 0 0 22px;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-3);
}

.desc code {
  font-family: var(--font-num);
  background: var(--paper);
  padding: 1px 5px;
  border-radius: 2px;
  font-size: 11.5px;
}

.gate-card form {
  display: flex;
  gap: 0;
}

.gate-card input {
  flex: 1;
  min-width: 0;
  padding: 11px 13px;
  border: 1px solid var(--line);
  border-right: 0;
  border-radius: var(--radius) 0 0 var(--radius);
  background: var(--paper-2);
  font-size: 13.5px;
  font-family: var(--font-num);
}

.gate-card button {
  padding: 0 20px;
  border: 1px solid var(--ink);
  background: var(--ink);
  color: var(--paper-2);
  border-radius: 0 var(--radius) var(--radius) 0;
  cursor: pointer;
  font-size: 13px;
  white-space: nowrap;
}

.gate-card button:disabled {
  opacity: 0.6;
  cursor: default;
}

.err {
  margin: 12px 0 0;
  font-size: 12.5px;
  color: var(--up);
}

.back {
  display: inline-block;
  margin-top: 20px;
  font-size: 12.5px;
  color: var(--ink-4);
  border-bottom: 1px solid var(--line);
}

.back:hover {
  color: var(--ink);
}

/* ---------- 布局 ---------- */
.admin {
  display: grid;
  grid-template-columns: 216px minmax(0, 1fr);
  min-height: calc(100vh - 38px);
}

.side {
  background: var(--ink);
  color: var(--on-ink);
  padding: 22px 16px;
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: calc(100vh - 38px);
}

.side-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 6px 20px;
  border-bottom: 1px solid var(--on-ink-line);
  margin-bottom: 16px;
}

.side-head .mark {
  width: 32px;
  height: 32px;
  display: block;
  object-fit: cover;
  border-radius: 2px;
  flex: none;
}

.side-head b {
  display: block;
  color: var(--on-ink-strong);
  font-family: var(--font-display);
  font-size: 15px;
  letter-spacing: 0.12em;
}

.side-head i {
  font-style: normal;
  font-size: 10.5px;
  color: var(--on-ink-muted);
  letter-spacing: 0.08em;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.side-link {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 10px 12px;
  border-radius: 2px;
  border-left: 2px solid transparent;
  transition: background 0.15s, color 0.15s;
}

.side-link .label {
  font-size: 13.5px;
  color: var(--on-ink);
}

.side-link .hint {
  font-size: 10.5px;
  color: var(--on-ink-muted);
}

.side-link:hover {
  background: var(--on-ink-line);
}

.side-link.on {
  background: var(--on-ink-line);
  border-left-color: var(--gold);
}

.side-link.on .label {
  color: var(--on-ink-strong);
  font-weight: 600;
}

.side-foot {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-top: 16px;
  border-top: 1px solid var(--on-ink-line);
}

.side-action {
  text-align: left;
  padding: 7px 12px;
  background: transparent;
  border: 0;
  color: var(--on-ink-muted);
  font-size: 12px;
  cursor: pointer;
  border-radius: 2px;
}

.side-action:hover {
  color: var(--on-ink-strong);
  background: var(--on-ink-line);
}

.content {
  padding: 28px 30px 60px;
  min-width: 0;
}

@media (max-width: 860px) {
  .admin {
    grid-template-columns: 1fr;
  }
  .side {
    position: static;
    height: auto;
    padding: 14px 16px;
  }
  .side-head {
    padding-bottom: 12px;
    margin-bottom: 10px;
  }
  .side-nav {
    flex-direction: row;
    overflow-x: auto;
  }
  .side-link {
    flex: none;
    border-left: 0;
    border-bottom: 2px solid transparent;
    padding: 8px 12px;
  }
  .side-link.on {
    border-left-color: transparent;
    border-bottom-color: var(--gold);
  }
  .side-link .hint {
    display: none;
  }
  .side-foot {
    flex-direction: row;
    padding-top: 10px;
    margin-top: 10px;
  }
  .content {
    padding: 18px 16px 48px;
  }
}
</style>
