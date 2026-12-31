<template>
  <div class="art-full-height">
    <ElContainer class="h-full">
      <!-- 左侧导航 -->
      <ElAside width="236px" class="nav-aside">
        <ElCard shadow="never" class="h-full nav-card">
          <template #header>
            <div class="workspace-brand">
              <span class="workspace-brand__mark">PD</span>
              <div>
                <strong>商品部工作台</strong>
                <span>Product Operations</span>
              </div>
            </div>
          </template>

          <ElMenu
            :default-active="activeTab"
            :default-openeds="['group-report', 'group-basic']"
            class="nav-menu"
            @select="handleNavSelect"
          >
            <ElMenuItem index="dashboard">
              <span>仪表盘</span>
            </ElMenuItem>
            <ElSubMenu v-for="group in menuGroups" :key="group.index" :index="group.index">
              <template #title>
                <span>{{ group.title }}</span>
              </template>
              <ElMenuItem
                v-for="tab in getTabsByGroup(group.names)"
                :key="tab.name"
                :index="tab.name"
              >
                <span>{{ tab.label }}</span>
              </ElMenuItem>
            </ElSubMenu>
          </ElMenu>
        </ElCard>
      </ElAside>

      <!-- 右侧主内容区 -->
      <ElMain class="main-content">
        <!-- 仪表盘：经营数据总览 -->
        <template v-if="isDashboardTab">
          <div v-loading="loading" class="dashboard-view">
            <header class="page-header dashboard-header">
              <div>
                <span class="page-eyebrow">商品经营分析</span>
                <h1>经营数据总览</h1>
                <p>统计周期：{{ dashboardPeriodText }} · 目标按开始日期所在月份汇总</p>
              </div>
              <div class="filter-bar dashboard-filter">
                <ElDatePicker
                  v-model="dashboardDateRange"
                  type="daterange"
                  value-format="YYYY-MM-DD"
                  range-separator="至"
                  start-placeholder="开始日期"
                  end-placeholder="结束日期"
                  :clearable="false"
                  class="date-range-picker"
                  @keyup.enter="loadDashboardData"
                />
                <ElButton type="primary" :loading="loading" @click="loadDashboardData">
                  查询
                </ElButton>
                <ElButton :disabled="loading" @click="handleDashboardReset">重置</ElButton>
              </div>
            </header>

            <section class="metric-grid" aria-label="核心经营指标">
              <article v-for="item in dashboardCards" :key="item.key" class="metric-card">
                <div class="metric-card__top">
                  <span>{{ item.title }}</span>
                  <span class="metric-badge">{{ item.badge }}</span>
                </div>
                <div class="metric-value">
                  <ArtCountTo
                    :target="item.value"
                    :duration="700"
                    :decimals="item.kind === 'rate' ? 1 : 0"
                    separator=","
                  />
                  <span v-if="item.suffix">{{ item.suffix }}</span>
                </div>
                <ElProgress
                  v-if="item.kind === 'rate'"
                  class="metric-progress"
                  :percentage="Math.min(Math.max(item.value, 0), 100)"
                  :stroke-width="6"
                  :show-text="false"
                  color="#4f46e5"
                />
                <p class="metric-helper">{{ item.helper }}</p>
              </article>
            </section>

            <section class="chart-grid" aria-label="经营分析图表">
              <article class="chart-card">
                <div class="chart-card__header">
                  <div>
                    <h2>渠道目标与实际销售对比</h2>
                    <p>热销与主推分别对比，数量单位：件</p>
                  </div>
                </div>
                <div ref="qudaoCompareRef" class="chart-canvas"></div>
              </article>
              <article class="chart-card">
                <div class="chart-card__header">
                  <div>
                    <h2>渠道销售分布</h2>
                    <p>热销、清仓与新款净实销排行，不叠加主推指标</p>
                  </div>
                </div>
                <div ref="qudaoRankRef" class="chart-canvas"></div>
              </article>
              <article class="chart-card">
                <div class="chart-card__header">
                  <div>
                    <h2>销售属性分布</h2>
                    <p>各属性正净实销占正净实销总量的比例</p>
                  </div>
                </div>
                <div ref="xssxPieRef" class="chart-canvas"></div>
              </article>
              <article class="chart-card">
                <div class="chart-card__header">
                  <div>
                    <h2>目标完成情况</h2>
                    <p>各渠道热销与主推完成率对比</p>
                  </div>
                </div>
                <div ref="completionRef" class="chart-canvas"></div>
              </article>
            </section>
          </div>
        </template>

        <!-- 基础数据 / 报表视图 -->
        <template v-else>
          <div class="table-page">
            <header class="page-header content-header">
              <div>
                <span class="page-eyebrow">{{ isReportTab ? '经营报表' : '基础数据' }}</span>
                <h1>{{ currentTabLabel }}</h1>
                <p>{{ currentTabDescription }}</p>
              </div>
              <div v-if="isReportTab" class="period-chip">
                <span class="period-dot"></span>
                {{ reportPeriodText }}
              </div>
            </header>

            <section class="filter-card" aria-label="数据筛选">
              <div class="filter-card__label">
                <strong>{{ isReportTab ? '统计周期' : '筛选条件' }}</strong>
                <span>{{ isReportTab ? '日期包含开始日与结束日' : '支持多条件组合查询' }}</span>
              </div>
              <div class="search-form">
                <div v-for="field in searchFields" :key="field.key" class="search-item">
                  <span v-if="field.type !== 'daterange'" class="search-label">{{
                    field.label
                  }}</span>
                  <ElSelect
                    v-if="field.type === 'select'"
                    v-model="searchForm[field.key]"
                    clearable
                    placeholder="全部"
                    class="filter-select"
                  >
                    <ElOption
                      v-for="opt in field.options"
                      :key="String(opt.value)"
                      :label="opt.label"
                      :value="opt.value"
                    />
                  </ElSelect>
                  <ElDatePicker
                    v-else-if="field.type === 'daterange'"
                    v-model="searchForm[field.key]"
                    type="daterange"
                    value-format="YYYY-MM-DD"
                    range-separator="至"
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    :clearable="false"
                    class="date-range-picker"
                    @keyup.enter="handleSearch"
                  />
                  <ElInput
                    v-else
                    v-model="searchForm[field.key]"
                    clearable
                    :placeholder="`请输入${field.label}`"
                    class="filter-input"
                    @keyup.enter="handleSearch"
                  />
                </div>
                <div class="filter-actions">
                  <ElButton type="primary" :loading="loading" @click="handleSearch">查询</ElButton>
                  <ElButton :disabled="loading" @click="handleReset">重置</ElButton>
                </div>
              </div>
            </section>

            <!-- 表格卡片 -->
            <ElCard
              class="art-table-card"
              :class="{
                'report-table-card': isReportTab,
                'sku-table-card': activeTab === 'baobiaoXkKx'
              }"
              shadow="never"
            >
              <ArtTableHeader :loading="loading" v-model:columns="columnChecks" @refresh="loadList">
                <template #left>
                  <div v-if="isReportTab" class="table-summary">
                    <strong>{{ list.length }} 条数据</strong>
                    <span v-if="activeTab === 'baobiaoXkKx'"
                      >关键列已固定，可横向滚动查看全部指标</span
                    >
                    <span v-else-if="activeTab === 'baobiaoBySPU'"
                      >按 SPU 与渠道汇总，仅展示有目标的数据（销售数量＝实发-实退）</span
                    >
                    <span v-else-if="hasTotalRow">明细与总计采用相同统计口径</span>
                    <span v-else>数据按渠道汇总展示</span>
                  </div>
                  <template v-else>
                    <ElButton
                      v-auth="'product-dp:btn:add'"
                      type="primary"
                      size="small"
                      :icon="Plus"
                      @click="handleAdd"
                    >
                      新增
                    </ElButton>
                    <ElButton
                      v-auth="'product-dp:btn:delete'"
                      type="danger"
                      size="small"
                      :icon="Delete"
                      :disabled="!selectedRows.length"
                      @click="handleBatchDelete"
                    >
                      批量删除
                    </ElButton>
                  </template>
                </template>
              </ArtTableHeader>

              <ArtTable
                :data="pagedList"
                :loading="loading"
                :columns="columns"
                :pagination="needPagination ? pagination : undefined"
                :pagination-options="{ align: 'right', pageSizes: [10, 20, 50, 100] }"
                :row-key="tableRowKey"
                :row-class-name="getTableRowClass"
                :scrollbar-always-on="activeTab === 'baobiaoXkKx'"
                @selection-change="handleSelectionChange"
                @pagination:size-change="handleSizeChange"
                @pagination:current-change="handleCurrentChange"
              />
            </ElCard>
          </div>
        </template>
      </ElMain>
    </ElContainer>

    <!-- 新增/编辑对话框 -->
    <ElDialog
      v-model="dialogVisible"
      :title="editId ? '编辑' : '新增'"
      width="560px"
      :close-on-click-modal="false"
    >
      <ElForm :model="form" label-width="100px">
        <ElFormItem
          v-for="field in formFields"
          :key="field.key"
          :label="field.label"
          :required="field.required"
        >
          <ElSelect
            v-if="field.type === 'select'"
            v-model="form[field.key]"
            placeholder="请选择"
            style="width: 100%"
          >
            <ElOption
              v-for="opt in field.options"
              :key="String(opt.value)"
              :label="opt.label"
              :value="opt.value"
            />
          </ElSelect>
          <ElInputNumber
            v-else-if="field.type === 'number'"
            v-model="form[field.key]"
            :controls="false"
            placeholder="请输入"
            style="width: 100%"
          />
          <ElInput v-else v-model="form[field.key]" placeholder="请输入" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton size="small" @click="dialogVisible = false">取消</ElButton>
        <ElButton size="small" type="primary" :loading="submitting" @click="handleSubmit">
          确定
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import { computed, h, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
  import {
    ElAside,
    ElButton,
    ElCard,
    ElContainer,
    ElDatePicker,
    ElDialog,
    ElForm,
    ElFormItem,
    ElInput,
    ElInputNumber,
    ElMain,
    ElMenu,
    ElMenuItem,
    ElMessage,
    ElMessageBox,
    ElOption,
    ElSelect,
    ElSubMenu
  } from 'element-plus'
  import { Delete, Plus } from '@element-plus/icons-vue'
  import * as echarts from 'echarts'
  import { storeToRefs } from 'pinia'
  import ArtTable from '@/components/core/tables/art-table/index.vue'
  import ArtTableHeader from '@/components/core/tables/art-table-header/index.vue'
  import ArtCountTo from '@/components/core/text-effect/art-count-to/index.vue'
  import { usePermission } from '@/composables/usePermission'
  import { useSettingStore } from '@/store/modules/setting'
  import type {
    BaobiaoBySPUParams,
    BaobiaoXkKxParams,
    BaobiaoXlChurukuParams,
    BaobiaoXlQudaoMubiaoParams,
    BaobiaoXlXssxParams
  } from '@/api/workspace-product-dp'
  import type { ColumnOption } from '@/types/component'
  import {
    fetchBaobiaoBySPU,
    fetchBaobiaoXkKx,
    fetchBaobiaoXlChuruku,
    fetchBaobiaoXlQudaoMubiao,
    fetchBaobiaoXlXssx,
    fetchAddDianpu,
    fetchAddMubiao,
    fetchAddShangpin,
    fetchDeleteDianpu,
    fetchDeleteDianpuList,
    fetchDeleteMubiao,
    fetchDeleteMubiaoList,
    fetchDeleteShangpin,
    fetchDeleteShangpinList,
    fetchDianpuList,
    fetchMubiaoList,
    fetchShangpinList,
    fetchUpdateDianpu,
    fetchUpdateMubiao,
    fetchUpdateShangpin
  } from '@/api/workspace-product-dp'

  defineOptions({ name: 'ProductDp' })

  const { hasPermission } = usePermission()

  interface FieldConfig {
    key: string
    label: string
    type?: 'input' | 'number' | 'select' | 'daterange' | 'percent'
    options?: Array<{ label: string; value: string | number }>
    inTable?: boolean
    inSearch?: boolean
    inForm?: boolean
    required?: boolean
    fixed?: boolean | 'left' | 'right'
  }

  const SHANGPIN_FIELDS: FieldConfig[] = [
    {
      key: 'shangpin_bianma',
      label: '商品编码',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'kuanshi_bianma', label: '款式编码', inTable: true, inSearch: true, inForm: true },
    { key: 'yanse', label: '颜色', inTable: true, inSearch: true, inForm: true },
    { key: 'xiaoshou_shuxing', label: '销售属性', inTable: true, inForm: true },
    { key: 'duiying_kuanhao', label: '对应款号', inTable: true, inForm: true },
    { key: 'duiying_banhao', label: '对应板号', inTable: true, inForm: true },
    { key: 'pinlei_fengge', label: '品类风格', inTable: true, inSearch: true, inForm: true },
    { key: 'daxiao_hao', label: '大小号', inTable: true, inForm: true },
    { key: 'biaoji', label: '标记', inTable: true, inForm: true }
  ]

  const DIANPU_FIELDS: FieldConfig[] = [
    {
      key: 'dianpu_mingcheng',
      label: '店铺名称',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'qudao', label: '渠道', inTable: true, inSearch: true, inForm: true },
    { key: 'bc_duan', label: 'B/C端', inTable: true, inSearch: true, inForm: true },
    {
      key: 'xianshang_xianxia_leixing',
      label: '线上线下类型',
      inTable: true,
      inSearch: true,
      inForm: true
    }
  ]

  const MUBIAO_FIELDS: FieldConfig[] = [
    {
      key: 'shangpin_bianma',
      label: '商品编码',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'yuefen', label: '月份', type: 'number', inTable: true, inSearch: true, inForm: true },
    { key: 'qudao', label: '渠道', inTable: true, inSearch: true, inForm: true },
    { key: 'mubiao', label: '目标', type: 'number', inTable: true, inForm: true },
    {
      key: 'is_zhutui',
      label: '是否主推',
      type: 'select',
      options: [
        { label: '是', value: 1 },
        { label: '否', value: 0 }
      ],
      inTable: true,
      inSearch: true,
      inForm: true
    }
  ]

  // 销量-销售属性报表：dateRange 仅用于筛选，不进表格；percent 列按百分比展示
  const BAOBIAO_XL_XSSX_FIELDS: FieldConfig[] = [
    { key: 'dateRange', label: '查询日期', type: 'daterange', inSearch: true },
    { key: 'xiaoshou_shuxing', label: '销售属性', inTable: true },
    { key: 'shifa_danshu', label: '实发单数', inTable: true },
    { key: 'shifa_shuliang', label: '实发数量', inTable: true },
    { key: 'dangqi_shitui_shuliang', label: '当期实退数量', inTable: true },
    { key: 'shifa_jian_shitui', label: '实发-实退', inTable: true },
    { key: 'tuihuo_lv', label: '退货率', type: 'percent', inTable: true },
    { key: 'shifa_jian_shitui_zhanbi', label: '实发-实退占比', type: 'percent', inTable: true }
  ]

  // 渠道维度-热销目标报表：两个完成率按百分比展示，其余为数量
  const BAOBIAO_XL_QUDAO_MUBIAO_FIELDS: FieldConfig[] = [
    { key: 'dateRange', label: '查询日期', type: 'daterange', inSearch: true },
    { key: 'qudao', label: '渠道', inTable: true },
    { key: 'resao_mubiao', label: '热销目标', inTable: true },
    { key: 'resao_shiji', label: '热销实际', inTable: true },
    { key: 'resao_wanchenglv', label: '热销完成率', type: 'percent', inTable: true },
    { key: 'zhutui_mubiao', label: '主推目标', inTable: true },
    { key: 'zhutui_shixiao', label: '主推款实销', inTable: true },
    { key: 'zhutui_wanchenglv', label: '主推完成率', type: 'percent', inTable: true },
    { key: 'qingcang_xiaoliang', label: '清仓销量', inTable: true },
    { key: 'xinkuan_xiaoliang', label: '新款销量', inTable: true }
  ]

  // 销量-出入库报表：4 个比率列按百分比展示，其余为数量；含总计行
  const BAOBIAO_XL_CHURUKU_FIELDS: FieldConfig[] = [
    { key: 'dateRange', label: '查询日期', type: 'daterange', inSearch: true },
    { key: 'xiaoshou_shuxing', label: '销售属性', inTable: true },
    { key: 'qichu_shuliang', label: '期初数量', inTable: true },
    { key: 'qimo_shuliang', label: '期末数量', inTable: true },
    { key: 'shifa_jian_shitui', label: '实发-实退', inTable: true },
    { key: 'caigou_jincang', label: '采购进仓', inTable: true },
    { key: 'diaobo_ru', label: '调拨入仓', inTable: true },
    { key: 'diaobo_chu', label: '调拨出仓', inTable: true },
    { key: 'kucun_zengjia', label: '库存增加', inTable: true },
    { key: 'zengzhang_lv', label: '增长率', type: 'percent', inTable: true },
    { key: 'qichu_zhanbi', label: '期初库存占比', type: 'percent', inTable: true },
    { key: 'qimo_zhanbi', label: '期末库存占比', type: 'percent', inTable: true },
    { key: 'shifa_shitui_zhanbi', label: '实发-实退占比', type: 'percent', inTable: true }
  ]

  // 新款明细报表：按 SKU 展示，4 个比率列按百分比展示；无总计行
  const BAOBIAO_XK_KX_FIELDS: FieldConfig[] = [
    { key: 'dateRange', label: '查询日期', type: 'daterange', inSearch: true },
    { key: 'duiying_kuanhao', label: '对应款号', inTable: true, fixed: 'left' },
    { key: 'duiying_banhao', label: '对应板号', inTable: true, fixed: 'left' },
    { key: 'shangpin_bianma', label: '商品编码', inTable: true, fixed: 'left' },
    { key: 'shoudan_shuliang', label: '首单数量', inTable: true },
    { key: 'fandan_shuliang', label: '翻单数量', inTable: true },
    { key: 'xiadan_heji', label: '下单合计', inTable: true },
    { key: 'kucun', label: '库存', inTable: true },
    { key: 'zaitou', label: '在途', inTable: true },
    { key: 'kucun_jia_zaitou', label: '库存+在途', inTable: true },
    { key: 'jin7ri_xiaoshou', label: '近7天销售', inTable: true },
    { key: 'jin15ri_xiaoshou', label: '近15天销售', inTable: true },
    { key: 'zong_shixiao_shuliang', label: '总实销数量', inTable: true },
    { key: 'wanchenglv_huihuo', label: '完成率(回货)', type: 'percent', inTable: true },
    { key: 'wanchenglv_dingdan', label: '完成率(订单)', type: 'percent', inTable: true },
    { key: 'xinmeiti_shixiao', label: '新媒体实销', inTable: true },
    { key: 'tianmao_shixiao', label: '天猫实销', inTable: true },
    { key: 'pinduoduo_shixiao', label: '拼多多实销', inTable: true },
    { key: 'jingdong_shixiao', label: '京东实销', inTable: true },
    { key: 'b_duan_shixiao', label: 'B端实销', inTable: true },
    { key: 'c_duan_shixiao', label: 'C端实销', inTable: true },
    { key: 'zong_shifa_shuliang', label: '总实发数量', inTable: true },
    { key: 'dangqi_shitui_shuliang', label: '当期实退数量', inTable: true },
    { key: 'tuihuo_lv', label: '退货率', type: 'percent', inTable: true },
    { key: 'jin30ri_kuxiaobi', label: '近30天库销比', type: 'percent', inTable: true },
    { key: 'kucun_chengben', label: '库存成本', inTable: true }
  ]

  // SPU 维度报表：按 SPU + 渠道汇总目标与销售数量（实发-实退）；无总计行
  const QUDAO_OPTIONS = [
    { label: '新媒体', value: '新媒体' },
    { label: '天猫', value: '天猫' },
    { label: '拼多多', value: '拼多多' },
    { label: '京东', value: '京东' },
    { label: 'TK', value: 'TK' },
    { label: 'B端', value: 'B端' }
  ]
  const BAOBIAO_BY_SPU_FIELDS: FieldConfig[] = [
    { key: 'dateRange', label: '查询日期', type: 'daterange', inSearch: true },
    { key: 'spu', label: 'SPU', inTable: true, fixed: 'left' },
    {
      key: 'qudao',
      label: '渠道',
      type: 'select',
      options: QUDAO_OPTIONS,
      inSearch: true,
      inTable: true,
      fixed: 'left'
    },
    { key: 'mubiao', label: '目标', inTable: true },
    { key: 'xiaoshou_shuliang', label: '销售数量', inTable: true },
    { key: 'wanchenglv', label: '完成率', type: 'percent', inTable: true }
  ]

  const tabs = [
    { name: 'shangpin', label: '商品信息', fields: SHANGPIN_FIELDS },
    { name: 'dianpu', label: '店铺信息', fields: DIANPU_FIELDS },
    { name: 'mubiao', label: '目标管理', fields: MUBIAO_FIELDS },
    { name: 'baobiaoXlXssx', label: '销量-销售属性报表', fields: BAOBIAO_XL_XSSX_FIELDS },
    {
      name: 'baobiaoXlQudaoMubiao',
      label: '渠道-热销目标报表',
      fields: BAOBIAO_XL_QUDAO_MUBIAO_FIELDS
    },
    {
      name: 'baobiaoXlChuruku',
      label: '销量-出入库报表',
      fields: BAOBIAO_XL_CHURUKU_FIELDS
    },
    {
      name: 'baobiaoXkKx',
      label: '新款明细报表',
      fields: BAOBIAO_XK_KX_FIELDS
    },
    {
      name: 'baobiaoBySPU',
      label: 'SPU-目标销售报表',
      fields: BAOBIAO_BY_SPU_FIELDS
    }
  ]

  // 左侧菜单分组：报表在前、基础数据在后
  const menuGroups = [
    {
      index: 'group-report',
      title: '报表',
      names: [
        'baobiaoXlXssx',
        'baobiaoXlQudaoMubiao',
        'baobiaoXlChuruku',
        'baobiaoXkKx',
        'baobiaoBySPU'
      ]
    },
    {
      index: 'group-basic',
      title: '基础数据',
      names: ['shangpin', 'dianpu', 'mubiao']
    }
  ]
  const getTabsByGroup = (names: string[]) => tabs.filter((t) => names.includes(t.name))
  const currentTab = computed(() => tabs.find((t) => t.name === activeTab.value))
  const currentTabLabel = computed(() => currentTab.value?.label || '')
  const reportDescriptions: Record<string, string> = {
    baobiaoXlXssx: '按销售属性汇总实发、实退与净实销，观察销售结构和退货水平。',
    baobiaoXlQudaoMubiao: '对比各渠道热销及主推目标与实际，兼顾清仓和新款销售表现。',
    baobiaoXlChuruku: '结合期初、期末库存快照与区间出入库数据，分析库存变化和销售贡献。',
    baobiaoXkKx: '按 SKU 汇总采购、库存、渠道实销和完成率，聚焦新款经营细节。',
    baobiaoBySPU: '按 SPU 与渠道汇总目标与销售数量（实发-实退），目标取起始月。'
  }
  const basicDescriptions: Record<string, string> = {
    shangpin: '维护商品编码、款式与销售属性等基础档案。',
    dianpu: '维护店铺所属渠道、B/C 端和线上线下类型。',
    mubiao: '按月份、商品与渠道维护销售目标及主推标记。'
  }
  const currentTabDescription = computed(
    () => reportDescriptions[activeTab.value] || basicDescriptions[activeTab.value] || ''
  )
  const reportPeriodText = computed(() => {
    const range = searchForm.dateRange
    return Array.isArray(range) && range.length === 2
      ? `${range[0]} 至 ${range[1]}`
      : '尚未选择统计周期'
  })
  const hasTotalRow = computed(() => list.value.some((row) => row.__isTotal))

  // 五个报表都是只读视图，共用日期筛选、无操作列的行为
  const REPORT_TABS = [
    'baobiaoXlXssx',
    'baobiaoXlQudaoMubiao',
    'baobiaoXlChuruku',
    'baobiaoXkKx',
    'baobiaoBySPU'
  ]
  const isReportTab = computed(() => REPORT_TABS.includes(activeTab.value))
  const isDashboardTab = computed(() => activeTab.value === 'dashboard')
  const tableRowKey = computed(() => {
    if (activeTab.value === 'baobiaoXlQudaoMubiao') return 'qudao'
    if (activeTab.value === 'baobiaoXkKx') return 'shangpin_bianma'
    if (activeTab.value === 'baobiaoBySPU') return '__rowKey'
    if (activeTab.value === 'baobiaoXlXssx') return 'xiaoshou_shuxing'
    if (activeTab.value === 'baobiaoXlChuruku') return 'xiaoshou_shuxing'
    return 'id'
  })

  // 新款明细与 SPU 报表接口一次性返回全部明细，前端本地切片分页
  const isLocalPagedReport = computed(
    () => activeTab.value === 'baobiaoXkKx' || activeTab.value === 'baobiaoBySPU'
  )
  const needPagination = computed(() => !isReportTab.value || isLocalPagedReport.value)
  const pagedList = computed(() => {
    if (!isLocalPagedReport.value) return list.value
    const start = (pagination.current - 1) * pagination.size
    return list.value.slice(start, start + pagination.size)
  })

  /** 报表默认查询本月（月初至今天），避免日期为空导致后端校验失败 */
  const getDefaultDateRange = (): string[] => {
    const format = (d: Date) => {
      const y = d.getFullYear()
      const m = String(d.getMonth() + 1).padStart(2, '0')
      const day = String(d.getDate()).padStart(2, '0')
      return `${y}-${m}-${day}`
    }
    const end = new Date()
    const start = new Date(end.getFullYear(), end.getMonth(), 1)
    return [format(start), format(end)]
  }

  const activeTab = ref('dashboard')
  const loading = ref(false)
  const list = ref<any[]>([])
  const selectedRows = ref<any[]>([])
  const pagination = reactive({ current: 1, size: 10, total: 0 })
  const searchForm = reactive<Record<string, any>>({})
  const dialogVisible = ref(false)
  const submitting = ref(false)
  const editId = ref<number | null>(null)
  const form = reactive<Record<string, any>>({})

  // ==================== 仪表盘看板 ====================
  const settingStore = useSettingStore()
  const { isDark } = storeToRefs(settingStore)

  interface DashboardCard {
    key: string
    title: string
    value: number
    suffix: string
    helper: string
    badge: string
    kind: 'number' | 'rate'
  }

  const dashboardDateRange = ref<string[]>(getDefaultDateRange())
  const dashboardCards = ref<DashboardCard[]>([
    {
      key: 'sales',
      title: '实发-实退总量',
      value: 0,
      suffix: '件',
      helper: '统计周期内各销售属性净实发合计',
      badge: '净实销',
      kind: 'number'
    },
    {
      key: 'stock',
      title: '期末库存',
      value: 0,
      suffix: '件',
      helper: '截至结束日期最近一天的库存快照',
      badge: '时点库存',
      kind: 'number'
    },
    {
      key: 'hot',
      title: '热销完成率',
      value: 0,
      suffix: '%',
      helper: '热销实际 0 / 热销目标 0',
      badge: '实际 / 目标',
      kind: 'rate'
    },
    {
      key: 'main',
      title: '主推完成率',
      value: 0,
      suffix: '%',
      helper: '主推实销 0 / 主推目标 0',
      badge: '实销 / 目标',
      kind: 'rate'
    }
  ])
  const dashboardPeriodText = computed(() =>
    dashboardDateRange.value.length === 2
      ? `${dashboardDateRange.value[0]} 至 ${dashboardDateRange.value[1]}`
      : '请选择日期'
  )

  const qudaoCompareRef = ref<HTMLElement>()
  const qudaoRankRef = ref<HTMLElement>()
  const xssxPieRef = ref<HTMLElement>()
  const completionRef = ref<HTMLElement>()
  let qudaoCompareChart: echarts.ECharts | null = null
  let qudaoRankChart: echarts.ECharts | null = null
  let xssxPieChart: echarts.ECharts | null = null
  let completionChart: echarts.ECharts | null = null
  const dashboardQudaoItems = ref<any[]>([])
  const dashboardChurukuItems = ref<any[]>([])
  const dashboardLoaded = ref(false)
  const chartPalette = ['#4f46e5', '#0f9f8f', '#e8a24c', '#8b5cf6', '#64748b', '#38a3db']

  const getChartTheme = () => ({
    textColor: isDark.value ? '#e5e7eb' : '#172033',
    subTextColor: isDark.value ? '#9ca3af' : '#64748b',
    borderColor: isDark.value ? '#1f2937' : '#ffffff',
    axisLineColor: isDark.value ? '#374151' : '#e2e8f0',
    splitLineColor: isDark.value ? '#303744' : '#eef2f7',
    tooltipBackground: isDark.value ? '#111827' : '#ffffff'
  })

  const baseTooltip = (trigger: 'item' | 'axis') => {
    const theme = getChartTheme()
    return {
      trigger,
      backgroundColor: theme.tooltipBackground,
      borderColor: theme.axisLineColor,
      borderWidth: 1,
      padding: [10, 12],
      textStyle: { color: theme.textColor, fontSize: 12 },
      extraCssText: 'border-radius:8px;box-shadow:0 8px 24px rgba(15,23,42,.10);'
    }
  }

  const numberValue = (v: any): number => {
    const n = Number(v)
    return Number.isFinite(n) ? n : 0
  }

  const currentFields = computed(() => tabs.find((t) => t.name === activeTab.value)?.fields || [])
  const searchFields = computed(() => currentFields.value.filter((f) => f.inSearch))
  const formFields = computed(() => currentFields.value.filter((f) => f.inForm))
  const tableFields = computed(() => currentFields.value.filter((f) => f.inTable))

  const reportDimensionFields = new Set([
    'dateRange',
    'xiaoshou_shuxing',
    'qudao',
    'spu',
    'duiying_kuanhao',
    'duiying_banhao',
    'shangpin_bianma'
  ])
  const emphasizedFields = new Set([
    'shifa_jian_shitui',
    'qimo_shuliang',
    'resao_wanchenglv',
    'zhutui_wanchenglv',
    'wanchenglv',
    'zong_shixiao_shuliang',
    'xiaoshou_shuliang'
  ])
  const isNumericColumn = (field: FieldConfig) =>
    field.type === 'number' ||
    field.type === 'percent' ||
    (isReportTab.value && !reportDimensionFields.has(field.key))
  const formatQuantity = (value: any, key = '') => {
    if (value === null || value === undefined || value === '') return '--'
    const num = Number(value)
    if (!Number.isFinite(num)) return '--'
    return new Intl.NumberFormat('zh-CN', {
      minimumFractionDigits: key === 'kucun_chengben' ? 2 : 0,
      maximumFractionDigits: key === 'kucun_chengben' ? 2 : 0
    }).format(num)
  }

  const formatCell = (col: FieldConfig, value: any) => {
    if (value === null || value === undefined || value === '') return '--'
    if (col.type === 'select' && col.options) {
      const opt = col.options.find((o) => o.value === value)
      return opt ? opt.label : value
    }
    if (col.type === 'percent') {
      const num = Number(value)
      return Number.isFinite(num) ? `${(num * 100).toFixed(2)}%` : '--'
    }
    if (isNumericColumn(col)) return formatQuantity(value, col.key)
    return value
  }

  const buildColumns = (): ColumnOption[] => {
    const cols: ColumnOption[] = []
    // 报表为只读展示，不需要多选、序号和操作列
    if (!isReportTab.value) {
      cols.push(
        { type: 'selection', width: 46, checked: true, disabled: true },
        { type: 'index', width: 60, label: '序号', align: 'center', checked: true, disabled: true }
      )
    }
    for (const field of tableFields.value) {
      const numeric = isNumericColumn(field)
      const col: ColumnOption = {
        prop: field.key,
        label: field.label,
        align: numeric ? 'right' : 'left',
        minWidth: numeric ? 126 : 132,
        showOverflowTooltip: true,
        checked: true,
        className: numeric ? 'numeric-column' : 'text-column'
      }
      if (field.fixed) {
        col.fixed = field.fixed
        col.width = field.key === 'shangpin_bianma' ? 152 : 136
      }
      if (field.type === 'select' || numeric) {
        col.formatter = (row: any) => {
          const text = formatCell(field, row[field.key])
          if (!numeric) return text
          const value = Number(row[field.key])
          return h(
            'span',
            {
              class: [
                'data-cell',
                field.type === 'percent' && 'percent-cell',
                emphasizedFields.has(field.key) && 'emphasis-cell',
                Number.isFinite(value) && value < 0 && 'negative-cell'
              ]
            },
            String(text)
          )
        }
      }
      cols.push(col)
    }
    if (isReportTab.value) return cols
    cols.push({
      prop: 'actions',
      label: '操作',
      width: 140,
      align: 'center',
      fixed: 'right',
      checked: true,
      disabled: true,
      formatter: (row: any) => {
        const buttons = []
        if (hasPermission('product-dp:btn:update')) {
          buttons.push(
            h(
              ElButton,
              { type: 'primary', size: 'small', onClick: () => handleEdit(row) },
              () => '编辑'
            )
          )
        }
        if (hasPermission('product-dp:btn:delete')) {
          buttons.push(
            h(
              ElButton,
              { type: 'danger', size: 'small', onClick: () => handleDelete(row) },
              () => '删除'
            )
          )
        }
        return h('div', { class: 'flex gap-2 justify-center' }, buttons)
      }
    })
    return cols
  }

  const columnChecks = ref<ColumnOption[]>(buildColumns())
  const columns = computed(() => columnChecks.value.filter((c) => c.checked))
  const getTableRowClass = ({ row }: { row: any }) => (row.__isTotal ? 'report-total-row' : '')

  const resetSearch = () => {
    for (const key of Object.keys(searchForm)) {
      delete searchForm[key]
    }
    pagination.current = 1
  }

  const buildParams = () => {
    // 报表接口只接受 start_date / end_date（SPU 报表额外接受 qudao），与列表分页参数不同
    if (isReportTab.value) {
      const params: Record<string, any> = {}
      const range = searchForm.dateRange
      if (Array.isArray(range) && range.length === 2) {
        params.start_date = range[0]
        params.end_date = range[1]
      }
      if (activeTab.value === 'baobiaoBySPU' && searchForm.qudao) {
        params.qudao = searchForm.qudao
      }
      return params
    }
    const params: Record<string, any> = {
      page: pagination.current,
      pageSize: pagination.size
    }
    for (const field of searchFields.value) {
      const value = searchForm[field.key]
      if (value === null || value === undefined || value === '') continue
      if (field.type === 'number') {
        params[field.key] = Number(value)
      } else {
        params[field.key] = value
      }
    }
    return params
  }

  const loadList = async () => {
    loading.value = true
    try {
      const params = buildParams()
      if (isReportTab.value) {
        if (activeTab.value === 'baobiaoBySPU') {
          const response = await fetchBaobiaoBySPU(params as BaobiaoBySPUParams)
          if (response?.success && response.data) {
            // 仅展示有目标（mubiao > 0）的 SPU + 渠道行，附加唯一行键并本地切片分页
            list.value = (response.data.items || [])
              .filter((row: any) => Number(row.mubiao) > 0)
              .map((row: any) => ({
                ...row,
                __rowKey: `${row.spu}__${row.qudao}`
              }))
            pagination.total = list.value.length
          }
        } else if (activeTab.value === 'baobiaoXlQudaoMubiao') {
          const response = await fetchBaobiaoXlQudaoMubiao(params as BaobiaoXlQudaoMubiaoParams)
          if (response?.success && response.data) {
            // 该报表无总计行，直接渲染 6 个渠道明细
            list.value = response.data.items || []
          }
        } else if (activeTab.value === 'baobiaoXkKx') {
          const response = await fetchBaobiaoXkKx(params as BaobiaoXkKxParams)
          if (response?.success && response.data) {
            // 新款明细报表无总计行，直接渲染 SKU 明细
            list.value = response.data.items || []
            pagination.total = list.value.length
          }
        } else if (activeTab.value === 'baobiaoXlChuruku') {
          const response = await fetchBaobiaoXlChuruku(params as BaobiaoXlChurukuParams)
          if (response?.success && response.data) {
            const items = response.data.items || []
            const totalRow = response.data.total
              ? { ...response.data.total, xiaoshou_shuxing: '总计', __isTotal: true }
              : null
            list.value = totalRow ? [...items, totalRow] : items
          }
        } else {
          const response = await fetchBaobiaoXlXssx(params as BaobiaoXlXssxParams)
          if (response?.success && response.data) {
            const items = response.data.items || []
            // 后端已将「总计」行单独返回，追加到表格末尾展示
            const totalRow = response.data.total
              ? { ...response.data.total, xiaoshou_shuxing: '总计', __isTotal: true }
              : null
            list.value = totalRow ? [...items, totalRow] : items
          }
        }
        return
      }
      let response
      if (activeTab.value === 'shangpin') response = await fetchShangpinList(params)
      else if (activeTab.value === 'dianpu') response = await fetchDianpuList(params)
      else response = await fetchMubiaoList(params)
      if (response?.success && response.data) {
        list.value = response.data.result || []
        pagination.total = response.data.total || 0
      }
    } finally {
      loading.value = false
    }
  }

  const handleNavSelect = (name: string) => {
    if (isDashboardTab.value && name !== 'dashboard') disposeDashboardCharts()
    activeTab.value = name
    selectedRows.value = []
    list.value = []
    resetSearch()
    if (name === 'dashboard') {
      dashboardDateRange.value = getDefaultDateRange()
      loadDashboardData()
      return
    }
    if (REPORT_TABS.includes(name)) searchForm.dateRange = getDefaultDateRange()
    if (name === 'baobiaoBySPU') searchForm.qudao = '天猫'
    columnChecks.value = buildColumns()
    loadList()
  }

  const handleSearch = () => {
    if (
      isReportTab.value &&
      (!Array.isArray(searchForm.dateRange) || searchForm.dateRange.length !== 2)
    ) {
      ElMessage.warning('请选择查询日期')
      return
    }
    if (isReportTab.value && searchForm.dateRange[0] > searchForm.dateRange[1]) {
      ElMessage.warning('开始日期不能晚于结束日期')
      return
    }
    pagination.current = 1
    loadList()
  }

  const handleReset = () => {
    resetSearch()
    if (isReportTab.value) searchForm.dateRange = getDefaultDateRange()
    if (activeTab.value === 'baobiaoBySPU') searchForm.qudao = '天猫'
    loadList()
  }

  const handleSizeChange = (size: number) => {
    pagination.size = size
    pagination.current = 1
    // 本地分页报表数据已全部在前端，切片后自动更新，无需重新请求
    if (!isLocalPagedReport.value) loadList()
  }

  const handleCurrentChange = (current: number) => {
    pagination.current = current
    if (!isLocalPagedReport.value) loadList()
  }

  const handleSelectionChange = (rows: any[]) => {
    selectedRows.value = rows
  }

  const resetForm = () => {
    for (const key of Object.keys(form)) {
      delete form[key]
    }
    for (const field of formFields.value) {
      form[field.key] = undefined
    }
  }

  const handleAdd = () => {
    editId.value = null
    resetForm()
    dialogVisible.value = true
  }

  const handleEdit = (row: any) => {
    editId.value = row.id
    resetForm()
    for (const field of formFields.value) {
      form[field.key] = row[field.key]
    }
    dialogVisible.value = true
  }

  const handleSubmit = async () => {
    const payload: Record<string, any> = {}
    for (const field of formFields.value) {
      const value = form[field.key]
      if (field.type === 'number') {
        payload[field.key] =
          value === null || value === undefined || value === '' ? null : Number(value)
      } else {
        payload[field.key] = value === null || value === undefined || value === '' ? null : value
      }
    }

    submitting.value = true
    try {
      let response
      if (activeTab.value === 'shangpin') {
        response = editId.value
          ? await fetchUpdateShangpin(editId.value, payload)
          : await fetchAddShangpin(payload)
      } else if (activeTab.value === 'dianpu') {
        response = editId.value
          ? await fetchUpdateDianpu(editId.value, payload)
          : await fetchAddDianpu(payload)
      } else {
        response = editId.value
          ? await fetchUpdateMubiao(editId.value, payload)
          : await fetchAddMubiao(payload)
      }
      if (response?.success) {
        ElMessage.success(editId.value ? '修改成功' : '新增成功')
        dialogVisible.value = false
        loadList()
      } else {
        ElMessage.error(response?.msg || '操作失败')
      }
    } finally {
      submitting.value = false
    }
  }

  const handleDelete = async (row: any) => {
    await ElMessageBox.confirm('确定要删除该条记录吗？', '提示', { type: 'warning' })
    let response
    if (activeTab.value === 'shangpin') response = await fetchDeleteShangpin(row.id)
    else if (activeTab.value === 'dianpu') response = await fetchDeleteDianpu(row.id)
    else response = await fetchDeleteMubiao(row.id)
    if (response?.success) {
      ElMessage.success('删除成功')
      loadList()
    } else {
      ElMessage.error(response?.msg || '删除失败')
    }
  }

  const handleBatchDelete = async () => {
    const ids = selectedRows.value.map((row) => row.id)
    if (!ids.length) return
    await ElMessageBox.confirm(`确定要删除选中的 ${ids.length} 条记录吗？`, '提示', {
      type: 'warning'
    })
    let response
    if (activeTab.value === 'shangpin') response = await fetchDeleteShangpinList(ids)
    else if (activeTab.value === 'dianpu') response = await fetchDeleteDianpuList(ids)
    else response = await fetchDeleteMubiaoList(ids)
    if (response?.success) {
      ElMessage.success('删除成功')
      selectedRows.value = []
      loadList()
    } else {
      ElMessage.error(response?.msg || '删除失败')
    }
  }

  // ==================== 仪表盘看板逻辑 ====================

  const axisLabel = (color: string) => ({ color, fontSize: 11, margin: 12 })
  const compactNumber = (value: number) => {
    const abs = Math.abs(value)
    if (abs >= 100000000) return `${(value / 100000000).toFixed(1)}亿`
    if (abs >= 10000) return `${(value / 10000).toFixed(1)}万`
    return formatQuantity(value)
  }

  /** 渠道目标与实际的绝对量对比，不对热销、主推指标求和 */
  const initQudaoCompare = (items: any[]) => {
    if (!qudaoCompareRef.value) return
    const theme = getChartTheme()
    qudaoCompareChart = echarts.init(qudaoCompareRef.value)
    qudaoCompareChart.setOption({
      animationDuration: 500,
      color: ['#cbd5e1', '#4f46e5', '#a7d8d2', '#0f9f8f'],
      tooltip: { ...baseTooltip('axis'), axisPointer: { type: 'shadow' } },
      legend: {
        top: 0,
        right: 0,
        itemWidth: 8,
        itemHeight: 8,
        itemGap: 16,
        icon: 'circle',
        textStyle: { color: theme.subTextColor, fontSize: 11 }
      },
      grid: { left: 8, right: 12, bottom: 8, top: 48, containLabel: true },
      xAxis: {
        type: 'category',
        data: items.map((it) => it.qudao),
        axisTick: { show: false },
        axisLine: { show: false },
        axisLabel: axisLabel(theme.subTextColor)
      },
      yAxis: {
        type: 'value',
        axisLabel: { ...axisLabel(theme.subTextColor), formatter: (v: number) => compactNumber(v) },
        splitLine: { lineStyle: { color: theme.splitLineColor, type: 'dashed' } }
      },
      series: [
        {
          name: '热销目标',
          type: 'bar',
          barMaxWidth: 16,
          data: items.map((it) => numberValue(it.resao_mubiao))
        },
        {
          name: '热销实际',
          type: 'bar',
          barMaxWidth: 16,
          itemStyle: { borderRadius: [3, 3, 0, 0] },
          data: items.map((it) => numberValue(it.resao_shiji))
        },
        {
          name: '主推目标',
          type: 'bar',
          barMaxWidth: 16,
          data: items.map((it) => numberValue(it.zhutui_mubiao))
        },
        {
          name: '主推实销',
          type: 'bar',
          barMaxWidth: 16,
          itemStyle: { borderRadius: [3, 3, 0, 0] },
          data: items.map((it) => numberValue(it.zhutui_shixiao))
        }
      ]
    })
  }

  /** 热销、清仓、新款来自互斥销售属性，可汇总为渠道净实销结构 */
  const initQudaoRank = (items: any[]) => {
    if (!qudaoRankRef.value) return
    const theme = getChartTheme()
    const rows = items
      .map((it) => ({
        name: it.qudao,
        hot: numberValue(it.resao_shiji),
        clearance: numberValue(it.qingcang_xiaoliang),
        fresh: numberValue(it.xinkuan_xiaoliang)
      }))
      .map((it) => ({ ...it, total: it.hot + it.clearance + it.fresh }))
      .sort((a, b) => b.total - a.total)
    qudaoRankChart = echarts.init(qudaoRankRef.value)
    qudaoRankChart.setOption({
      animationDuration: 500,
      color: ['#4f46e5', '#e8a24c', '#0f9f8f'],
      tooltip: {
        ...baseTooltip('axis'),
        axisPointer: { type: 'shadow' },
        formatter: (params: any[]) => {
          const row = rows[params[0]?.dataIndex || 0]
          if (!row) return ''
          return `<strong>${row.name}</strong><br/>热销实际：${formatQuantity(row.hot)}<br/>清仓销量：${formatQuantity(row.clearance)}<br/>新款销量：${formatQuantity(row.fresh)}<br/><span style="color:#64748b">合计：${formatQuantity(row.total)}</span>`
        }
      },
      legend: {
        top: 0,
        right: 0,
        itemWidth: 8,
        itemHeight: 8,
        itemGap: 16,
        icon: 'circle',
        textStyle: { color: theme.subTextColor, fontSize: 11 }
      },
      grid: { left: 8, right: 46, bottom: 8, top: 48, containLabel: true },
      xAxis: {
        type: 'value',
        axisLabel: { ...axisLabel(theme.subTextColor), formatter: (v: number) => compactNumber(v) },
        splitLine: { lineStyle: { color: theme.splitLineColor, type: 'dashed' } }
      },
      yAxis: {
        type: 'category',
        inverse: true,
        data: rows.map((it) => it.name),
        axisTick: { show: false },
        axisLine: { show: false },
        axisLabel: axisLabel(theme.textColor)
      },
      series: [
        {
          name: '热销实际',
          type: 'bar',
          stack: 'sales',
          barWidth: 14,
          data: rows.map((it) => it.hot)
        },
        {
          name: '清仓销量',
          type: 'bar',
          stack: 'sales',
          barWidth: 14,
          data: rows.map((it) => it.clearance)
        },
        {
          name: '新款销量',
          type: 'bar',
          stack: 'sales',
          barWidth: 14,
          itemStyle: { borderRadius: [0, 3, 3, 0] },
          label: {
            show: true,
            position: 'right',
            color: theme.subTextColor,
            fontSize: 11,
            formatter: (p: any) => compactNumber(rows[p.dataIndex]?.total || 0)
          },
          data: rows.map((it) => it.fresh)
        }
      ]
    })
  }

  /** 环形图只表达正净实销结构；卡片中的总量仍保留负数 */
  const initXssxPie = (items: any[]) => {
    if (!xssxPieRef.value) return
    const theme = getChartTheme()
    const data = items
      .filter((it) => it.xiaoshou_shuxing !== '总计')
      .map((it) => ({ name: it.xiaoshou_shuxing, value: numberValue(it.shifa_jian_shitui) }))
      .filter((d) => d.value > 0)
    const total = data.reduce((sum, item) => sum + item.value, 0)
    xssxPieChart = echarts.init(xssxPieRef.value)
    xssxPieChart.setOption({
      animationDuration: 500,
      color: chartPalette,
      tooltip: {
        ...baseTooltip('item'),
        formatter: (p: any) =>
          `${p.marker}${p.name}<br/>净实销：<strong>${formatQuantity(p.value)}</strong> 件<br/>占比：${p.percent}%`
      },
      legend: {
        orient: 'vertical',
        right: 10,
        top: 'middle',
        itemWidth: 8,
        itemHeight: 8,
        itemGap: 15,
        icon: 'circle',
        formatter: (name: string) => {
          const item = data.find((d) => d.name === name)
          const percent = total && item ? ((item.value / total) * 100).toFixed(1) : '0.0'
          return `${name}  ${percent}%`
        },
        textStyle: { color: theme.subTextColor, fontSize: 11 }
      },
      title: {
        text: compactNumber(total),
        subtext: '正净实销（件）',
        left: '34%',
        top: '42%',
        textAlign: 'center',
        textStyle: { color: theme.textColor, fontSize: 23, fontWeight: 650 },
        subtextStyle: { color: theme.subTextColor, fontSize: 11, lineHeight: 22 }
      },
      series: [
        {
          name: '销售属性净实销',
          type: 'pie',
          radius: ['48%', '70%'],
          center: ['35%', '50%'],
          padAngle: 2,
          itemStyle: { borderRadius: 5, borderColor: theme.borderColor, borderWidth: 2 },
          label: { show: false },
          labelLine: { show: false },
          emphasis: { scaleSize: 5 },
          data
        }
      ]
    })
  }

  /** 完成率单独展示，避免与绝对量图表共用坐标轴 */
  const initCompletion = (items: any[]) => {
    if (!completionRef.value) return
    const theme = getChartTheme()
    completionChart = echarts.init(completionRef.value)
    completionChart.setOption({
      animationDuration: 500,
      color: ['#4f46e5', '#0f9f8f'],
      tooltip: {
        ...baseTooltip('axis'),
        axisPointer: { type: 'shadow' },
        valueFormatter: (value: any) => `${numberValue(value).toFixed(2)}%`
      },
      legend: {
        top: 0,
        right: 0,
        itemWidth: 8,
        itemHeight: 8,
        itemGap: 18,
        icon: 'circle',
        textStyle: { color: theme.subTextColor, fontSize: 11 }
      },
      grid: { left: 8, right: 12, bottom: 8, top: 48, containLabel: true },
      xAxis: {
        type: 'category',
        data: items.map((it) => it.qudao),
        axisTick: { show: false },
        axisLine: { show: false },
        axisLabel: axisLabel(theme.subTextColor)
      },
      yAxis: {
        type: 'value',
        axisLabel: { ...axisLabel(theme.subTextColor), formatter: '{value}%' },
        splitLine: { lineStyle: { color: theme.splitLineColor, type: 'dashed' } }
      },
      series: [
        {
          name: '热销完成率',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { borderRadius: [3, 3, 0, 0] },
          data: items.map((it) => Number((numberValue(it.resao_wanchenglv) * 100).toFixed(2)))
        },
        {
          name: '主推完成率',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { borderRadius: [3, 3, 0, 0] },
          data: items.map((it) => Number((numberValue(it.zhutui_wanchenglv) * 100).toFixed(2)))
        }
      ]
    })
  }

  const renderDashboardCharts = async () => {
    await nextTick()
    if (!isDashboardTab.value) return
    disposeDashboardCharts()
    initQudaoCompare(dashboardQudaoItems.value)
    initQudaoRank(dashboardQudaoItems.value)
    initXssxPie(dashboardChurukuItems.value)
    initCompletion(dashboardQudaoItems.value)
  }

  /** 同一统计周期并行加载两个接口，所有卡片和图表共用本次结果 */
  const loadDashboardData = async () => {
    if (!Array.isArray(dashboardDateRange.value) || dashboardDateRange.value.length !== 2) {
      ElMessage.warning('请选择查询日期')
      return
    }
    if (dashboardDateRange.value[0] > dashboardDateRange.value[1]) {
      ElMessage.warning('开始日期不能晚于结束日期')
      return
    }
    const params = {
      start_date: dashboardDateRange.value[0],
      end_date: dashboardDateRange.value[1]
    }
    loading.value = true
    try {
      const [qudaoRes, churukuRes] = await Promise.all([
        fetchBaobiaoXlQudaoMubiao(params as BaobiaoXlQudaoMubiaoParams),
        fetchBaobiaoXlChuruku(params as BaobiaoXlChurukuParams)
      ])
      if (!qudaoRes?.success || !churukuRes?.success) {
        throw new Error(qudaoRes?.msg || churukuRes?.msg || '看板数据加载失败')
      }

      const qudaoItems = qudaoRes.data?.items || []
      const churukuItems = churukuRes.data?.items || []
      const churukuTotal = (churukuRes.data?.total || null) as Record<string, any> | null
      dashboardQudaoItems.value = qudaoItems
      dashboardChurukuItems.value = churukuItems

      const sumBy = (arr: any[], key: string) =>
        arr.reduce((acc, row) => acc + numberValue(row[key]), 0)
      const totalOrSum = (key: string) =>
        churukuTotal?.[key] === null || churukuTotal?.[key] === undefined
          ? sumBy(
              churukuItems.filter((i) => i.xiaoshou_shuxing !== '总计'),
              key
            )
          : numberValue(churukuTotal[key])
      const totalShixiao = totalOrSum('shifa_jian_shitui')
      const totalQimo = totalOrSum('qimo_shuliang')
      const resaoShiji = sumBy(qudaoItems, 'resao_shiji')
      const resaoMubiao = sumBy(qudaoItems, 'resao_mubiao')
      const zhutuiShixiao = sumBy(qudaoItems, 'zhutui_shixiao')
      const zhutuiMubiao = sumBy(qudaoItems, 'zhutui_mubiao')
      const resaoLv = resaoMubiao ? resaoShiji / resaoMubiao : 0
      const zhutuiLv = zhutuiMubiao ? zhutuiShixiao / zhutuiMubiao : 0

      dashboardCards.value = [
        {
          key: 'sales',
          title: '实发-实退总量',
          value: totalShixiao,
          suffix: '件',
          helper: '统计周期内各销售属性净实发合计',
          badge: '净实销',
          kind: 'number'
        },
        {
          key: 'stock',
          title: '期末库存',
          value: totalQimo,
          suffix: '件',
          helper: '截至结束日期最近一天的库存快照',
          badge: '时点库存',
          kind: 'number'
        },
        {
          key: 'hot',
          title: '热销完成率',
          value: Number((resaoLv * 100).toFixed(1)),
          suffix: '%',
          helper: `热销实际 ${formatQuantity(resaoShiji)} / 热销目标 ${formatQuantity(resaoMubiao)}`,
          badge: '实际 / 目标',
          kind: 'rate'
        },
        {
          key: 'main',
          title: '主推完成率',
          value: Number((zhutuiLv * 100).toFixed(1)),
          suffix: '%',
          helper: `主推实销 ${formatQuantity(zhutuiShixiao)} / 主推目标 ${formatQuantity(zhutuiMubiao)}`,
          badge: '实销 / 目标',
          kind: 'rate'
        }
      ]
      dashboardLoaded.value = true
      await renderDashboardCharts()
    } catch (error) {
      console.error('Failed to load dashboard data:', error)
      ElMessage.error(error instanceof Error ? error.message : '看板数据加载失败')
    } finally {
      loading.value = false
    }
  }

  const handleDashboardReset = () => {
    dashboardDateRange.value = getDefaultDateRange()
    loadDashboardData()
  }

  const disposeDashboardCharts = () => {
    qudaoCompareChart?.dispose()
    qudaoRankChart?.dispose()
    xssxPieChart?.dispose()
    completionChart?.dispose()
    qudaoCompareChart = null
    qudaoRankChart = null
    xssxPieChart = null
    completionChart = null
  }

  const handleDashboardResize = () => {
    qudaoCompareChart?.resize()
    qudaoRankChart?.resize()
    xssxPieChart?.resize()
    completionChart?.resize()
  }

  // 主题切换仅基于缓存数据重绘，不重复请求接口
  watch(isDark, () => {
    if (isDashboardTab.value && dashboardLoaded.value) renderDashboardCharts()
  })

  onMounted(() => {
    loadDashboardData()
    window.addEventListener('resize', handleDashboardResize)
  })

  onBeforeUnmount(() => {
    disposeDashboardCharts()
    window.removeEventListener('resize', handleDashboardResize)
  })
</script>

<style lang="scss" scoped>
  .art-full-height {
    --pd-bg: #f4f6f9;
    --pd-surface: #fff;
    --pd-surface-subtle: #f8fafc;
    --pd-text: #172033;
    --pd-muted: #64748b;
    --pd-faint: #94a3b8;
    --pd-border: #e6ebf1;
    --pd-primary: #4f46e5;
    --pd-primary-soft: #eef0ff;
    --pd-total: #f0f3ff;

    height: 100%;
    color: var(--pd-text);
    background: var(--pd-bg);
  }

  :global(html.dark) .art-full-height {
    --pd-bg: #11151c;
    --pd-surface: #191e27;
    --pd-surface-subtle: #202631;
    --pd-text: #e5e7eb;
    --pd-muted: #9ca3af;
    --pd-faint: #6b7280;
    --pd-border: #2c3441;
    --pd-primary-soft: #292b50;
    --pd-total: #252a43;
  }

  :deep(.el-container) {
    height: 100%;
  }

  :deep(.el-button) {
    height: 34px;
    padding: 0 15px;
    font-weight: 500;
    border-radius: 7px;
    box-shadow: none;
  }

  :deep(.el-button + .el-button) {
    margin-left: 0;
  }

  :deep(.el-button--primary) {
    --el-button-bg-color: var(--pd-primary);
    --el-button-border-color: var(--pd-primary);
    --el-button-hover-bg-color: #4338ca;
    --el-button-hover-border-color: #4338ca;
    --el-button-active-bg-color: #3730a3;
  }

  :deep(.el-input__wrapper),
  :deep(.el-select__wrapper) {
    min-height: 34px;
    border-radius: 7px;
    box-shadow: 0 0 0 1px var(--pd-border) inset;
  }

  :deep(.el-input__wrapper.is-focus),
  :deep(.el-select__wrapper.is-focused) {
    box-shadow: 0 0 0 1px var(--pd-primary) inset;
  }

  .nav-aside {
    height: 100%;
    overflow: hidden;
    background: var(--pd-surface);
    border-right: 1px solid var(--pd-border);
  }

  .nav-card {
    display: flex;
    flex-direction: column;
    height: 100%;
    background: var(--pd-surface);
    border: 0;
    border-radius: 0;

    :deep(.el-card__header) {
      flex-shrink: 0;
      padding: 22px 18px 20px;
      border-bottom: 1px solid var(--pd-border);
    }

    :deep(.el-card__body) {
      flex: 1;
      padding: 16px 12px;
      overflow: auto;
    }
  }

  .workspace-brand {
    display: flex;
    gap: 11px;
    align-items: center;

    &__mark {
      display: grid;
      flex-shrink: 0;
      place-items: center;
      width: 34px;
      height: 34px;
      font-size: 12px;
      font-weight: 700;
      color: #fff;
      letter-spacing: 0.04em;
      background: var(--pd-primary);
      border-radius: 9px;
    }

    strong,
    span {
      display: block;
    }

    strong {
      font-size: 14px;
      font-weight: 650;
      color: var(--pd-text);
    }

    div > span {
      margin-top: 3px;
      font-size: 10px;
      color: var(--pd-faint);
      letter-spacing: 0.04em;
    }
  }

  .nav-menu {
    background: transparent;
    border-right: 0;

    :deep(.el-menu-item),
    :deep(.el-sub-menu__title) {
      height: 42px;
      font-size: 13px;
      color: var(--pd-muted);
      border-radius: 7px;
    }

    :deep(.el-sub-menu__title) {
      margin-top: 10px;
      font-size: 12px;
      font-weight: 600;
      color: var(--pd-faint);
    }

    :deep(.el-sub-menu__title:hover),
    :deep(.el-menu-item:hover) {
      color: var(--pd-text);
      background: var(--pd-surface-subtle);
    }

    :deep(.el-menu-item) {
      padding-left: 18px !important;
      margin: 3px 0;
    }

    :deep(.el-sub-menu .el-menu-item) {
      padding-left: 30px !important;
    }

    :deep(.el-menu-item.is-active) {
      font-weight: 600;
      color: var(--pd-primary);
      background: var(--pd-primary-soft);
    }

    :deep(.el-menu) {
      background: transparent;
    }
  }

  .main-content {
    display: flex;
    flex-direction: column;
    min-width: 0;
    height: 100%;
    padding: 0;
    overflow: hidden;
    background: var(--pd-bg);
  }

  .dashboard-view,
  .table-page {
    height: 100%;
    min-height: 0;
    padding: 26px 28px 22px;
  }

  .dashboard-view {
    overflow: auto;
  }

  .table-page {
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .page-header {
    display: flex;
    flex-shrink: 0;
    gap: 24px;
    align-items: flex-end;
    justify-content: space-between;
    margin-bottom: 22px;

    h1 {
      margin: 5px 0 7px;
      font-size: 25px;
      font-weight: 650;
      line-height: 1.25;
      color: var(--pd-text);
      letter-spacing: -0.025em;
    }

    p {
      margin: 0;
      font-size: 12px;
      line-height: 1.6;
      color: var(--pd-muted);
    }
  }

  .page-eyebrow {
    font-size: 11px;
    font-weight: 600;
    color: var(--pd-primary);
    letter-spacing: 0.08em;
  }

  .filter-bar {
    display: flex;
    flex-shrink: 0;
    gap: 8px;
    align-items: center;
    padding: 6px;
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 10px;
    box-shadow: 0 1px 2px rgb(15 23 42 / 3%);
  }

  .dashboard-filter {
    .date-range-picker {
      width: 252px;
    }

    :deep(.el-input__wrapper) {
      background: transparent;
      box-shadow: none;
    }
  }

  .metric-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 16px;
  }

  .metric-card {
    min-width: 0;
    min-height: 154px;
    padding: 19px 20px 17px;
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 12px;
    box-shadow: 0 1px 2px rgb(15 23 42 / 2%);

    &__top {
      display: flex;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
      font-size: 12px;
      font-weight: 500;
      color: var(--pd-muted);
    }
  }

  .metric-badge {
    padding: 3px 7px;
    font-size: 10px;
    font-weight: 500;
    color: var(--pd-faint);
    white-space: nowrap;
    background: var(--pd-surface-subtle);
    border-radius: 5px;
  }

  .metric-value {
    display: flex;
    gap: 6px;
    align-items: baseline;
    margin-top: 15px;
    font-size: 31px;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
    color: var(--pd-text);
    letter-spacing: -0.03em;

    > span:last-child:not(.art-count-to) {
      font-size: 12px;
      font-weight: 500;
      color: var(--pd-muted);
      letter-spacing: 0;
    }
  }

  .metric-progress {
    margin-top: 13px;

    :deep(.el-progress-bar__outer) {
      background: var(--pd-primary-soft);
    }
  }

  .metric-helper {
    margin: 13px 0 0;
    overflow: hidden;
    font-size: 11px;
    line-height: 1.5;
    color: var(--pd-muted);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .chart-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    padding-bottom: 4px;
  }

  .chart-card {
    min-width: 0;
    padding: 18px 20px 12px;
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 12px;
    box-shadow: 0 1px 2px rgb(15 23 42 / 2%);

    &__header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      min-height: 44px;

      h2 {
        margin: 0;
        font-size: 14px;
        font-weight: 600;
        color: var(--pd-text);
      }

      p {
        margin: 6px 0 0;
        font-size: 11px;
        color: var(--pd-muted);
      }
    }
  }

  .chart-canvas {
    width: 100%;
    height: 288px;
  }

  .content-header {
    align-items: center;
    margin-bottom: 18px;
  }

  .period-chip {
    display: flex;
    gap: 8px;
    align-items: center;
    padding: 8px 11px;
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    color: var(--pd-muted);
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 7px;
  }

  .period-dot {
    width: 6px;
    height: 6px;
    background: #0f9f8f;
    border-radius: 50%;
  }

  .filter-card {
    display: flex;
    flex-shrink: 0;
    gap: 24px;
    align-items: center;
    padding: 15px 18px;
    margin-bottom: 16px;
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 11px;

    &__label {
      flex-shrink: 0;
      min-width: 150px;
      padding-right: 22px;
      border-right: 1px solid var(--pd-border);

      strong,
      span {
        display: block;
      }

      strong {
        font-size: 12px;
        font-weight: 600;
        color: var(--pd-text);
      }

      span {
        margin-top: 4px;
        font-size: 10px;
        color: var(--pd-faint);
      }
    }
  }

  .search-form {
    display: flex;
    flex: 1;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    min-width: 0;
  }

  .search-item {
    display: flex;
    gap: 7px;
    align-items: center;
  }

  .search-label {
    font-size: 12px;
    color: var(--pd-muted);
    white-space: nowrap;
  }

  .filter-input {
    width: 160px;
  }

  .filter-select {
    width: 132px;
  }

  .date-range-picker {
    width: 258px;
  }

  .filter-actions {
    display: flex;
    gap: 8px;
    margin-left: auto;
  }

  .art-table-card {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
    overflow: hidden;
    background: var(--pd-surface);
    border: 1px solid var(--pd-border);
    border-radius: 11px;
    box-shadow: 0 1px 2px rgb(15 23 42 / 2%);

    :deep(.el-card__body) {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-height: 0;
      padding: 0 16px 12px;
      overflow: hidden;
    }

    :deep(.table-header) {
      flex-shrink: 0;
      min-height: 54px;
      padding: 10px 0;
      margin: 0;
      border-bottom: 1px solid var(--pd-border);
    }

    :deep(.table-header .left) {
      display: flex;
      gap: 8px;
      align-items: center;
    }

    :deep(.table-header .right) {
      gap: 5px;
    }

    :deep(.table-header .btn) {
      width: 30px;
      height: 30px;
      color: var(--pd-muted);
      background: transparent;
      border: 1px solid transparent;
      border-radius: 6px;
    }

    :deep(.table-header .btn:hover) {
      color: var(--pd-primary);
      background: var(--pd-primary-soft);
    }

    :deep(.art-table) {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-height: 0;
      padding-top: 4px;
      overflow: hidden;
    }

    :deep(.el-table) {
      --el-table-border-color: var(--pd-border);
      --el-table-header-bg-color: var(--pd-surface-subtle);
      --el-table-row-hover-bg-color: var(--pd-surface-subtle);
      --el-table-tr-bg-color: var(--pd-surface);

      font-size: 12px;
      color: var(--pd-text);
      background: var(--pd-surface);
    }

    :deep(.el-table th.el-table__cell) {
      height: 43px;
      padding: 8px 0;
      font-size: 11px;
      font-weight: 600;
      color: var(--pd-muted);
      background: var(--pd-surface-subtle) !important;
      border-bottom: 1px solid var(--pd-border);
    }

    :deep(.el-table td.el-table__cell) {
      height: 43px;
      padding: 9px 0;
      border-bottom: 1px solid var(--pd-border);
    }

    :deep(.el-table .cell) {
      line-height: 20px;
    }

    :deep(.el-table .numeric-column .cell) {
      font-variant-numeric: tabular-nums;
    }

    :deep(.el-table .text-column .cell) {
      font-weight: 500;
    }

    :deep(.el-table__inner-wrapper::before),
    :deep(.el-table__border-left-patch) {
      background: var(--pd-border);
    }

    :deep(.el-table__fixed-left),
    :deep(.el-table__fixed-right) {
      box-shadow: 8px 0 16px -16px rgb(15 23 42 / 45%);
    }

    :deep(.report-total-row td.el-table__cell) {
      font-weight: 650;
      color: var(--pd-text);
      background: var(--pd-total) !important;
      border-top: 1px solid #d9def5;
      border-bottom-color: #d9def5;
    }

    :deep(.data-cell) {
      color: var(--pd-text);
    }

    :deep(.percent-cell) {
      font-weight: 550;
      color: var(--pd-primary);
    }

    :deep(.emphasis-cell) {
      font-weight: 650;
      color: var(--pd-primary);
    }

    :deep(.negative-cell) {
      color: #dc2626;
    }

    :deep(.custom-pagination) {
      flex-shrink: 0;
      justify-content: flex-end;
      padding: 14px 0 0;
      margin: 0;
      background: transparent;
    }

    :deep(.el-pagination.is-background .el-pager li),
    :deep(.el-pagination.is-background .btn-prev),
    :deep(.el-pagination.is-background .btn-next) {
      background: var(--pd-surface-subtle);
      border-radius: 6px;
    }

    :deep(.el-pagination.is-background .el-pager li.is-active) {
      background: var(--pd-primary);
    }
  }

  .table-summary {
    display: flex;
    gap: 12px;
    align-items: baseline;

    strong {
      font-size: 12px;
      font-weight: 600;
      color: var(--pd-text);
    }

    span {
      font-size: 10px;
      color: var(--pd-faint);
    }
  }

  :deep(.el-dialog) {
    overflow: hidden;
    border-radius: 12px;
  }

  :deep(.el-dialog__header) {
    padding: 20px 22px 14px;
    margin: 0;
    border-bottom: 1px solid var(--pd-border);
  }

  :deep(.el-dialog__title) {
    font-size: 15px;
    font-weight: 600;
  }

  :deep(.el-dialog__body) {
    padding: 22px;
  }

  :deep(.el-dialog__footer) {
    padding: 14px 22px;
    border-top: 1px solid var(--pd-border);
  }

  @media (width <= 1200px) {
    .metric-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .filter-card {
      align-items: flex-start;

      &__label {
        min-width: 126px;
      }
    }
  }

  @media (width <= 960px) {
    .chart-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .dashboard-header {
      flex-direction: column;
      align-items: flex-start;
    }

    .filter-card {
      flex-direction: column;
      gap: 12px;

      &__label {
        width: 100%;
        padding: 0 0 10px;
        border-right: 0;
        border-bottom: 1px solid var(--pd-border);
      }
    }

    .filter-actions {
      margin-left: 0;
    }
  }

  @media (width <= 768px) {
    .nav-aside {
      width: 196px !important;
    }

    .dashboard-view,
    .table-page {
      padding: 18px 16px 16px;
    }

    .metric-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .page-header {
      flex-direction: column;
      align-items: flex-start;
    }

    .filter-bar,
    .dashboard-filter {
      flex-wrap: wrap;
      width: 100%;
    }

    .chart-canvas {
      height: 260px;
    }

    .table-summary span {
      display: none;
    }
  }
</style>
