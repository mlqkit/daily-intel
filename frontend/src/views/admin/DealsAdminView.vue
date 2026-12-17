<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import 'element-plus/es/components/message-box/style/css'
import {
  Aim,
  DataLine,
  Delete,
  Edit,
  Plus,
  Refresh,
  Setting,
  ShoppingBag,
  ShoppingCart,
  Upload,
} from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'

const router = useRouter()

const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const loading = ref(false)
const busy = ref('')
const tableRef = ref(null)
const selectedIds = ref([])

const filters = reactive({ keyword: '', kind: '', source: '', status: '' })
const categories = ref([])
const tags = ref([])

const dialog = reactive({ visible: false, mode: 'create', id: null, form: blankForm() })
const catDialog = reactive({ visible: false, name: '', kind: '' })
const tagDialog = reactive({ visible: false, name: '', color: '' })
const configDialog = reactive({
  visible: false,
  saving: false,
  testing: false,
  testResult: null,
  pddTesting: false,
  pddResult: null,
  sources: [],
  secretSet: {},
  form: {},
})
const configTab = ref('taobao')

const CONFIG_TABS = [
  { value: 'zhizhizhi', label: '值得海淘', icon: Aim },
  { value: 'taobao', label: '淘宝联盟', icon: ShoppingBag },
  { value: 'pdd', label: '多多进宝', icon: ShoppingCart },
]
const INTERVAL_OPTIONS = [10, 15, 30, 60, 120, 180, 360, 720]
const DEAL_RETENTION_OPTIONS = [30, 60, 90, 180, 365]
const CLICK_RETENTION_OPTIONS = [90, 180, 365, 730]
const materialOptions = ref([])
const materialsLoading = ref(false)
const materialsError = ref('')
async function loadMaterials(refresh = false) {
  materialsLoading.value = true
  materialsError.value = ''
  try {
    const f = configDialog.form
    const res = await adminApi.taobaoMaterials(
      {
        taobao_app_key: f.taobao_app_key?.trim() || undefined,
        taobao_app_secret: f.taobao_app_secret?.trim() || undefined,
      },
      refresh,
    )
    materialOptions.value = (res.items || []).map((it) => {
      const name = it.material_name || '未命名物料'
      const ended =
        it.end_time && Number(it.end_time) * 1000 < Date.now() ? '（已结束）' : ''
      return {
        value: String(it.material_id),
        label: `${it.material_id} · ${name}${ended}`,
      }
    })
  } catch (e) {
    materialsError.value = e.message
  } finally {
    materialsLoading.value = false
  }
}
const materialModeHint = computed(() =>
  configDialog.form.taobao_material_mode === 'round_robin'
    ? '每次采集只请求一个物料库，按顺序轮换，节省调用额度。'
    : '每次采集请求所有选中的物料库，覆盖更全，调用次数等于物料数。',
)

const KIND_OPTIONS = [
  { value: 'deal', label: '网购优惠' },
  { value: 'freebie', label: '白嫖资源' },
]
const SOURCE_OPTIONS = [
  { value: 'taobao', label: '淘宝联盟' },
  { value: 'pdd', label: '多多进宝' },
  { value: 'zhizhizhi', label: '值得海淘' },
  { value: 'manual', label: '手工录入' },
]
const STATUS_OPTIONS = [
  { value: 'active', label: '有效' },
  { value: 'expired', label: '已过期' },
  { value: 'offline', label: '已下架' },
]

function blankForm() {
  return {
    kind: 'freebie',
    title: '',
    url: '',
    image: '',
    summary: '',
    mall: '',
    shop_name: '',
    price: null,
    price_text: '',
    original_price: null,
    coupon_amount: null,
    category_id: null,
    tags: [],
    end_at: null,
    status: 'active',
  }
}

async function load() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      size,
      keyword: filters.keyword.trim() || undefined,
      kind: filters.kind || undefined,
      source: filters.source || undefined,
      status: filters.status || undefined,
    }
    const res = await adminApi.deals(params)
    rows.value = res.items
    total.value = res.total
    tableRef.value?.clearSelection()
    selectedIds.value = []
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    loading.value = false
  }
}

