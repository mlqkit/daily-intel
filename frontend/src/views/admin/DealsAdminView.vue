<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import 'element-plus/es/components/message-box/style/css'
import { DataLine, Delete, Edit, Plus, Refresh, Setting, Upload } from '@element-plus/icons-vue'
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
  sources: [],
  secretSet: {},
  form: {},
})

const ALL_SOURCES = [
  { value: 'zhizhizhi', label: '值得海淘' },
  { value: 'taobao', label: '淘宝联盟' },
  { value: 'pdd', label: '多多进宝' },
]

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
      taobao_app_key: c.taobao_app_key || '',
      taobao_app_secret: '',
      taobao_pid: c.taobao_pid || '',
      taobao_adzone_id: c.taobao_adzone_id || '',
      taobao_material_id: c.taobao_material_id || '3756',
      pdd_client_id: c.pdd_client_id || '',
      pdd_client_secret: '',
      pdd_pid: c.pdd_pid || '',
    }
    configDialog.testResult = null
    configDialog.visible = true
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
      taobao_material_id: f.taobao_material_id?.trim() || undefined,
    })
    configDialog.testResult = res
  } catch (e) {
    configDialog.testResult = { ok: false, count: 0, items: [], error: e.message }
  } finally {
    configDialog.testing = false
  }
}

async function saveConfig() {
  configDialog.saving = true
  try {
    const payload = { ...configDialog.form, deals_sources: configDialog.sources.join(',') }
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
    <el-dialog v-model="configDialog.visible" title="福利源账号配置" width="600px">
      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="淘宝联盟需开放平台 appkey/secret + 推广位 adzone_id；多多进宝需 client_id/secret + pid。账号本身不能直接调接口。"
        style="margin-bottom: 16px"
      />
      <el-form label-width="120px">
        <el-form-item label="启用的采集源">
          <el-checkbox-group v-model="configDialog.sources">
            <el-checkbox v-for="s in ALL_SOURCES" :key="s.value" :value="s.value">{{ s.label }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-divider content-position="left">淘宝联盟</el-divider>
        <div class="test-row">
          <el-button size="small" :loading="configDialog.testing" @click="testTaobao">测试拉取</el-button>
          <span class="panel-sub">使用当前表单值，未保存也可测试；不会写入数据库</span>
        </div>
        <div
          v-if="configDialog.testResult"
          class="test-result"
          :class="{ 'is-error': !configDialog.testResult.ok }"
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
              <span class="test-title">{{ it.title }}</span>
              <span v-if="it.price !== null && it.price !== undefined" class="num">¥{{ it.price }}</span>
              <span v-else-if="it.price_text" class="muted">{{ it.price_text }}</span>
            </li>
          </ol>
        </div>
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
          <el-input v-model="configDialog.form.taobao_pid" placeholder="推广位管理里的 mm_xxx_xxx_xxx，填了可不填 adzone_id" />
        </el-form-item>
        <el-form-item label="adzone_id">
          <el-input v-model="configDialog.form.taobao_adzone_id" placeholder="推广位 ID（PID 最后一段数字），不是媒体备案 ID" />
        </el-form-item>
        <el-form-item label="物料 ID">
          <el-input v-model="configDialog.form.taobao_material_id" placeholder="物料精选库 ID，默认 3756（好券直播-综合）" />
        </el-form-item>
        <el-divider content-position="left">多多进宝</el-divider>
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
        <el-form-item label="推广位 PID">
          <el-input v-model="configDialog.form.pdd_pid" placeholder="pdd pid" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="configDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="configDialog.saving" @click="saveConfig">保存</el-button>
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

.test-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-2);
}

.test-result {
  border: 1px solid var(--line);
  background: var(--admin-surface);
  padding: var(--space-2) var(--space-3);
  margin-bottom: var(--space-3);
  font-size: var(--text-sm);
  max-height: 220px;
  overflow: auto;
}

.test-result.is-error {
  border-color: #e6a23c;
  color: #b26a00;
}

.test-result p {
  margin: 0 0 var(--space-1);
}

.test-result ol {
  margin: 0;
  padding-left: 1.4em;
  display: grid;
  gap: 4px;
}

.test-title {
  display: inline-block;
  max-width: 72%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
  margin-right: var(--space-2);
}
</style>