async function loadMeta() {
  try {
    const [cs, ts] = await Promise.all([adminApi.dealCategories(), adminApi.dealTags()])
    categories.value = cs
    tags.value = ts
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function search() {
  page.value = 1
  load()
}

function openCreate() {
  dialog.mode = 'create'
  dialog.id = null
  dialog.form = blankForm()
  dialog.visible = true
}

function openEdit(row) {
  dialog.mode = 'edit'
  dialog.id = row.id
  dialog.form = {
    kind: row.kind,
    title: row.title,
    url: row.url,
    image: row.image,
    summary: row.summary,
    mall: row.mall,
    shop_name: row.shop_name,
    price: row.price,
    price_text: row.price_text,
    original_price: row.original_price,
    coupon_amount: row.coupon_amount,
    category_id: row.category_id,
    tags: (row.tags || []).map((t) => t.name),
    end_at: row.end_at,
    status: row.status,
  }
  dialog.visible = true
}

async function save() {
  const f = dialog.form
  if (!f.title.trim()) {
    ElMessage.warning('请填写标题')
    return
  }
  const payload = { ...f, title: f.title.trim() }
  try {
    if (dialog.mode === 'create') {
      await adminApi.createDeal(payload)
      ElMessage.success('已新增')
    } else {
      await adminApi.updateDeal(dialog.id, payload)
      ElMessage.success('已保存')
    }
    dialog.visible = false
    await load()
    await loadMeta()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除「${row.title}」？`, '删除确认', { type: 'warning' })
  } catch {
    return
  }
  try {
    await adminApi.deleteDeal(row.id)
    ElMessage.success('已删除')
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function onSelectionChange(selection) {
  selectedIds.value = selection.map((r) => r.id)
}

async function removeSelected() {
  const count = selectedIds.value.length
  if (!count) return
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${count} 条福利？删除后不可恢复。`, '批量删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
    })
  } catch {
    return
  }
  busy.value = 'bulk-delete'
  try {
    const res = await adminApi.bulkDeleteDeals(selectedIds.value)
    ElMessage.success(`已删除 ${res.deleted} 条`)
    await load()
    if (!rows.value.length && page.value > 1) {
      page.value -= 1
      await load()
    }
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy.value = ''
  }
}

async function doCollect(source) {
  busy.value = source || 'all'
  try {
    const res = await adminApi.collectDeals(source || undefined)
    if (res.ok) {
      ElMessage.success(`采集完成，新增 ${res.count} 条`)
    } else {
      const errors = (res.errors || []).join('\n')
      ElMessageBox.alert(errors || '采集失败，未知原因', `采集异常（新增 ${res.count} 条）`, {
        type: 'warning',
      })
    }
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy.value = ''
  }
}

async function addCategory() {
  if (!catDialog.name.trim()) return
  try {
    await adminApi.createDealCategory({ name: catDialog.name.trim(), kind: catDialog.kind })
    catDialog.name = ''
    await loadMeta()
  } catch (e) {
    ElMessage.error(e.message)
  }
}
async function removeCategory(c) {
  try {
    await adminApi.deleteDealCategory(c.id)
    await loadMeta()
  } catch (e) {
    ElMessage.error(e.message)
  }
}
async function addTag() {
  if (!tagDialog.name.trim()) return
  try {
    await adminApi.createDealTag({ name: tagDialog.name.trim(), color: tagDialog.color })
    tagDialog.name = ''
    await loadMeta()
  } catch (e) {
    ElMessage.error(e.message)
  }
}
async function removeTag(t) {
  try {
    await adminApi.deleteDealTag(t.id)
    await loadMeta()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

async function openConfig() {
  try {
    const c = await adminApi.dealConfig()
    configDialog.sources = (c.deals_sources || '')
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    configDialog.secretSet = {
      taobao_app_secret: c.taobao_app_secret_set,
      pdd_client_secret: c.pdd_client_secret_set,
    }
    configDialog.form = {
      deals_interval_minutes: Number(c.deals_interval_minutes) || 30,
      deals_retention_days: Number(c.deals_retention_days) || 90,
      click_retention_days: Number(c.click_retention_days) || 180,
      taobao_app_key: c.taobao_app_key || '',
      taobao_app_secret: '',
      taobao_pid: c.taobao_pid || '',
      taobao_adzone_id: c.taobao_adzone_id || '',
      taobao_material_ids: String(c.taobao_material_ids || c.taobao_material_id || '3756')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      taobao_material_mode: c.taobao_material_mode || 'all',
      pdd_client_id: c.pdd_client_id || '',
      pdd_client_secret: '',
      pdd_pid: c.pdd_pid || '',
    }
    configDialog.testResult = null
    configDialog.pddResult = null
    configTab.value = 'taobao'
    configDialog.visible = true
    materialOptions.value = []
    loadMaterials()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

async function testTaobao() {
  configDialog.testing = true
  configDialog.testResult = null
  try {
    const f = configDialog.form
    const res = await adminApi.testDeals('taobao', {
      taobao_app_key: f.taobao_app_key?.trim() || undefined,
      taobao_app_secret: f.taobao_app_secret?.trim() || undefined,
      taobao_pid: f.taobao_pid?.trim() || undefined,
      taobao_adzone_id: f.taobao_adzone_id?.trim() || undefined,
      taobao_material_ids: (f.taobao_material_ids || []).join(',') || undefined,
      taobao_material_mode: f.taobao_material_mode || undefined,
    })
    configDialog.testResult = res
  } catch (e) {
    configDialog.testResult = { ok: false, count: 0, items: [], error: e.message }
  } finally {
    configDialog.testing = false
  }
}

async function testPdd() {
  configDialog.pddTesting = true
  configDialog.pddResult = null
  try {
    const f = configDialog.form
    const res = await adminApi.testDeals('pdd', {
      pdd_client_id: f.pdd_client_id?.trim() || undefined,
      pdd_client_secret: f.pdd_client_secret?.trim() || undefined,
      pdd_pid: f.pdd_pid?.trim() || undefined,
    })
    configDialog.pddResult = res
  } catch (e) {
    configDialog.pddResult = { ok: false, count: 0, items: [], error: e.message }
  } finally {
    configDialog.pddTesting = false
  }
}

function isSourceOn(value) {
  return configDialog.sources.includes(value)
}

function setSourceOn(value, on) {
  const next = new Set(configDialog.sources)
  if (on) next.add(value)
  else next.delete(value)
  configDialog.sources = CONFIG_TABS.map((t) => t.value).filter((v) => next.has(v))
}

function sourceState(value) {
  const f = configDialog.form || {}
  const enabled = isSourceOn(value)
  if (value === 'zhizhizhi') {
    return {
      text: enabled ? '已启用 · 免凭证' : '未启用 · 免凭证',
      tone: enabled ? 'ok' : 'idle',
    }
  }
  const missing = []
  if (value === 'taobao') {
    if (!f.taobao_app_key) missing.push('App Key')
    if (!configDialog.secretSet.taobao_app_secret && !f.taobao_app_secret) missing.push('Secret')
    if (!f.taobao_pid && !f.taobao_adzone_id) missing.push('推广位')
  } else {
    if (!f.pdd_client_id) missing.push('Client ID')
    if (!configDialog.secretSet.pdd_client_secret && !f.pdd_client_secret) missing.push('Secret')
  }
  return {
    text: `${enabled ? '已启用' : '未启用'} · ${missing.length ? `缺 ${missing.length} 项` : '凭证齐全'}`,
    tone: missing.length ? (enabled ? 'warn' : 'idle') : 'ok',
  }
}

function onConfigTabKey(event) {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
  event.preventDefault()
  const index = CONFIG_TABS.findIndex((t) => t.value === configTab.value)
  let next = index
  if (event.key === 'ArrowLeft') next = (index - 1 + CONFIG_TABS.length) % CONFIG_TABS.length
  if (event.key === 'ArrowRight') next = (index + 1) % CONFIG_TABS.length
  if (event.key === 'Home') next = 0
  if (event.key === 'End') next = CONFIG_TABS.length - 1
  configTab.value = CONFIG_TABS[next].value
  requestAnimationFrame(() =>
    document.getElementById(`cfg-tab-${configTab.value}`)?.focus(),
  )
}

async function saveConfig() {
  configDialog.saving = true
  try {
    const payload = {
      ...configDialog.form,
      deals_sources: configDialog.sources.join(','),
      taobao_material_ids: (configDialog.form.taobao_material_ids || []).join(','),
    }
    const res = await adminApi.saveDealConfig(payload)
    configDialog.secretSet = {
      taobao_app_secret: res.taobao_app_secret_set,
      pdd_client_secret: res.pdd_client_secret_set,
    }
    ElMessage.success('已保存，采集时即时生效')
    configDialog.visible = false
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    configDialog.saving = false
  }
}

function goStats() {
  router.push({ name: 'admin-deal-stats' })
}

function kindLabel(k) {
  return k === 'freebie' ? '白嫖' : '优惠'
}
function sourceLabel(s) {
  return SOURCE_OPTIONS.find((o) => o.value === s)?.label || s
}
function statusMeta(s) {
  return { active: ['有效', 'success'], expired: ['已过期', 'info'], offline: ['已下架', 'danger'] }[s] || [s, 'info']
}
function fmt(v) {
  if (!v) return '—'
  return String(v).replace('T', ' ').slice(0, 16)
}

onMounted(() => {
  load()
  loadMeta()
})
</script>

<template>
  <div class="deals-admin">
    <header class="head">
      <div>
        <h1>羊毛管理</h1>
        <p class="sub">网购优惠自动采集 · 白嫖资源手工录入 · 分类与标签</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Plus" type="primary" @click="openCreate">新增福利</el-button>
        <el-button :icon="Setting" @click="openConfig">账号配置</el-button>
        <el-button :icon="DataLine" @click="goStats">点击统计</el-button>
        <el-button :icon="Refresh" :loading="loading" @click="load">刷新</el-button>
      </div>
    </header>

    <section class="panel">
      <div class="collect-row">
        <span class="panel-sub">采集：</span>
        <el-button size="small" :icon="Upload" :loading="busy === 'all'" @click="doCollect('')">全部源</el-button>
        <el-button size="small" :loading="busy === 'taobao'" @click="doCollect('taobao')">淘宝联盟</el-button>
        <el-button size="small" :loading="busy === 'pdd'" @click="doCollect('pdd')">多多进宝</el-button>
        <el-button size="small" :loading="busy === 'zhizhizhi'" @click="doCollect('zhizhizhi')">值得海淘</el-button>
        <span class="spacer" />
        <el-button size="small" @click="catDialog.visible = true">分类管理</el-button>
        <el-button size="small" @click="tagDialog.visible = true">标签管理</el-button>
      </div>

      <div class="filter-row">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索标题 / 店铺"
          clearable
          style="width: 220px"
          @keyup.enter="search"
        />
        <el-select v-model="filters.kind" placeholder="类型" clearable style="width: 130px" @change="search">
          <el-option v-for="o in KIND_OPTIONS" :key="o.value" :label="o.label" :value="o.value" />
        </el-select>
        <el-select v-model="filters.source" placeholder="来源" clearable style="width: 130px" @change="search">
          <el-option v-for="o in SOURCE_OPTIONS" :key="o.value" :label="o.label" :value="o.value" />
        </el-select>
        <el-select v-model="filters.status" placeholder="状态" clearable style="width: 120px" @change="search">
          <el-option v-for="o in STATUS_OPTIONS" :key="o.value" :label="o.label" :value="o.value" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <span class="spacer" />
        <el-button
          type="danger"
          plain
          :icon="Delete"
          :disabled="!selectedIds.length"
          :loading="busy === 'bulk-delete'"
          @click="removeSelected"
        >
          批量删除{{ selectedIds.length ? `（${selectedIds.length}）` : '' }}
        </el-button>
      </div>
    </section>

    <el-table
      ref="tableRef"
      v-loading="loading"
      :data="rows"
      row-key="id"
      border
      stripe
      class="table"
      @selection-change="onSelectionChange"
    >
      <el-table-column type="selection" width="46" />
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <el-tag size="small" :type="row.kind === 'freebie' ? 'success' : 'warning'" effect="plain" disable-transitions>
            {{ kindLabel(row.kind) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="title" label="标题" min-width="220" show-overflow-tooltip />
      <el-table-column prop="mall" label="平台" width="100" />
      <el-table-column label="价格" width="110">
        <template #default="{ row }">
          <span v-if="row.price !== null" class="num">¥{{ row.price }}</span>
          <span v-else-if="row.price_text">{{ row.price_text }}</span>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column prop="category" label="分类" width="90" />
      <el-table-column label="标签" min-width="140">
        <template #default="{ row }">
          <span v-if="!row.tags || !row.tags.length" class="muted">—</span>
          <el-tag
            v-for="t in row.tags"
            :key="t.id"
            size="small"
            effect="plain"
            class="tag"
            disable-transitions
          >#{{ t.name }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="source" label="来源" width="100">
        <template #default="{ row }">{{ sourceLabel(row.source) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="statusMeta(row.status)[1]" effect="plain" disable-transitions>
            {{ statusMeta(row.status)[0] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发布" width="130">
        <template #default="{ row }">{{ fmt(row.published_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" :icon="Delete" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="size"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="load"
      />
    </div>

    <!-- 新增/编辑 -->
    <el-dialog v-model="dialog.visible" :title="dialog.mode === 'create' ? '新增福利' : '编辑福利'" width="640px">
      <el-form label-width="88px" label-position="right">
        <el-form-item label="类型">
          <el-radio-group v-model="dialog.form.kind">
            <el-radio-button value="freebie">白嫖资源</el-radio-button>
            <el-radio-button value="deal">网购优惠</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="标题" required>
          <el-input v-model="dialog.form.title" maxlength="512" show-word-limit />
        </el-form-item>
        <el-form-item label="链接">
          <el-input v-model="dialog.form.url" placeholder="https://" />
        </el-form-item>
        <el-form-item label="图片">
          <el-input v-model="dialog.form.image" placeholder="图片地址 https://" />
        </el-form-item>
        <el-form-item label="摘要">
          <el-input v-model="dialog.form.summary" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="平台">
          <el-input v-model="dialog.form.mall" placeholder="淘宝 / 拼多多 / 服务商名" />
        </el-form-item>
        <el-form-item label="店铺/商家">
          <el-input v-model="dialog.form.shop_name" />
        </el-form-item>
        <el-form-item label="现价">
          <el-input-number v-model="dialog.form.price" :precision="2" :step="1" :min="0" controls-position="right" />
          <el-input v-model="dialog.form.price_text" placeholder="价格文案，如 免费/0元" style="width: 200px; margin-left: 12px" />
        </el-form-item>
        <el-form-item label="原价">
          <el-input-number v-model="dialog.form.original_price" :precision="2" :step="1" :min="0" controls-position="right" />
          <span style="margin: 0 12px">券额</span>
          <el-input-number v-model="dialog.form.coupon_amount" :precision="2" :step="1" :min="0" controls-position="right" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="dialog.form.category_id" placeholder="选择分类" clearable style="width: 100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-select
            v-model="dialog.form.tags"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="选择或输入新标签回车"
            style="width: 100%"
          >
            <el-option v-for="t in tags" :key="t.id" :label="t.name" :value="t.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker
            v-model="dialog.form.end_at"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="领取/活动截止"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="dialog.form.status" style="width: 160px">
            <el-option v-for="o in STATUS_OPTIONS" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- 分类管理 -->
    <el-dialog v-model="catDialog.visible" title="分类管理" width="460px">
      <div class="manage-add">
        <el-input v-model="catDialog.name" placeholder="分类名称" style="width: 160px" />
        <el-select v-model="catDialog.kind" placeholder="归属" clearable style="width: 120px">
          <el-option label="网购优惠" value="deal" />
          <el-option label="白嫖资源" value="freebie" />
          <el-option label="通用" value="" />
        </el-select>
        <el-button type="primary" :icon="Plus" @click="addCategory">添加</el-button>
      </div>
      <el-table :data="categories" size="small" border class="manage-table">
        <el-table-column prop="name" label="名称" />
        <el-table-column label="归属" width="100">
          <template #default="{ row }">
            {{ row.kind === 'deal' ? '网购优惠' : row.kind === 'freebie' ? '白嫖资源' : '通用' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button link type="danger" @click="removeCategory(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 标签管理 -->
    <el-dialog v-model="tagDialog.visible" title="标签管理" width="460px">
      <div class="manage-add">
        <el-input v-model="tagDialog.name" placeholder="标签名称" style="width: 180px" />
        <el-input v-model="tagDialog.color" placeholder="颜色 #hex（可选）" style="width: 140px" />
        <el-button type="primary" :icon="Plus" @click="addTag">添加</el-button>
      </div>
      <el-table :data="tags" size="small" border class="manage-table">
        <el-table-column prop="name" label="名称" />
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button link type="danger" @click="removeTag(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 账号配置 -->
    <el-dialog
      v-model="configDialog.visible"
      class="cfg-dialog"
      width="min(760px, 94vw)"
      align-center
    >
      <template #header>
        <div class="cfg-head">
          <h2>福利源账号配置</h2>
          <p>凭证只保存在服务端，保存后下一次采集生效</p>
        </div>
      </template>

      <div class="cfg-tabs" role="tablist" aria-label="采集源" @keydown="onConfigTabKey">
        <button
          v-for="tab in CONFIG_TABS"
          :id="`cfg-tab-${tab.value}`"
          :key="tab.value"
          type="button"
          role="tab"
          class="cfg-tab"
          :class="{ on: configTab === tab.value }"
          :aria-selected="configTab === tab.value"
          :aria-controls="`cfg-panel-${tab.value}`"
          :tabindex="configTab === tab.value ? 0 : -1"
          @click="configTab = tab.value"
        >
          <span class="cfg-tab-ico" aria-hidden="true">
            <component :is="tab.icon" />
          </span>
          <span class="cfg-tab-main">
            <span class="cfg-tab-name">{{ tab.label }}</span>
            <span class="cfg-tab-state" :data-tone="sourceState(tab.value).tone">
              {{ sourceState(tab.value).text }}
            </span>
          </span>
          <span
            v-if="isSourceOn(tab.value)"
            class="cfg-tab-led"
            role="img"
            aria-label="已启用"
          />
        </button>
      </div>

      <!-- 值得海淘 -->
      <section
        v-show="configTab === 'zhizhizhi'"
        id="cfg-panel-zhizhizhi"
        role="tabpanel"
        aria-labelledby="cfg-tab-zhizhizhi"
        class="cfg-panel"
      >
        <header class="cfg-panel-head">
          <div>
            <h3>值得海淘</h3>
            <p>公开优惠聚合源，无需账号凭证。</p>
          </div>
          <div class="cfg-switch">
            <span>启用采集</span>
            <el-switch
              :model-value="isSourceOn('zhizhizhi')"
              @change="(v) => setSourceOn('zhizhizhi', v)"
            />
          </div>
        </header>
        <p class="cfg-note">
          开启后由定时任务自动抓取，无需填写任何字段。关闭后不再新增该来源的条目，已有数据保留。
        </p>
      </section>

      <!-- 淘宝联盟 -->
      <section
        v-show="configTab === 'taobao'"
        id="cfg-panel-taobao"
        role="tabpanel"
        aria-labelledby="cfg-tab-taobao"
        class="cfg-panel"
      >
        <header class="cfg-panel-head">
          <div>
            <h3>淘宝联盟</h3>
            <p>开放平台应用凭证。推广位填完整 PID 时，adzone_id 可留空自动取末段。</p>
          </div>
          <div class="cfg-switch">
            <span>启用采集</span>
            <el-switch
              :model-value="isSourceOn('taobao')"
              @change="(v) => setSourceOn('taobao', v)"
            />
          </div>
        </header>

        <el-form label-position="top" class="cfg-form">
          <div class="cfg-grid">
            <el-form-item label="App Key">
              <el-input v-model="configDialog.form.taobao_app_key" placeholder="taobao appkey" />
            </el-form-item>
            <el-form-item label="App Secret">
              <el-input
                v-model="configDialog.form.taobao_app_secret"
                type="password"
                show-password
                :placeholder="configDialog.secretSet.taobao_app_secret ? '已配置，留空则不修改' : 'taobao appsecret'"
              />
            </el-form-item>
            <el-form-item label="推广位 PID">
              <el-input v-model="configDialog.form.taobao_pid" placeholder="mm_xxx_xxx_xxx，填写后 adzone_id 可留空" />
            </el-form-item>
            <el-form-item label="adzone_id">
              <el-input v-model="configDialog.form.taobao_adzone_id" placeholder="PID 最后一段数字，不是媒体备案 ID" />
            </el-form-item>
            <el-form-item label="物料 ID" class="cfg-span-2">
              <el-select
                v-model="configDialog.form.taobao_material_ids"
                multiple
                filterable
                allow-create
                default-first-option
                :loading="materialsLoading"
                placeholder="可多选或输入物料 ID"
                style="width: 100%"
              >
                <el-option
                  v-for="o in materialOptions"
                  :key="o.value"
                  :label="o.label"
                  :value="o.value"
                />
              </el-select>
              <p v-if="materialsError" class="cfg-hint cfg-hint-error">
                物料列表加载失败：{{ materialsError }}
                <el-button link type="primary" size="small" @click="loadMaterials(true)">
                  重试
                </el-button>
              </p>
              <p v-else class="cfg-hint">
                物料库决定商品池，与推广位、媒体 ID 无关；可多选。
                <el-button
                  link
                  type="primary"
                  size="small"
                  :loading="materialsLoading"
                  @click="loadMaterials(true)"
                >
                  刷新物料列表
                </el-button>
              </p>
            </el-form-item>
            <el-form-item label="拉取方式" class="cfg-span-2">
              <el-radio-group v-model="configDialog.form.taobao_material_mode">
                <el-radio-button value="all">全部</el-radio-button>
                <el-radio-button value="round_robin">轮询</el-radio-button>
              </el-radio-group>
              <p class="cfg-hint">{{ materialModeHint }}</p>
            </el-form-item>
          </div>
        </el-form>

        <div class="cfg-test">
          <el-button size="small" :loading="configDialog.testing" @click="testTaobao">
            测试拉取
          </el-button>
          <span>使用当前表单值试拉，不写入数据库</span>
        </div>

        <div
          v-if="configDialog.testResult"
          class="cfg-test-result"
          :class="{ 'is-error': !configDialog.testResult.ok }"
          role="status"
        >
          <p v-if="configDialog.testResult.ok">
            拉取成功，共 {{ configDialog.testResult.count }} 条
            <span v-if="configDialog.testResult.count > 0">
              （示例前 {{ configDialog.testResult.items.length }} 条）
            </span>
          </p>
          <p v-else>测试失败：{{ configDialog.testResult.error }}</p>
          <ol v-if="configDialog.testResult.ok && configDialog.testResult.items.length">
            <li v-for="(it, i) in configDialog.testResult.items" :key="i">
              <span class="cfg-test-title">{{ it.title }}</span>
              <span v-if="it.price !== null && it.price !== undefined" class="num">¥{{ it.price }}</span>
              <span v-else-if="it.price_text" class="muted">{{ it.price_text }}</span>
            </li>
          </ol>
        </div>
      </section>

      <!-- 多多进宝 -->
      <section
        v-show="configTab === 'pdd'"
        id="cfg-panel-pdd"
        role="tabpanel"
        aria-labelledby="cfg-tab-pdd"
        class="cfg-panel"
      >
        <header class="cfg-panel-head">
          <div>
            <h3>多多进宝</h3>
            <p>拼多多联盟开放平台凭证，不填推广位 PID 时只采集商品。</p>
          </div>
          <div class="cfg-switch">
            <span>启用采集</span>
            <el-switch
              :model-value="isSourceOn('pdd')"
              @change="(v) => setSourceOn('pdd', v)"
            />
          </div>
        </header>
        <el-form label-position="top" class="cfg-form">
          <div class="cfg-grid">
            <el-form-item label="Client ID">
              <el-input v-model="configDialog.form.pdd_client_id" placeholder="pdd client_id" />
            </el-form-item>
            <el-form-item label="Client Secret">
              <el-input
                v-model="configDialog.form.pdd_client_secret"
                type="password"
                show-password
                :placeholder="configDialog.secretSet.pdd_client_secret ? '已配置，留空则不修改' : 'pdd client_secret'"
              />
            </el-form-item>
            <el-form-item label="推广位 PID" class="cfg-span-2">
              <el-input v-model="configDialog.form.pdd_pid" placeholder="pdd pid（可选）" />
            </el-form-item>
          </div>
        </el-form>

        <div class="cfg-test">
          <el-button size="small" :loading="configDialog.pddTesting" @click="testPdd">
            测试拉取
          </el-button>
          <span>使用当前表单值试拉，不写入数据库</span>
        </div>

        <div
          v-if="configDialog.pddResult"
          class="cfg-test-result"
          :class="{ 'is-error': !configDialog.pddResult.ok }"
          role="status"
        >
          <p v-if="configDialog.pddResult.ok">
            拉取成功，共 {{ configDialog.pddResult.count }} 条
            <span v-if="configDialog.pddResult.count > 0">
              （示例前 {{ configDialog.pddResult.items.length }} 条）
            </span>
          </p>
          <p v-else>测试失败：{{ configDialog.pddResult.error }}</p>
          <ol v-if="configDialog.pddResult.ok && configDialog.pddResult.items.length">
            <li v-for="(it, i) in configDialog.pddResult.items" :key="i">
              <span class="cfg-test-title">{{ it.title }}</span>
              <span v-if="it.price !== null && it.price !== undefined" class="num">¥{{ it.price }}</span>
              <span v-else-if="it.price_text" class="muted">{{ it.price_text }}</span>
            </li>
          </ol>
        </div>
      </section>

      <div class="cfg-retention">
        <span class="cfg-retention-label">数据保留</span>
        <label>
          自动采集福利
          <el-select
            v-model="configDialog.form.deals_retention_days"
            size="small"
            style="width: 100px"
          >
            <el-option
              v-for="d in DEAL_RETENTION_OPTIONS"
              :key="d"
              :label="`${d} 天`"
              :value="d"
            />
          </el-select>
        </label>
        <label>
          点击明细
          <el-select
            v-model="configDialog.form.click_retention_days"
            size="small"
            style="width: 100px"
          >
            <el-option
              v-for="d in CLICK_RETENTION_OPTIONS"
              :key="d"
              :label="`${d} 天`"
              :value="d"
            />
          </el-select>
        </label>
        <span class="cfg-retention-hint">手工录入的福利不会被清理</span>
      </div>

      <template #footer>
        <div class="cfg-footer">
          <div class="cfg-foot-left">
            <span>定时采集</span>
            <el-select
              v-model="configDialog.form.deals_interval_minutes"
              size="small"
              style="width: 118px"
            >
              <el-option
                v-for="m in INTERVAL_OPTIONS"
                :key="m"
                :label="`每 ${m} 分钟`"
                :value="m"
              />
            </el-select>
          </div>
          <div class="cfg-foot-actions">
            <el-button @click="configDialog.visible = false">取消</el-button>
            <el-button
              type="primary"
              :loading="configDialog.saving"
              @click="saveConfig"
            >
              保存配置
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.deals-admin {
  width: 100%;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-5);
  border-bottom: 2px solid var(--ink);
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-4);
  flex-wrap: wrap;
}

h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  letter-spacing: 0.05em;
}

.sub {
  margin: var(--space-1) 0 0;
  font-size: var(--text-sm);
  color: var(--ink-4);
}

.head-actions {
  display: flex;
  gap: var(--space-2);
}

.panel {
  background: var(--admin-surface);
  border: 1px solid var(--line);
  padding: var(--space-3) var(--space-4);
  margin-bottom: var(--space-4);
}

.collect-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-wrap: wrap;
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-3);
  border-bottom: 1px solid var(--line-soft);
}

.panel-sub {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.spacer {
  flex: 1;
}

.filter-row {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.table {
  width: 100%;
}

.tag {
  margin-right: 4px;
}

.muted {
  color: var(--ink-4);
}

.num {
  font-family: var(--font-num);
}

.pager {
  display: flex;
  justify-content: flex-end;
  padding-top: var(--space-3);
}

.manage-add {
  display: flex;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.manage-table {
  width: 100%;
}

/* ---------- 福利源配置弹窗 ---------- */
.cfg-head h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-xl);
  letter-spacing: 0.06em;
  color: var(--ink);
}

.cfg-dialog :deep(.el-dialog__body) {
  max-height: min(72vh, 640px);
  overflow: auto;
}

.cfg-head p {
  margin: var(--space-1) 0 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.03em;
}

.cfg-tabs {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.cfg-tab {
  position: relative;
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-2);
  padding: 10px var(--space-2) 9px var(--space-3);
  text-align: left;
  background: var(--admin-subtle);
  border: 1px solid var(--line);
  border-top: 2px solid transparent;
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: inherit;
  font: inherit;
  transition: background 0.16s, border-color 0.16s;
}

.cfg-tab:hover {
  background: var(--admin-hover);
}

.cfg-tab.on {
  background: var(--admin-surface);
  border-color: var(--line);
  border-top-color: var(--deal);
}

.cfg-tab:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}

.cfg-tab-ico {
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink-4);
  background: var(--admin-surface);
}

.cfg-tab.on .cfg-tab-ico {
  color: var(--ink);
  border-color: var(--ink-4);
}

.cfg-tab-ico svg {
  width: 15px;
  height: 15px;
}

.cfg-tab-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 1px;
}

.cfg-tab-name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
  letter-spacing: 0.04em;
}

.cfg-tab-state {
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-4);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cfg-tab-state[data-tone='ok'] {
  color: #047857;
}

.cfg-tab-state[data-tone='warn'] {
  color: var(--gold);
}

.cfg-tab-led {
  width: 6px;
  height: 6px;
  flex: none;
  align-self: start;
  margin-top: 4px;
  border-radius: 50%;
  background: var(--down);
  box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.12);
}

.cfg-panel {
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  padding: var(--space-4) var(--space-4) var(--space-3);
  background: var(--admin-surface);
}

.cfg-panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-3);
  border-bottom: 1px solid var(--line-soft);
}

.cfg-panel-head h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.06em;
}

.cfg-panel-head p {
  margin: var(--space-1) 0 0;
  max-width: 46ch;
  font-size: var(--text-xs);
  line-height: 1.6;
  color: var(--ink-4);
}

.cfg-switch {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex: none;
  font-size: var(--text-xs);
  color: var(--ink-3);
  white-space: nowrap;
}

.cfg-note {
  margin: 0;
  padding: var(--space-3);
  background: var(--admin-subtle);
  border-left: 2px solid var(--line);
  font-size: var(--text-sm);
  line-height: 1.7;
  color: var(--ink-3);
}

.cfg-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: var(--space-4);
}

.cfg-span-2 {
  grid-column: 1 / -1;
}

.cfg-form :deep(.el-form-item) {
  margin-bottom: var(--space-3);
}

.cfg-form :deep(.el-form-item__label) {
  padding: 0 0 4px;
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-3);
  letter-spacing: 0.03em;
}

.cfg-test {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding-top: var(--space-1);
}

.cfg-test span {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.cfg-hint {
  margin: var(--space-1) 0 0;
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-4);
}

.cfg-hint-error {
  color: #92400E;
}

.cfg-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

.cfg-retention {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-top: var(--space-3);
  padding-top: var(--space-3);
  border-top: 1px solid var(--line-soft);
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.cfg-retention-label {
  color: var(--ink-3);
  letter-spacing: 0.04em;
}

.cfg-retention label {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
}

.cfg-retention-hint {
  margin-left: auto;
}

.cfg-foot-left {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-xs);
  color: var(--ink-4);
  white-space: nowrap;
}

.cfg-foot-actions {
  display: flex;
  gap: var(--space-2);
}

.cfg-test-result {
  margin-top: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--line);
  border-left: 3px solid var(--down);
  background: var(--tint-ok);
  font-size: var(--text-sm);
  max-height: 200px;
  overflow: auto;
}

.cfg-test-result.is-error {
  border-left-color: var(--gold);
  background: var(--tint-warn);
  color: #92400E;
}

.cfg-test-result p {
  margin: 0;
  line-height: 1.6;
}

.cfg-test-result p + ol {
  margin-top: var(--space-1);
}

.cfg-test-result ol {
  margin: 0;
  padding-left: 1.4em;
  display: grid;
  gap: 3px;
}

.cfg-test-title {
  display: inline-block;
  max-width: 74%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
  margin-right: var(--space-2);
}

@media (max-width: 560px) {
  .cfg-tabs,
  .cfg-grid {
    grid-template-columns: 1fr;
  }
}
</style>
