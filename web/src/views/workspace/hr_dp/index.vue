<!-- 人力行政部工作台 -->
<template>
  <div class="art-full-height hr-dp">
    <div class="workspace-shell">
      <!-- 左侧导航 -->
      <aside class="workspace-sidebar">
        <div class="workspace-brand">
          <span class="workspace-brand__mark">HR</span>
          <div class="workspace-brand__copy">
            <strong>人力行政部</strong>
            <span>People Operations</span>
          </div>
        </div>

        <div class="workspace-nav">
          <span class="workspace-nav__caption">工作台</span>
          <button
            v-for="tab in tabs"
            :key="tab.name"
            type="button"
            class="workspace-nav__item"
            :class="{ 'is-active': activeTab === tab.name }"
            :aria-current="activeTab === tab.name ? 'page' : undefined"
            @click="handleNavSelect(tab.name)"
          >
            <ElIcon :size="17"><component :is="tab.icon" /></ElIcon>
            <span>{{ tab.label }}</span>
            <span v-if="activeTab === tab.name" class="workspace-nav__indicator"></span>
          </button>
        </div>

        <div class="workspace-sidebar__footer">
          <span class="workspace-sidebar__status"></span>
          <span>人力资源管理</span>
        </div>
      </aside>

      <!-- 右侧主内容区 -->
      <main class="workspace-main">
        <div
          class="workspace-content"
          :class="{ 'workspace-content--wide': activeTab === 'shiftSchedule' }"
        >
          <header class="page-header">
            <div class="page-header__copy">
              <span class="page-eyebrow">{{ currentTabEnglish }}</span>
              <h1>{{ currentTabLabel }}</h1>
              <p>{{ currentTabDescription }}</p>
            </div>
            <span class="page-header__module">HR / {{ currentTabOrder }}</span>
          </header>

          <!-- 区间考勤：按人员汇总，点击行弹窗查看每日明细 -->
          <template v-if="activeTab === 'attendanceRange'">
            <section class="filter-panel" aria-label="区间考勤筛选">
              <div class="filter-panel__heading">
                <strong>筛选条件</strong>
                <span>选择统计区间与人员范围，汇总结果实时计算</span>
              </div>
              <div class="filter-grid filter-grid--range">
                <div class="search-item search-item--date-range">
                  <label class="search-label" for="range-date-picker">查询区间</label>
                  <ElDatePicker
                    id="range-date-picker"
                    v-model="rangeDateRange"
                    type="daterange"
                    value-format="YYYY-MM-DD"
                    range-separator="至"
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    :clearable="false"
                    class="range-date-picker"
                    @change="loadRangeSummary"
                  />
                </div>
                <div class="search-item search-item--scope">
                  <span class="search-label">人员范围</span>
                  <HrScopeCascader
                    v-model="rangeScopeValue"
                    level="person"
                    placeholder="筛选部门 / 职位 / 人员"
                    width="100%"
                    @resolved="onRangeScopeResolved"
                  />
                </div>
                <div class="filter-actions">
                  <ElButton
                    type="primary"
                    :icon="Search"
                    :loading="rangeLoading"
                    @click="loadRangeSummary"
                  >
                    查询
                  </ElButton>
                  <ElButton :icon="RefreshLeft" :disabled="rangeLoading" @click="resetRangeQuery">
                    重置
                  </ElButton>
                </div>
              </div>
            </section>

            <section class="metrics-grid" aria-label="区间考勤汇总">
              <article class="metric-card">
                <span class="metric-card__label">总人数</span>
                <div class="metric-card__value">
                  <strong>{{ formatMetric(rangeRows.length) }}</strong
                  ><span>人</span>
                </div>
                <span class="metric-card__hint">当前筛选范围内的人员</span>
              </article>
              <article class="metric-card metric-card--primary">
                <span class="metric-card__label">打卡总时长</span>
                <div class="metric-card__value">
                  <strong>{{ formatMetric(rangeTotals.work_minutes) }}</strong
                  ><span>分钟</span>
                </div>
                <span class="metric-card__hint">按实际打卡与排班时段计算</span>
              </article>
              <article
                class="metric-card"
                :class="{ 'metric-card--warning': rangeTotals.late_minutes > 0 }"
              >
                <span class="metric-card__label">迟到总分钟数</span>
                <div class="metric-card__value">
                  <strong>{{ formatMetric(rangeTotals.late_minutes) }}</strong
                  ><span>分钟</span>
                </div>
                <span class="metric-card__hint">所选区间迟到时间合计</span>
              </article>
              <article
                class="metric-card"
                :class="{ 'metric-card--warning': rangeTotals.miss_count > 0 }"
              >
                <span class="metric-card__label">漏卡总次数</span>
                <div class="metric-card__value">
                  <strong>{{ formatMetric(rangeTotals.miss_count) }}</strong
                  ><span>次</span>
                </div>
                <span class="metric-card__hint">休息与待排日期不计漏卡</span>
              </article>
            </section>

            <ElCard class="data-card range-table-card" shadow="never">
              <div class="data-card__heading">
                <div>
                  <strong>人员考勤汇总</strong>
                  <span>{{ rangeDetailRangeText }} · 点击人员查看每日明细</span>
                </div>
                <span class="record-count">{{ rangeRows.length }} 条记录</span>
              </div>
              <div v-if="rangeError" class="inline-error" role="alert">
                <span>{{ rangeError }}</span>
                <ElButton type="primary" link @click="loadRangeSummary">重新加载</ElButton>
              </div>
              <ArtTableHeader
                v-model:columns="rangeColumnChecks"
                :loading="rangeLoading"
                layout="refresh,size,fullscreen,columns,settings"
                @refresh="loadRangeSummary"
              >
                <template #left>
                  <span class="table-caption">考勤数据</span>
                </template>
              </ArtTableHeader>
              <ArtTable
                :data="rangeRows"
                :loading="rangeLoading"
                :columns="rangeColumns"
                :border="false"
                row-key="user_name"
                :empty-text="rangeError || '所选区间暂无考勤数据'"
                class="data-table"
                @row-click="handleRangeRowClick"
              />
            </ElCard>
          </template>

          <!-- 每日排班：人员 × 日期月历，支持一天多个时间段 -->
          <template v-else-if="activeTab === 'shiftSchedule'">
            <section class="filter-panel" aria-label="每日排班筛选">
              <div class="filter-panel__heading">
                <strong>排班视图</strong>
                <span>按月查看人员排班，点击日期单元格即可编辑</span>
              </div>
              <div class="filter-grid filter-grid--schedule">
                <div class="search-item search-item--month">
                  <label class="search-label" for="shift-month-picker">排班月份</label>
                  <ElDatePicker
                    id="shift-month-picker"
                    v-model="shiftScheduleMonth"
                    type="month"
                    value-format="YYYY-MM"
                    :clearable="false"
                    @change="loadShiftScheduleData"
                  />
                </div>
                <div class="search-item search-item--scope">
                  <span class="search-label">人员范围</span>
                  <HrScopeCascader
                    v-model="shiftScheduleScopeValue"
                    level="person"
                    placeholder="筛选部门 / 职位 / 人员"
                    width="100%"
                    @resolved="onShiftScheduleScopeResolved"
                  />
                </div>
                <div class="filter-actions">
                  <ElButton
                    type="primary"
                    :icon="Search"
                    :loading="shiftScheduleLoading"
                    @click="loadShiftScheduleData"
                  >
                    查询
                  </ElButton>
                  <ElButton
                    :icon="RefreshLeft"
                    :disabled="shiftScheduleLoading"
                    @click="resetShiftScheduleQuery"
                  >
                    重置
                  </ElButton>
                </div>
                <ElButton
                  v-if="canEditShiftSchedule"
                  type="primary"
                  plain
                  :icon="Plus"
                  class="schedule-add-button"
                  @click="openShiftDayDialog()"
                >
                  新增排班
                </ElButton>
              </div>
            </section>

            <ElCard class="data-card shift-schedule-card" shadow="never">
              <div class="data-card__heading schedule-card-heading">
                <div>
                  <strong>{{ shiftScheduleMonth }} 排班矩阵</strong>
                  <span>左右滑动查看完整月份，单元格最多展示两个时段</span>
                </div>
                <div class="shift-legend" aria-label="排班状态图例">
                  <span><i class="is-shift"></i>已排班</span>
                  <span><i class="is-rest"></i>休息</span>
                  <span><i class="is-pending"></i>待排</span>
                </div>
              </div>

              <div v-if="shiftScheduleError" class="inline-error" role="alert">
                <span>{{ shiftScheduleError }}</span>
                <ElButton type="primary" link @click="loadShiftScheduleData">重新加载</ElButton>
              </div>
              <div v-loading="shiftScheduleLoading" class="shift-schedule-wrap">
                <ElTable
                  v-if="shiftScheduleRows.length"
                  :data="shiftScheduleRows"
                  height="100%"
                  row-key="user_id"
                  scrollbar-always-on
                  class="shift-schedule-table"
                >
                  <ElTableColumn label="人员" width="180" fixed="left">
                    <template #default="{ row }">
                      <div class="shift-person">
                        <span class="shift-person__avatar">{{ row.user_name.slice(0, 1) }}</span>
                        <div>
                          <strong>{{ row.user_name }}</strong>
                          <span :title="`${row.department || '--'} ${row.title || ''}`">
                            {{ row.department || '--' }}
                            <template v-if="row.title"> · {{ row.title }}</template>
                          </span>
                        </div>
                      </div>
                    </template>
                  </ElTableColumn>
                  <ElTableColumn
                    v-for="day in shiftScheduleDays"
                    :key="day.date"
                    width="142"
                    align="center"
                    :class-name="day.isWeekend ? 'is-weekend-column' : ''"
                  >
                    <template #header>
                      <div class="shift-day-header" :class="{ 'is-weekend': day.isWeekend }">
                        <strong>{{ day.dayLabel }}</strong>
                        <span>{{ day.weekday }}</span>
                      </div>
                    </template>
                    <template #default="{ row }">
                      <button
                        type="button"
                        class="shift-cell"
                        :class="getShiftCellClass(row, day.date)"
                        :disabled="!canEditShiftSchedule"
                        :title="getShiftCellTitle(row, day.date)"
                        @click="openShiftDayDialog(row, day.date)"
                      >
                        <template v-if="getShiftRest(row, day.date)">
                          <span class="shift-cell__state">休息</span>
                        </template>
                        <template v-else-if="getShiftSegments(row, day.date).length">
                          <span
                            v-for="(seg, index) in getVisibleShiftSegments(row, day.date)"
                            :key="seg.id || index"
                            class="shift-cell__segment"
                          >
                            <strong>
                              {{ formatShortTime(seg.start_time) }}–{{
                                formatShortTime(seg.end_time)
                              }}
                            </strong>
                            <span v-if="seg.room_name">{{ seg.room_name }}</span>
                          </span>
                          <span
                            v-if="getHiddenShiftSegmentCount(row, day.date)"
                            class="shift-cell__more"
                          >
                            +{{ getHiddenShiftSegmentCount(row, day.date) }} 个时段
                          </span>
                        </template>
                        <span v-else class="shift-cell__pending">待排</span>
                      </button>
                    </template>
                  </ElTableColumn>
                </ElTable>

                <div v-else class="shift-schedule-empty">
                  <ElEmpty
                    :description="
                      shiftScheduleError || '所选月份暂无排班，点击“新增排班”或选择人员开始排班'
                    "
                    :image-size="96"
                  />
                </div>
              </div>

              <div class="shift-schedule-summary">
                <span
                  >排班人员 <strong>{{ shiftScheduleRows.length }}</strong> 人</span
                >
                <span
                  >已排班 <strong>{{ shiftScheduleStats.shift }}</strong> 人天</span
                >
                <span
                  >休息 <strong>{{ shiftScheduleStats.rest }}</strong> 人天</span
                >
                <span
                  >待排 <strong>{{ shiftScheduleStats.pending }}</strong> 人天</span
                >
                <span
                  >时间段 <strong>{{ shiftScheduleStats.segments }}</strong> 段</span
                >
              </div>
            </ElCard>
          </template>

          <template v-else>
            <section class="filter-panel" aria-label="数据筛选">
              <div class="filter-panel__heading">
                <strong>筛选条件</strong>
                <span>输入关键字或选择人员范围，快速定位数据</span>
              </div>
              <div class="filter-grid">
                <div v-if="activeTab === 'employment'" class="search-item search-item--scope">
                  <span class="search-label">人员范围</span>
                  <HrScopeCascader
                    v-model="searchScopeValue"
                    level="person"
                    placeholder="勾选部门 / 职位 / 人员筛选"
                    width="100%"
                    @resolved="onSearchScopeResolved"
                  />
                </div>
                <div v-for="field in searchFields" :key="field.key" class="search-item">
                  <label class="search-label" :for="`search-${field.key}`">{{ field.label }}</label>
                  <ElInput
                    :id="`search-${field.key}`"
                    v-model="searchForm[field.key]"
                    clearable
                    :placeholder="`请输入${field.label}`"
                    class="filter-input"
                    @keyup.enter="handleSearch"
                  />
                </div>
                <div class="filter-actions">
                  <ElButton type="primary" :icon="Search" :loading="loading" @click="handleSearch">
                    查询
                  </ElButton>
                  <ElButton :icon="RefreshLeft" :disabled="loading" @click="handleReset">
                    重置
                  </ElButton>
                </div>
              </div>
            </section>

            <!-- 表格卡片 -->
            <ElCard class="data-card" shadow="never">
              <div class="data-card__heading">
                <div>
                  <strong>{{ currentTabLabel }}列表</strong>
                  <span
                    >共 {{ pagination.total }} 条记录<template v-if="selectedRows.length"
                      >，已选择 {{ selectedRows.length }} 条</template
                    ></span
                  >
                </div>
                <span class="record-count">实时数据</span>
              </div>
              <div v-if="loadError" class="inline-error" role="alert">
                <span>{{ loadError }}</span>
                <ElButton type="primary" link @click="loadList">重新加载</ElButton>
              </div>
              <ArtTableHeader
                v-model:columns="columnChecks"
                :loading="loading"
                layout="refresh,size,fullscreen,columns,settings"
                @refresh="loadList"
              >
                <template #left>
                  <div class="table-actions">
                    <ElButton
                      v-auth="'hr-dp:btn:add'"
                      type="primary"
                      :icon="Plus"
                      @click="handleAdd"
                    >
                      新增
                    </ElButton>
                    <ElButton
                      v-auth="'hr-dp:btn:delete'"
                      type="danger"
                      plain
                      :icon="Delete"
                      :disabled="!selectedRows.length"
                      @click="handleBatchDelete"
                    >
                      批量删除
                    </ElButton>
                  </div>
                </template>
              </ArtTableHeader>

              <ArtTable
                :data="list"
                :loading="loading"
                :columns="columns"
                :border="false"
                :pagination="pagination"
                :pagination-options="{ align: 'right', pageSizes: [10, 20, 50, 100] }"
                row-key="id"
                :empty-text="loadError || '暂无数据'"
                class="data-table"
                @selection-change="handleSelectionChange"
                @pagination:size-change="handleSizeChange"
                @pagination:current-change="handleCurrentChange"
              />
            </ElCard>
          </template>
        </div>
      </main>
    </div>

    <!-- 新增/编辑对话框 -->
    <ElDialog
      v-model="dialogVisible"
      width="min(600px, calc(100vw - 32px))"
      align-center
      class="hr-dialog form-dialog"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <template #header>
        <div class="dialog-heading">
          <strong>{{ editId ? '编辑' : '新增' }}{{ currentTabLabel }}</strong>
          <span>{{
            editId ? '更新当前记录，保存后立即生效' : `填写${currentTabLabel}信息，带 * 为必填项`
          }}</span>
        </div>
      </template>
      <ElForm :model="form" label-position="top" class="dialog-form" @submit.prevent>
        <ElFormItem
          v-for="field in formFields"
          :key="field.key"
          :label="field.label"
          :required="field.required"
          :class="{ 'form-item--wide': field.scope || field.key === 'remark' }"
        >
          <HrScopeCascader
            v-if="field.scope"
            v-model="formScopeValue"
            :level="field.scope"
            :multiple="field.scope === 'person'"
            allow-input
            :input-placeholder="
              field.scope === 'position'
                ? '输入职位名，多个用逗号分隔'
                : '输入姓名/工号，多个用逗号分隔'
            "
            @resolved="onFormScopeResolved(field, $event)"
          />
          <ElDatePicker
            v-else-if="field.type === 'datetime'"
            v-model="form[field.key]"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="请选择日期与时间"
            style="width: 100%"
          />
          <ElDatePicker
            v-else-if="field.type === 'date'"
            v-model="form[field.key]"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="请选择日期"
            style="width: 100%"
          />
          <ElInput v-else v-model="form[field.key]" :placeholder="`请输入${field.label}`" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton :disabled="submitting" @click="dialogVisible = false">取消</ElButton>
        <ElButton type="primary" :loading="submitting" :disabled="submitting" @click="handleSubmit">
          保存
        </ElButton>
      </template>
    </ElDialog>

    <!-- 区间考勤明细对话框 -->
    <ElDialog
      v-model="rangeDetailVisible"
      width="min(1080px, calc(100vw - 32px))"
      align-center
      class="hr-dialog attendance-detail-dialog"
    >
      <template #header>
        <div class="dialog-heading">
          <strong>每日考勤明细</strong>
          <span>{{ rangeDetailRangeText }} · 班次、打卡与异常记录</span>
        </div>
      </template>
      <div v-if="rangeDetailRow" class="attendance-detail">
        <div class="attendance-person-card">
          <span class="attendance-person-card__avatar">{{
            rangeDetailRow.user_name.slice(0, 1)
          }}</span>
          <div class="attendance-person-card__identity">
            <strong>{{ rangeDetailRow.user_name }}</strong>
            <span>
              {{ rangeDetailRow.department || '未设置部门' }}
              <template v-if="rangeDetailRow.title"> · {{ rangeDetailRow.title }}</template>
            </span>
          </div>
          <span class="attendance-person-card__count"
            >{{ rangeDetailRow.details?.length || 0 }} 天记录</span
          >
        </div>

        <div class="attendance-detail__metrics">
          <div class="attendance-metric">
            <span>打卡时长</span>
            <strong>{{ formatMetric(rangeDetailRow.work_minutes) }}<small>分钟</small></strong>
          </div>
          <div class="attendance-metric" :class="{ 'is-warning': rangeDetailRow.late_minutes > 0 }">
            <span>迟到</span>
            <strong>{{ formatMetric(rangeDetailRow.late_minutes) }}<small>分钟</small></strong>
          </div>
          <div class="attendance-metric" :class="{ 'is-warning': rangeDetailRow.miss_count > 0 }">
            <span>漏卡</span>
            <strong>{{ formatMetric(rangeDetailRow.miss_count) }}<small>次</small></strong>
          </div>
        </div>

        <div class="attendance-detail__table-heading">
          <strong>每日记录</strong>
          <span>首卡过晚等特殊情况按原有考勤规则计算</span>
        </div>
        <ElTable
          v-if="rangeDetailRow.details?.length"
          :data="rangeDetailRow.details"
          size="small"
          max-height="48vh"
          class="attendance-detail-table"
        >
          <ElTableColumn prop="check_date" label="日期" width="112" fixed="left" />
          <ElTableColumn label="班次" min-width="180" align="center">
            <template #default="{ row: detail }">
              <div v-if="detail.schedule_segments?.length" class="attendance-segments">
                <span v-for="(seg, idx) in detail.schedule_segments" :key="idx">
                  {{ formatTimeRange(seg.start_time, seg.end_time) }}
                  <small v-if="seg.room_name">· {{ seg.room_name }}</small>
                </span>
              </div>
              <template v-else>
                {{ formatTimeRange(detail.work_start, detail.work_end) }}
              </template>
            </template>
          </ElTableColumn>
          <ElTableColumn label="休息 / 空档" min-width="140" align="center">
            <template #default="{ row: detail }">
              {{ formatScheduleGap(detail) }}
            </template>
          </ElTableColumn>
          <ElTableColumn prop="check_count" label="打卡次数" width="88" align="center" />
          <ElTableColumn label="首卡" width="90" align="center">
            <template #default="{ row: detail }">
              {{ formatClockTime(detail.first_check_time) }}
            </template>
          </ElTableColumn>
          <ElTableColumn label="末卡" width="90" align="center">
            <template #default="{ row: detail }">
              {{ formatClockTime(detail.last_check_time) }}
            </template>
          </ElTableColumn>
          <ElTableColumn prop="work_minutes" label="时长(分钟)" width="104" align="right" />
          <ElTableColumn label="迟到(分钟)" width="104" align="right">
            <template #default="{ row: detail }">
              <span :class="{ 'exception-value': detail.late_minutes > 0 }">{{
                detail.late_minutes
              }}</span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="漏卡(次)" width="88" align="right">
            <template #default="{ row: detail }">
              <span :class="{ 'exception-value': detail.miss_count > 0 }">{{
                detail.miss_count
              }}</span>
            </template>
          </ElTableColumn>
        </ElTable>
        <div v-else class="attendance-detail__empty">
          <ElEmpty description="区间内暂无可计算考勤的日期，休息或待排不计漏卡" :image-size="72" />
        </div>
      </div>
      <template #footer>
        <ElButton @click="rangeDetailVisible = false">关闭</ElButton>
      </template>
    </ElDialog>

    <!-- 每日排班编辑对话框 -->
    <ElDialog
      v-model="shiftDayDialogVisible"
      width="min(880px, calc(100vw - 32px))"
      align-center
      class="hr-dialog shift-day-dialog"
      :close-on-click-modal="false"
    >
      <template #header>
        <div class="dialog-heading">
          <strong>{{ shiftDayDialogTitle }}</strong>
          <span>设置当天状态与一个或多个工作时间段</span>
        </div>
      </template>
      <div class="shift-day-form">
        <div class="shift-day-grid">
          <div class="shift-day-field">
            <label class="shift-day-field__label" for="shift-person-select">人员</label>
            <ElSelect
              id="shift-person-select"
              v-model="shiftDayForm.user_id"
              filterable
              placeholder="选择人员"
              :disabled="shiftDayDialogFromCell"
              style="width: 100%"
              @change="handleShiftDayPersonChange"
            >
              <ElOption
                v-for="emp in shiftScheduleEmployeeOptions"
                :key="emp.user_id"
                :label="formatShiftEmployeeLabel(emp)"
                :value="emp.user_id"
              />
            </ElSelect>
          </div>
          <div class="shift-day-field">
            <label class="shift-day-field__label" for="shift-date-picker">日期</label>
            <ElDatePicker
              id="shift-date-picker"
              v-model="shiftDayForm.schedule_date"
              type="date"
              value-format="YYYY-MM-DD"
              :clearable="false"
              :disabled="shiftDayDialogFromCell"
              placeholder="选择日期"
              style="width: 100%"
            />
          </div>
          <div class="shift-day-field shift-day-field--mode">
            <span class="shift-day-field__label">当天状态</span>
            <ElRadioGroup v-model="shiftDayForm.mode" @change="handleShiftDayModeChange">
              <ElRadioButton value="shift">排班</ElRadioButton>
              <ElRadioButton value="rest">休息</ElRadioButton>
              <ElRadioButton value="pending">待排</ElRadioButton>
            </ElRadioGroup>
          </div>
        </div>

        <div v-if="shiftDayForm.mode === 'rest'" class="shift-rest-panel">
          <div class="shift-day-field">
            <label class="shift-day-field__label" for="shift-rest-reason">休息原因</label>
            <ElInput
              id="shift-rest-reason"
              v-model="shiftDayForm.reason"
              maxlength="100"
              placeholder="排班休息"
            />
          </div>
          <p>休息日期不参与当天考勤计算，保存后会覆盖当天已有排班时段。</p>
        </div>

        <div v-else-if="shiftDayForm.mode === 'shift'" class="shift-segment-editor">
          <div class="shift-segment-editor__heading">
            <div>
              <strong>工作时间段</strong>
              <span>时间段将按开始时间排序，同一天不能重叠</span>
            </div>
            <ElButton type="primary" plain :icon="Plus" @click="addShiftSegment"
              >添加时间段</ElButton
            >
          </div>
          <div class="shift-segment-list">
            <section
              v-for="(seg, index) in shiftDayForm.segments"
              :key="index"
              class="shift-segment-item"
            >
              <div class="shift-segment-item__heading">
                <span>时间段 {{ String(index + 1).padStart(2, '0') }}</span>
                <ElButton
                  type="danger"
                  link
                  :icon="Delete"
                  aria-label="删除时间段"
                  title="删除时间段"
                  @click="removeShiftSegment(index)"
                >
                  删除
                </ElButton>
              </div>
              <div class="shift-segment-grid">
                <label class="shift-segment-field">
                  <span>开始时间</span>
                  <ElTimePicker
                    v-model="seg.start_time"
                    format="HH:mm"
                    value-format="HH:mm:ss"
                    :clearable="false"
                    placeholder="开始"
                  />
                </label>
                <label class="shift-segment-field">
                  <span>结束时间</span>
                  <ElTimePicker
                    v-model="seg.end_time"
                    format="HH:mm"
                    value-format="HH:mm:ss"
                    :clearable="false"
                    placeholder="结束"
                  />
                </label>
                <label class="shift-segment-field">
                  <span>直播间或岗位</span>
                  <ElInput v-model="seg.room_name" maxlength="100" placeholder="选填" />
                </label>
                <label class="shift-segment-field">
                  <span>备注</span>
                  <ElInput v-model="seg.remark" maxlength="200" placeholder="选填" />
                </label>
              </div>
            </section>
          </div>
          <div class="shift-segment-editor__footer">
            共 {{ shiftDayForm.segments.length }} 个时间段
            <ElButton type="primary" link :icon="Plus" @click="addShiftSegment">继续添加</ElButton>
          </div>
        </div>

        <div v-else class="shift-day-pending-tip">
          <strong>设为待排</strong>
          <span>待排表示当天尚未安排班次，不计休息，也不参与当天考勤计算。</span>
        </div>
      </div>
      <template #footer>
        <ElButton :disabled="shiftDaySaving" @click="shiftDayDialogVisible = false">取消</ElButton>
        <ElButton
          v-if="canEditShiftSchedule"
          type="primary"
          :loading="shiftDaySaving"
          :disabled="shiftDaySaving"
          @click="handleSaveShiftDay"
        >
          保存排班
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import { computed, h, onMounted, reactive, ref } from 'vue'
  import {
    ElButton,
    ElCard,
    ElDatePicker,
    ElDialog,
    ElEmpty,
    ElForm,
    ElFormItem,
    ElIcon,
    ElInput,
    ElMessage,
    ElMessageBox,
    ElOption,
    ElRadioButton,
    ElRadioGroup,
    ElSelect,
    ElTable,
    ElTableColumn,
    ElTimePicker
  } from 'element-plus'
  import {
    Calendar,
    Clock,
    DataAnalysis,
    Delete,
    Document,
    Moon,
    Plus,
    RefreshLeft,
    Search,
    Timer,
    User
  } from '@element-plus/icons-vue'
  import ArtTable from '@/components/core/tables/art-table/index.vue'
  import ArtTableHeader from '@/components/core/tables/art-table-header/index.vue'
  import { usePermission } from '@/composables/usePermission'
  import type { ColumnOption } from '@/types/component'
  import HrScopeCascader from '@/components/core/forms/hr-scope-cascader/index.vue'
  import {
    fetchAddClockRecord,
    fetchAddEmployment,
    fetchAddLeaveRecord,
    fetchAttendanceRange,
    fetchBatchLeaveRecord,
    fetchBatchRestDay,
    fetchBatchShiftRule,
    fetchClockRecordList,
    fetchDeleteClockRecord,
    fetchDeleteClockRecordList,
    fetchDeleteEmployment,
    fetchDeleteEmploymentList,
    fetchDeleteLeaveRecord,
    fetchDeleteRestDay,
    fetchDeleteShiftRule,
    fetchEmploymentList,
    fetchLeaveRecordList,
    fetchRestDayList,
    fetchSaveShiftScheduleDay,
    fetchShiftScheduleDayList,
    fetchShiftRuleList,
    fetchUpdateClockRecord,
    fetchUpdateEmployment,
    fetchUpdateLeaveRecord,
    fetchUpdateShiftRule
  } from '@/api/workspace-hr-dp'
  import type {
    AttendanceRangeDetail,
    AttendanceRangeItem,
    ShiftScheduleDayMode,
    ShiftScheduleDayPayload,
    ShiftSchedulePerson,
    ShiftScheduleRestDay,
    ShiftScheduleSegment
  } from '@/api/workspace-hr-dp'

  defineOptions({ name: 'HrDpWorkbench' })

  const { hasPermission } = usePermission()

  interface FieldConfig {
    key: string
    label: string
    type?: 'input' | 'datetime' | 'date'
    scope?: 'person' | 'position'
    inTable?: boolean
    inSearch?: boolean
    inForm?: boolean
    required?: boolean
  }

  const EMPLOYMENT_FIELDS: FieldConfig[] = [
    {
      key: 'user_name',
      label: '姓名',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'department', label: '部门', inTable: true, inSearch: true, inForm: true },
    { key: 'user_id', label: '用户ID', inTable: true, inSearch: true, inForm: true },
    { key: 'title', label: '职位', inTable: true, inSearch: true, inForm: true }
  ]

  const CLOCK_RECORD_FIELDS: FieldConfig[] = [
    {
      key: 'user_name',
      label: '姓名',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'user_check_time', label: '打卡时间', type: 'datetime', inTable: true, inForm: true },
    { key: 'check_type', label: '打卡类型', inTable: true, inSearch: true, inForm: true }
  ]

  const SHIFT_RULE_FIELDS: FieldConfig[] = [
    {
      key: 'user_name',
      label: '姓名',
      scope: 'person',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    { key: 'user_id', label: '用户ID', inTable: true, inForm: true },
    { key: 'title', label: '职位', inTable: true },
    { key: 'work_start', label: '上班时间', inTable: true, inForm: true },
    { key: 'work_end', label: '下班时间', inTable: true, inForm: true },
    { key: 'break_start', label: '午休开始', inTable: true, inForm: true },
    { key: 'break_end', label: '午休结束', inTable: true, inForm: true },
    { key: 'min_work_minutes', label: '规定工时(分)', inTable: true, inForm: true }
  ]

  const REST_DAY_FIELDS: FieldConfig[] = [
    {
      key: 'user_name',
      label: '姓名',
      scope: 'person',
      inTable: true,
      inSearch: true,
      inForm: true,
      required: true
    },
    {
      key: 'rest_date',
      label: '休息日期',
      type: 'date',
      inTable: true,
      inForm: true,
      required: true
    },
    { key: 'reason', label: '原因', inTable: true, inForm: true }
  ]

  const LEAVE_RECORD_FIELDS: FieldConfig[] = [
    {
      key: 'user_name',
      label: '姓名',
      scope: 'person',
      inTable: true,
      inSearch: true,
      inForm: true
    },
    { key: 'user_id', label: '用户ID', inTable: true, inForm: true },
    { key: 'leave_date', label: '日期', type: 'date', inTable: true, inForm: true },
    { key: 'leave_type', label: '类型', inTable: true, inForm: true },
    { key: 'hours', label: '天数', inTable: true, inForm: true },
    { key: 'remark', label: '备注', inTable: true, inForm: true }
  ]

  const tabs = [
    {
      name: 'attendanceRange',
      label: '区间考勤',
      english: 'ATTENDANCE INSIGHTS',
      icon: DataAnalysis,
      fields: []
    },
    {
      name: 'employment',
      label: '人员管理',
      english: 'EMPLOYEE DIRECTORY',
      icon: User,
      fields: EMPLOYMENT_FIELDS
    },
    {
      name: 'clockRecord',
      label: '打卡记录',
      english: 'CLOCK RECORDS',
      icon: Clock,
      fields: CLOCK_RECORD_FIELDS
    },
    {
      name: 'shiftRule',
      label: '班次规则',
      english: 'SHIFT RULES',
      icon: Timer,
      fields: SHIFT_RULE_FIELDS
    },
    {
      name: 'shiftSchedule',
      label: '主播排班',
      english: 'SCHEDULE MATRIX',
      icon: Calendar,
      fields: []
    },
    {
      name: 'restDay',
      label: '休息日期',
      english: 'REST CALENDAR',
      icon: Moon,
      fields: REST_DAY_FIELDS
    },
    {
      name: 'leaveRecord',
      label: '假别记录',
      english: 'LEAVE RECORDS',
      icon: Document,
      fields: LEAVE_RECORD_FIELDS
    }
  ]

  const tabDescriptions: Record<string, string> = {
    employment: '维护人员姓名、部门、职位与用户 ID 等基础档案。',
    clockRecord: '查看与维护人员打卡时间、打卡类型记录。',
    shiftRule: '按职位配置上下班时间、午休与规定工时。',
    shiftSchedule: '按月维护人员每日班次，支持一天多个时间段，未排日期显示为待排。',
    restDay: '按员工维护个人休息日期，这些天不参与该员工考勤计算。',
    leaveRecord: '录入员工事假、加班、调休记录（天数=小时÷8）。',
    attendanceRange: '按日期区间查看人员汇总，点击行弹窗查看每日打卡与异常明细。'
  }

  const activeTab = ref('attendanceRange')
  const loading = ref(false)
  const loadError = ref('')
  const list = ref<any[]>([])
  const selectedRows = ref<any[]>([])
  const pagination = reactive({ current: 1, size: 10, total: 0 })
  const searchForm = reactive<Record<string, any>>({})
  const dialogVisible = ref(false)
  const submitting = ref(false)
  const editId = ref<number | null>(null)
  const form = reactive<Record<string, any>>({})

  // 级联选择状态
  interface ScopeResolved {
    departments: string[]
    positions: string[]
    users: string[]
    names: string[]
  }
  const searchScopeValue = ref<any>(undefined)
  const searchScopeResolved = ref<ScopeResolved | null>(null)
  const rangeScopeValue = ref<any>(undefined)
  const rangeScopeResolved = ref<ScopeResolved | null>(null)
  const formScopeValue = ref<any>(undefined)
  const formScopeResolved = ref<ScopeResolved | null>(null)

  // 区间考勤状态
  const toLocalDateString = (value: Date) =>
    `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`
  const today = new Date()
  const defaultRangeStart = toLocalDateString(new Date(today.getFullYear(), today.getMonth(), 1))
  const defaultRangeEnd = toLocalDateString(today)
  const rangeDateRange = ref<[string, string]>([defaultRangeStart, defaultRangeEnd])
  const rangeLoading = ref(false)
  const rangeError = ref('')
  const rangeRows = ref<AttendanceRangeItem[]>([])
  const rangeDetailVisible = ref(false)
  const rangeDetailRow = ref<AttendanceRangeItem | null>(null)
  const rangeResultRange = ref<[string, string] | null>(null)
  const rangeDetailRangeText = computed(() => {
    const bounds = rangeResultRange.value || rangeDateRange.value
    return `${bounds[0]} 至 ${bounds[1]}`
  })

  const onSearchScopeResolved = (val: ScopeResolved) => {
    searchScopeResolved.value = val
  }

  const onRangeScopeResolved = (val: ScopeResolved) => {
    rangeScopeResolved.value = val
  }

  const onFormScopeResolved = (field: FieldConfig, val: ScopeResolved) => {
    formScopeResolved.value = val
    if (field.scope === 'position') {
      // 班次规则：取第一个职位名写入 form.title
      form[field.key] = val.positions[0] || val.names[0] || null
    } else {
      // 假别选人：把选中的 user_id 列表暂存，姓名写第一个供展示
      form[field.key] = val.names[0] || val.users[0] || null
    }
  }

  const openRangeDetail = (row: AttendanceRangeItem) => {
    rangeDetailRow.value = row
    rangeDetailVisible.value = true
  }

  const handleRangeRowClick = (row: AttendanceRangeItem) => {
    openRangeDetail(row)
  }

  const rangeColumnChecks = ref<ColumnOption[]>([
    {
      prop: 'user_name',
      label: '姓名',
      align: 'left',
      minWidth: 110,
      checked: true,
      formatter: (row: AttendanceRangeItem) =>
        h('div', { class: 'employee-cell' }, [h('strong', row.user_name)])
    },
    { prop: 'department', label: '部门', align: 'left', minWidth: 150, checked: true },
    { prop: 'title', label: '职位', align: 'left', minWidth: 130, checked: true },
    {
      prop: 'work_minutes',
      label: '打卡时长(分钟)',
      align: 'right',
      minWidth: 140,
      checked: true,
      formatter: (row: AttendanceRangeItem) =>
        h('span', { class: 'attendance-number' }, formatMetric(row.work_minutes))
    },
    {
      prop: 'late_minutes',
      label: '迟到(分钟)',
      align: 'right',
      minWidth: 120,
      checked: true,
      formatter: (row: AttendanceRangeItem) =>
        h(
          'span',
          { class: ['attendance-number', { 'is-exception': row.late_minutes > 0 }] },
          formatMetric(row.late_minutes)
        )
    },
    {
      prop: 'miss_count',
      label: '漏卡(次)',
      align: 'right',
      minWidth: 110,
      checked: true,
      formatter: (row: AttendanceRangeItem) =>
        h(
          'span',
          { class: ['attendance-number', { 'is-exception': row.miss_count > 0 }] },
          formatMetric(row.miss_count)
        )
    },
    {
      prop: 'actions',
      label: '操作',
      width: 110,
      align: 'center',
      checked: true,
      formatter: (row: AttendanceRangeItem) =>
        h(
          ElButton,
          {
            link: true,
            type: 'primary',
            size: 'small',
            onClick: (event: MouseEvent) => {
              event.stopPropagation()
              openRangeDetail(row)
            }
          },
          () => '查看明细'
        )
    }
  ])
  const rangeColumns = computed(() => rangeColumnChecks.value.filter((column) => column.checked))

  const loadRangeSummary = async () => {
    const range = rangeDateRange.value
    if (!Array.isArray(range) || range.length !== 2) return
    rangeLoading.value = true
    rangeError.value = ''
    try {
      const res = await fetchAttendanceRange({
        start_date: range[0],
        end_date: range[1]
      })
      if (res?.success && res.data) {
        let rows = res.data.result || []
        const scope = rangeScopeResolved.value
        if (scope && (scope.users.length || scope.positions.length || scope.departments.length)) {
          rows = rows.filter((row) => {
            if (scope.users.length && row.user_id && scope.users.includes(row.user_id)) return true
            if (scope.positions.length && row.title && scope.positions.includes(row.title))
              return true
            if (
              scope.departments.length &&
              row.department &&
              scope.departments.includes(row.department)
            ) {
              return true
            }
            return false
          })
        }
        rangeRows.value = rows
        rangeResultRange.value = [res.data.start_date || range[0], res.data.end_date || range[1]]
      } else {
        rangeRows.value = []
        rangeError.value = res?.msg || '考勤数据加载失败，请重新查询'
      }
    } catch {
      rangeRows.value = []
      rangeError.value = '考勤数据加载失败，请检查网络后重试'
    } finally {
      rangeLoading.value = false
    }
  }

  const resetRangeQuery = () => {
    rangeDateRange.value = [defaultRangeStart, defaultRangeEnd]
    rangeScopeValue.value = undefined
    rangeScopeResolved.value = null
    loadRangeSummary()
  }

  const rangeTotals = computed(() =>
    rangeRows.value.reduce(
      (total, row) => ({
        work_minutes: total.work_minutes + (row.work_minutes || 0),
        late_minutes: total.late_minutes + (row.late_minutes || 0),
        miss_count: total.miss_count + (row.miss_count || 0)
      }),
      { work_minutes: 0, late_minutes: 0, miss_count: 0 }
    )
  )

  const formatMetric = (value: number) => (value || 0).toLocaleString('zh-CN')

  const formatShortTime = (value: any) => {
    if (!value) return '--'
    const text = String(value)
    return text.length >= 5 ? text.slice(0, 5) : text
  }

  const formatClockTime = (value: any) => {
    if (!value) return '--'
    const text = String(value).replace('T', ' ')
    return text.length >= 19 ? text.slice(11, 19) : formatShortTime(value)
  }

  const formatTimeRange = (start: any, end: any) => {
    if (!start && !end) return '--'
    return `${formatShortTime(start)} - ${formatShortTime(end)}`
  }

  // 每日排班状态
  const toMonthString = (value: Date) =>
    `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}`
  const canEditShiftSchedule = computed(() => hasPermission(['hr-dp:btn:add', 'hr-dp:btn:update']))
  const shiftScheduleMonth = ref(toMonthString(new Date()))
  const shiftScheduleScopeValue = ref<any>(undefined)
  const shiftScheduleScopeResolved = ref<ScopeResolved | null>(null)
  const shiftScheduleLoading = ref(false)
  const shiftScheduleError = ref('')
  const shiftScheduleEmployees = ref<any[]>([])
  const shiftScheduleData = reactive<{
    schedules: ShiftScheduleSegment[]
    rests: ShiftScheduleRestDay[]
    people: ShiftSchedulePerson[]
  }>({
    schedules: [],
    rests: [],
    people: []
  })

  interface ShiftDaySegmentForm {
    start_time: string
    end_time: string
    room_name: string
    remark: string
  }

  const createDefaultShiftSegment = (): ShiftDaySegmentForm => ({
    start_time: '08:00:00',
    end_time: '18:00:00',
    room_name: '',
    remark: ''
  })

  const shiftDayDialogVisible = ref(false)
  const shiftDayDialogFromCell = ref(false)
  const shiftDaySaving = ref(false)
  const shiftDayForm = reactive<{
    user_id: string
    user_name: string
    schedule_date: string
    mode: ShiftScheduleDayMode
    reason: string
    segments: ShiftDaySegmentForm[]
  }>({
    user_id: '',
    user_name: '',
    schedule_date: '',
    mode: 'shift',
    reason: '',
    segments: []
  })

  const onShiftScheduleScopeResolved = (val: ScopeResolved) => {
    shiftScheduleScopeResolved.value = val
  }

  const shiftScheduleEmployeeOptions = computed(() =>
    shiftScheduleEmployees.value
      .map((emp) => ({
        user_id: emp.user_id || emp.user_name || '',
        user_name: emp.user_name || emp.user_id || '',
        department: emp.department || '',
        title: emp.title || ''
      }))
      .filter((emp) => emp.user_id && emp.user_name)
      .sort((a, b) => a.user_name.localeCompare(b.user_name, 'zh-CN'))
  )

  const formatShiftEmployeeLabel = (emp: {
    user_name: string
    department?: string
    title?: string
  }) => {
    const meta = [emp.department, emp.title].filter(Boolean).join(' · ')
    return meta ? `${emp.user_name}（${meta}）` : emp.user_name
  }

  const shiftScheduleDays = computed(() => {
    const parts = (shiftScheduleMonth.value || '').split('-')
    const year = Number(parts[0])
    const month = Number(parts[1])
    if (!year || !month) return []
    const totalDays = new Date(year, month, 0).getDate()
    const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return Array.from({ length: totalDays }, (_, idx) => {
      const day = idx + 1
      const date = new Date(year, month - 1, day)
      const dd = String(day).padStart(2, '0')
      const mm = String(month).padStart(2, '0')
      return {
        date: `${year}-${mm}-${dd}`,
        dayLabel: `${mm}-${dd}`,
        weekday: weekdays[date.getDay()],
        isWeekend: date.getDay() === 0 || date.getDay() === 6
      }
    })
  })

  const shiftScheduleSegmentsMap = computed(() => {
    const map = new Map<string, ShiftScheduleSegment[]>()
    for (const seg of shiftScheduleData.schedules) {
      const date = seg.schedule_date || ''
      const keys = [seg.user_id, seg.user_name].filter(Boolean) as string[]
      for (const key of keys) {
        const mapKey = `${key}|${date}`
        if (!map.has(mapKey)) map.set(mapKey, [])
        map.get(mapKey)!.push(seg)
      }
    }
    for (const list of map.values()) {
      list.sort((a, b) => (a.start_time || '').localeCompare(b.start_time || ''))
    }
    return map
  })

  const shiftScheduleRestMap = computed(() => {
    const map = new Map<string, ShiftScheduleRestDay>()
    for (const rest of shiftScheduleData.rests) {
      if (rest.user_name && rest.rest_date) {
        map.set(`${rest.user_name}|${rest.rest_date}`, rest)
      }
    }
    return map
  })

  const shiftScheduleRows = computed<ShiftSchedulePerson[]>(() => {
    const seen = new Set<string>()
    const rows: ShiftSchedulePerson[] = []
    for (const person of shiftScheduleData.people || []) {
      const uid = person.user_id || person.user_name
      if (!uid || seen.has(uid)) continue
      seen.add(uid)
      rows.push({
        ...person,
        user_id: uid,
        user_name: person.user_name || uid
      })
    }
    return rows.sort((a, b) => a.user_name.localeCompare(b.user_name, 'zh-CN'))
  })

  const getShiftSegments = (row: ShiftSchedulePerson, date: string) =>
    shiftScheduleSegmentsMap.value.get(`${row.user_id}|${date}`) || []

  // 月历单元格仅展示前两个时段，完整信息仍保留在悬浮提示与编辑弹窗中。
  const getVisibleShiftSegments = (row: ShiftSchedulePerson, date: string) =>
    getShiftSegments(row, date).slice(0, 2)

  const getHiddenShiftSegmentCount = (row: ShiftSchedulePerson, date: string) =>
    Math.max(0, getShiftSegments(row, date).length - 2)

  const getShiftRest = (row: ShiftSchedulePerson, date: string) =>
    shiftScheduleRestMap.value.get(`${row.user_name}|${date}`)

  const getShiftCellClass = (row: ShiftSchedulePerson, date: string) => {
    if (getShiftRest(row, date)) return 'shift-cell--rest'
    if (getShiftSegments(row, date).length) return 'shift-cell--shift'
    return 'shift-cell--pending'
  }

  const getShiftCellTitle = (row: ShiftSchedulePerson, date: string) => {
    const rest = getShiftRest(row, date)
    if (rest) return `休息${rest.reason ? `：${rest.reason}` : ''}`
    const segments = getShiftSegments(row, date)
    if (!segments.length) return '待排，点击设置'
    return segments
      .map((seg) => {
        const range = `${formatShortTime(seg.start_time)}-${formatShortTime(seg.end_time)}`
        return seg.room_name ? `${range} ${seg.room_name}` : range
      })
      .join('\n')
  }

  const shiftScheduleStats = computed(() => {
    let shift = 0
    let rest = 0
    let pending = 0
    for (const row of shiftScheduleRows.value) {
      for (const day of shiftScheduleDays.value) {
        if (getShiftRest(row, day.date)) rest += 1
        else if (getShiftSegments(row, day.date).length) shift += 1
        else pending += 1
      }
    }
    return {
      shift,
      rest,
      pending,
      segments: shiftScheduleData.schedules.length
    }
  })

  const loadShiftScheduleEmployees = async () => {
    const res = await fetchEmploymentList({ page: 1, pageSize: 500 })
    shiftScheduleEmployees.value = (res?.data?.result as any[]) || []
  }

  const loadShiftScheduleData = async () => {
    const month = shiftScheduleMonth.value || toMonthString(new Date())
    const parts = month.split('-')
    const year = Number(parts[0])
    const mon = Number(parts[1])
    if (!year || !mon) return
    const totalDays = new Date(year, mon, 0).getDate()
    const start = `${month}-01`
    const end = `${month}-${String(totalDays).padStart(2, '0')}`
    shiftScheduleLoading.value = true
    shiftScheduleError.value = ''
    try {
      const scopeUsers = shiftScheduleScopeResolved.value?.users?.length
        ? shiftScheduleScopeResolved.value.users.join(',')
        : undefined
      const pendingTasks: Promise<any>[] = [
        fetchShiftScheduleDayList({
          start_date: start,
          end_date: end,
          scope_users: scopeUsers
        })
      ]
      if (!shiftScheduleEmployees.value.length) {
        pendingTasks.push(loadShiftScheduleEmployees())
      }
      const [res] = await Promise.all(pendingTasks)
      if (res?.success && res.data) {
        shiftScheduleData.schedules = res.data.schedules || []
        shiftScheduleData.rests = res.data.rests || []
        shiftScheduleData.people = res.data.people || []
      } else {
        shiftScheduleData.schedules = []
        shiftScheduleData.rests = []
        shiftScheduleData.people = []
        shiftScheduleError.value = res?.msg || '排班数据加载失败，请重新查询'
      }
    } catch {
      shiftScheduleData.schedules = []
      shiftScheduleData.rests = []
      shiftScheduleData.people = []
      shiftScheduleError.value = '排班数据加载失败，请检查网络后重试'
    } finally {
      shiftScheduleLoading.value = false
    }
  }

  const resetShiftScheduleQuery = () => {
    shiftScheduleMonth.value = toMonthString(new Date())
    shiftScheduleScopeValue.value = undefined
    shiftScheduleScopeResolved.value = null
    loadShiftScheduleData()
  }

  const shiftDayDialogTitle = computed(() => {
    const name =
      shiftDayForm.user_name ||
      shiftScheduleEmployeeOptions.value.find((emp) => emp.user_id === shiftDayForm.user_id)
        ?.user_name ||
      ''
    if (name && shiftDayForm.schedule_date) {
      return `${name} · ${shiftDayForm.schedule_date} 排班`
    }
    return '新增排班'
  })

  const openShiftDayDialog = (row?: ShiftSchedulePerson, date?: string) => {
    if (!canEditShiftSchedule.value) return
    if (row && date) {
      shiftDayDialogFromCell.value = true
      shiftDayForm.user_id = row.user_id || row.user_name
      shiftDayForm.user_name = row.user_name
      shiftDayForm.schedule_date = date
      const rest = getShiftRest(row, date)
      const segments = getShiftSegments(row, date)
      if (rest) {
        shiftDayForm.mode = 'rest'
        shiftDayForm.reason = rest.reason || ''
        shiftDayForm.segments = []
      } else if (segments.length) {
        shiftDayForm.mode = 'shift'
        shiftDayForm.reason = ''
        shiftDayForm.segments = segments.map((seg) => ({
          start_time: seg.start_time || '',
          end_time: seg.end_time || '',
          room_name: seg.room_name || '',
          remark: seg.remark || ''
        }))
      } else {
        shiftDayForm.mode = 'pending'
        shiftDayForm.reason = ''
        shiftDayForm.segments = []
      }
    } else {
      shiftDayDialogFromCell.value = false
      const month = shiftScheduleMonth.value || toMonthString(new Date())
      const todayText = toLocalDateString(new Date())
      shiftDayForm.user_id = ''
      shiftDayForm.user_name = ''
      shiftDayForm.schedule_date = todayText.startsWith(month) ? todayText : `${month}-01`
      shiftDayForm.mode = 'shift'
      shiftDayForm.reason = ''
      shiftDayForm.segments = [createDefaultShiftSegment()]
    }
    shiftDayDialogVisible.value = true
  }

  const handleShiftDayPersonChange = (value: string) => {
    const emp = shiftScheduleEmployeeOptions.value.find((item) => item.user_id === value)
    shiftDayForm.user_name = emp?.user_name || ''
  }

  const handleShiftDayModeChange = (value: any) => {
    if (value === 'shift' && !shiftDayForm.segments.length) {
      shiftDayForm.segments = [createDefaultShiftSegment()]
    }
    if (value === 'rest' && !shiftDayForm.reason) {
      shiftDayForm.reason = '排班休息'
    }
  }

  const addShiftSegment = () => {
    shiftDayForm.segments.push(createDefaultShiftSegment())
  }

  const removeShiftSegment = (index: number) => {
    shiftDayForm.segments.splice(index, 1)
  }

  const timeToSeconds = (value: string) => {
    const parts = (value || '').split(':')
    const hours = Number(parts[0] || 0)
    const minutes = Number(parts[1] || 0)
    const seconds = Number(parts[2] || 0)
    return hours * 3600 + minutes * 60 + seconds
  }

  const validateShiftDaySegments = () => {
    if (!shiftDayForm.segments.length) return '请至少添加一个时间段'
    const normalized = shiftDayForm.segments.map((seg, index) => ({
      index: index + 1,
      start_time: seg.start_time,
      end_time: seg.end_time,
      startSeconds: timeToSeconds(seg.start_time),
      endSeconds: timeToSeconds(seg.end_time)
    }))
    for (const seg of normalized) {
      if (!seg.start_time || !seg.end_time) {
        return `第 ${seg.index} 个时间段请填写完整的开始和结束时间`
      }
      if (seg.startSeconds >= seg.endSeconds) {
        return `第 ${seg.index} 个时间段下班时间必须晚于上班时间`
      }
    }
    normalized.sort((a, b) => a.startSeconds - b.startSeconds)
    for (let i = 1; i < normalized.length; i += 1) {
      if (normalized[i].startSeconds < normalized[i - 1].endSeconds) {
        return '同一天的班次时间段不能重叠'
      }
    }
    return ''
  }

  const handleSaveShiftDay = async () => {
    if (shiftDaySaving.value || !canEditShiftSchedule.value) return
    if (!shiftDayForm.user_id) {
      ElMessage.warning('请选择人员')
      return
    }
    if (!shiftDayForm.schedule_date) {
      ElMessage.warning('请选择日期')
      return
    }
    const payload: ShiftScheduleDayPayload = {
      user_id: shiftDayForm.user_id,
      user_name: shiftDayForm.user_name || undefined,
      schedule_date: shiftDayForm.schedule_date,
      mode: shiftDayForm.mode
    }
    if (shiftDayForm.mode === 'shift') {
      const error = validateShiftDaySegments()
      if (error) {
        ElMessage.warning(error)
        return
      }
      payload.segments = [...shiftDayForm.segments]
        .sort((a, b) => timeToSeconds(a.start_time) - timeToSeconds(b.start_time))
        .map((seg) => ({
          start_time: seg.start_time,
          end_time: seg.end_time,
          room_name: seg.room_name.trim() || null,
          remark: seg.remark.trim() || null
        }))
    } else if (shiftDayForm.mode === 'rest') {
      payload.reason = shiftDayForm.reason.trim() || '排班休息'
    }

    shiftDaySaving.value = true
    try {
      const res = await fetchSaveShiftScheduleDay(payload)
      if (res?.success) {
        ElMessage.success('排班已保存')
        shiftDayDialogVisible.value = false
        await loadShiftScheduleData()
      } else {
        ElMessage.error(res?.msg || '保存失败')
      }
    } finally {
      shiftDaySaving.value = false
    }
  }

  const formatScheduleGap = (detail: AttendanceRangeDetail) => {
    const segments = detail.schedule_segments || []
    if (segments.length > 1) {
      const gaps: string[] = []
      for (let i = 1; i < segments.length; i += 1) {
        const prevEnd = timeToSeconds(segments[i - 1].end_time || '')
        const nextStart = timeToSeconds(segments[i].start_time || '')
        if (nextStart > prevEnd) {
          gaps.push(
            `${formatShortTime(segments[i - 1].end_time)}-${formatShortTime(segments[i].start_time)}`
          )
        }
      }
      return gaps.length ? gaps.join('，') : '--'
    }
    return formatTimeRange(detail.break_start, detail.break_end)
  }

  const currentTab = computed(() => tabs.find((t) => t.name === activeTab.value))
  const currentTabLabel = computed(() => currentTab.value?.label || '')
  const currentTabEnglish = computed(() => currentTab.value?.english || 'HR OPERATIONS')
  const currentTabOrder = computed(() =>
    String(
      Math.max(
        0,
        tabs.findIndex((tab) => tab.name === activeTab.value)
      ) + 1
    ).padStart(2, '0')
  )
  const currentTabDescription = computed(() => tabDescriptions[activeTab.value] || '')
  const currentFields = computed(() => currentTab.value?.fields || [])
  const searchFields = computed(() => currentFields.value.filter((f) => f.inSearch))
  const formFields = computed(() => currentFields.value.filter((f) => f.inForm))
  const tableFields = computed(() => currentFields.value.filter((f) => f.inTable))

  const formatDateTime = (value: any) => {
    if (value === null || value === undefined || value === '') return '--'
    const s = String(value)
    return s.replace('T', ' ').slice(0, 19)
  }

  const buildColumns = (): ColumnOption[] => {
    const cols: ColumnOption[] = [
      { type: 'selection', width: 46, checked: true, disabled: true },
      { type: 'index', width: 60, label: '序号', align: 'center', checked: true, disabled: true }
    ]
    for (const field of tableFields.value) {
      const col: ColumnOption = {
        prop: field.key,
        label: field.label,
        align: 'left',
        minWidth: 140,
        showOverflowTooltip: true,
        checked: true
      }
      if (field.type === 'datetime') {
        col.formatter = (row: any) => formatDateTime(row[field.key])
      }
      cols.push(col)
    }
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
        if (hasPermission('hr-dp:btn:update')) {
          buttons.push(
            h(
              ElButton,
              { type: 'primary', link: true, size: 'small', onClick: () => handleEdit(row) },
              () => '编辑'
            )
          )
        }
        if (hasPermission('hr-dp:btn:delete')) {
          buttons.push(
            h(
              ElButton,
              { type: 'danger', link: true, size: 'small', onClick: () => handleDelete(row) },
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

  const resetSearch = () => {
    for (const key of Object.keys(searchForm)) {
      delete searchForm[key]
    }
    searchScopeValue.value = undefined
    searchScopeResolved.value = null
    pagination.current = 1
  }

  const buildParams = () => {
    const params: Record<string, any> = {
      page: pagination.current,
      pageSize: pagination.size
    }
    for (const field of searchFields.value) {
      const value = searchForm[field.key]
      if (value === null || value === undefined || value === '') continue
      params[field.key] = value
    }
    // 级联勾选展开为 user_id 列表（勾选部门/职位等同选全部下级人员）
    if (searchScopeResolved.value?.users?.length) {
      params.scope_users = searchScopeResolved.value.users.join(',')
    }
    return params
  }

  const loadList = async () => {
    if (activeTab.value === 'attendanceRange') {
      await loadRangeSummary()
      return
    }
    if (activeTab.value === 'shiftSchedule') {
      await loadShiftScheduleData()
      return
    }
    loading.value = true
    loadError.value = ''
    try {
      const params = buildParams()
      let response
      switch (activeTab.value) {
        case 'clockRecord':
          response = await fetchClockRecordList(params)
          break
        case 'shiftRule': {
          const keyword = String(searchForm.user_name || '').trim()
          const res = await fetchShiftRuleList(keyword ? { user_name: keyword } : {})
          if (!res?.success) {
            list.value = []
            pagination.total = 0
            loadError.value = res?.msg || '班次规则加载失败，请重新查询'
            return
          }
          const rows = (res?.data?.result as any[]) || []
          const maxPage = Math.max(1, Math.ceil(rows.length / pagination.size))
          if (pagination.current > maxPage) pagination.current = maxPage
          const start = (pagination.current - 1) * pagination.size
          list.value = rows.slice(start, start + pagination.size)
          pagination.total = rows.length
          return
        }
        case 'restDay':
          response = await fetchRestDayList(params)
          break
        case 'leaveRecord':
          response = await fetchLeaveRecordList(params)
          break
        default:
          response = await fetchEmploymentList(params)
      }
      if (response?.success && response.data) {
        list.value = response.data.result || []
        pagination.total = response.data.total || 0
      } else {
        list.value = []
        pagination.total = 0
        loadError.value = response?.msg || '数据加载失败，请重新查询'
      }
    } catch {
      list.value = []
      pagination.total = 0
      loadError.value = '数据加载失败，请检查网络后重试'
    } finally {
      loading.value = false
    }
  }

  const handleNavSelect = (name: string) => {
    if (name === activeTab.value) return
    activeTab.value = name
    dialogVisible.value = false
    rangeDetailVisible.value = false
    shiftDayDialogVisible.value = false
    if (name === 'shiftSchedule') {
      shiftScheduleMonth.value = toMonthString(new Date())
      shiftScheduleScopeValue.value = undefined
      shiftScheduleScopeResolved.value = null
    }
    selectedRows.value = []
    list.value = []
    resetSearch()
    columnChecks.value = buildColumns()
    loadList()
  }

  const handleSearch = () => {
    pagination.current = 1
    loadList()
  }

  const handleReset = () => {
    resetSearch()
    loadList()
  }

  const handleSizeChange = (size: number) => {
    pagination.size = size
    pagination.current = 1
    loadList()
  }

  const handleCurrentChange = (current: number) => {
    pagination.current = current
    loadList()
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
    formScopeValue.value = undefined
    formScopeResolved.value = null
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
    if (submitting.value) return
    const missingField = formFields.value.find((field) => {
      if (!field.required) return false
      const value = form[field.key]
      return (
        value === null ||
        value === undefined ||
        value === '' ||
        (typeof value === 'string' && !value.trim())
      )
    })
    if (missingField) {
      ElMessage.warning(`请填写${missingField.label}`)
      return
    }
    const payload: Record<string, any> = {}
    for (const field of formFields.value) {
      const value = form[field.key]
      payload[field.key] = value === null || value === undefined || value === '' ? null : value
    }

    submitting.value = true
    try {
      let response
      switch (activeTab.value) {
        case 'clockRecord':
          response = editId.value
            ? await fetchUpdateClockRecord(editId.value, payload)
            : await fetchAddClockRecord(payload)
          break
        case 'shiftRule': {
          // 每人一条规则：级联选多人时批量建，单人编辑走 update
          const users = formScopeResolved.value?.users || []
          if (!editId.value && users.length > 0) {
            const records = users.map((uid, idx) => ({
              ...payload,
              user_id: uid,
              user_name: formScopeResolved.value!.names[idx] || uid
            }))
            response = await fetchBatchShiftRule(records)
          } else {
            response = editId.value
              ? await fetchUpdateShiftRule(editId.value, payload)
              : await fetchBatchShiftRule([payload])
          }
          break
        }
        case 'restDay': {
          const names = formScopeResolved.value?.names || []
          if (!editId.value && names.length > 0) {
            const records = names.map((name) => ({ ...payload, user_name: name }))
            response = await fetchBatchRestDay(records)
          } else {
            response = await fetchBatchRestDay([payload])
          }
          break
        }
        case 'leaveRecord': {
          // 级联选人：选了多个 user_id 时批量生成；单条编辑走 update
          const users = formScopeResolved.value?.users || []
          if (!editId.value && users.length > 0) {
            const records = users.map((uid, idx) => ({
              ...payload,
              user_id: uid,
              user_name: formScopeResolved.value!.names[idx] || uid
            }))
            response = await fetchBatchLeaveRecord(records)
          } else {
            response = editId.value
              ? await fetchUpdateLeaveRecord(editId.value, payload)
              : await fetchAddLeaveRecord(payload)
          }
          break
        }
        default:
          response = editId.value
            ? await fetchUpdateEmployment(editId.value, payload)
            : await fetchAddEmployment(payload)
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
    switch (activeTab.value) {
      case 'clockRecord':
        response = await fetchDeleteClockRecord(row.id)
        break
      case 'shiftRule':
        response = await fetchDeleteShiftRule(row.id)
        break
      case 'restDay':
        response = await fetchDeleteRestDay(row.id)
        break
      case 'leaveRecord':
        response = await fetchDeleteLeaveRecord(row.id)
        break
      default:
        response = await fetchDeleteEmployment(row.id)
    }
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
    let success = false
    if (activeTab.value === 'clockRecord') {
      const response = await fetchDeleteClockRecordList(ids)
      success = !!response?.success
    } else if (activeTab.value === 'employment') {
      const response = await fetchDeleteEmploymentList(ids)
      success = !!response?.success
    } else {
      // 班次规则/休息日期/假别记录：逐个删除
      const delMap: Record<string, (id: number) => Promise<any>> = {
        shiftRule: fetchDeleteShiftRule,
        restDay: fetchDeleteRestDay,
        leaveRecord: fetchDeleteLeaveRecord
      }
      const del = delMap[activeTab.value]
      if (del) {
        const results = await Promise.all(ids.map((id) => del(id)))
        success = results.every((r) => !!r?.success)
      }
    }
    if (success) {
      ElMessage.success('删除成功')
      selectedRows.value = []
      loadList()
    } else {
      ElMessage.error('删除失败')
    }
  }

  onMounted(() => {
    loadList()
  })
</script>

<style lang="scss" scoped>
  .hr-dp {
    --hr-border: var(--el-border-color-lighter);
    --hr-subtle: var(--el-fill-color-light);
    --hr-muted: var(--el-text-color-secondary);
    --hr-shadow: 0 1px 2px rgb(15 23 42 / 3%), 0 5px 18px rgb(15 23 42 / 3%);

    height: 100%;
    min-height: 0;
    color: var(--el-text-color-primary);
    background: var(--art-main-bg-color);
  }

  .workspace-shell {
    display: flex;
    height: 100%;
    min-height: 0;
    overflow: hidden;
  }

  .workspace-sidebar {
    display: flex;
    flex: 0 0 224px;
    flex-direction: column;
    width: 224px;
    padding: 22px 14px 16px;
    background: var(--el-bg-color);
    border-right: 1px solid var(--hr-border);
  }

  .workspace-brand {
    display: flex;
    gap: 11px;
    align-items: center;
    padding: 0 8px 24px;
    border-bottom: 1px solid var(--hr-border);

    &__mark {
      display: inline-flex;
      flex: 0 0 38px;
      align-items: center;
      justify-content: center;
      width: 38px;
      height: 38px;
      font-size: 13px;
      font-weight: 700;
      color: #fff;
      letter-spacing: 0.4px;
      background: var(--el-color-primary);
      border-radius: 10px;
      box-shadow: 0 4px 10px rgb(37 99 235 / 16%);
    }

    &__copy {
      min-width: 0;

      strong,
      span {
        display: block;
      }

      strong {
        margin-bottom: 3px;
        font-size: 15px;
        font-weight: 650;
        letter-spacing: 0.2px;
      }

      span {
        font-size: 10px;
        color: var(--hr-muted);
        letter-spacing: 0.5px;
        white-space: nowrap;
      }
    }
  }

  .workspace-nav {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding-top: 22px;

    &__caption {
      padding: 0 12px 8px;
      font-size: 11px;
      font-weight: 500;
      color: var(--el-text-color-placeholder);
      letter-spacing: 1px;
    }

    &__item {
      position: relative;
      display: flex;
      gap: 11px;
      align-items: center;
      width: 100%;
      height: 42px;
      padding: 0 12px;
      font-family: inherit;
      font-size: 13px;
      color: var(--el-text-color-regular);
      text-align: left;
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: 8px;
      transition:
        color 0.15s ease,
        background-color 0.15s ease;

      &:hover {
        color: var(--el-text-color-primary);
        background: var(--el-fill-color-light);
      }

      &:focus-visible {
        outline: 2px solid var(--el-color-primary-light-5);
        outline-offset: 1px;
      }

      &.is-active {
        font-weight: 600;
        color: var(--el-color-primary);
        background: var(--el-color-primary-light-9);
      }

      .el-icon {
        flex: 0 0 17px;
      }
    }

    &__indicator {
      position: absolute;
      top: 13px;
      right: 9px;
      width: 3px;
      height: 16px;
      background: var(--el-color-primary);
      border-radius: 3px;
    }
  }

  .workspace-sidebar__footer {
    display: flex;
    gap: 8px;
    align-items: center;
    padding: 14px 12px 2px;
    margin-top: auto;
    font-size: 11px;
    color: var(--el-text-color-placeholder);
    border-top: 1px solid var(--hr-border);
  }

  .workspace-sidebar__status {
    width: 6px;
    height: 6px;
    background: var(--el-color-success);
    border-radius: 50%;
  }

  .workspace-main {
    flex: 1;
    min-width: 0;
    padding: 28px 30px 40px;
    overflow: auto;
    background: var(--art-main-bg-color);
  }

  .workspace-content {
    width: 100%;
    min-width: 0;
    max-width: 1520px;
    margin: 0 auto;

    &--wide {
      max-width: none;
    }
  }

  .page-header {
    display: flex;
    gap: 20px;
    align-items: flex-start;
    justify-content: space-between;
    margin-bottom: 24px;

    &__copy {
      min-width: 0;
    }

    &__module {
      flex-shrink: 0;
      padding-top: 5px;
      font-size: 11px;
      font-weight: 500;
      color: var(--el-text-color-placeholder);
      letter-spacing: 1.2px;
    }

    .page-eyebrow {
      display: block;
      margin-bottom: 8px;
      font-size: 11px;
      font-weight: 600;
      color: var(--el-color-primary);
      letter-spacing: 1.4px;
    }

    h1 {
      margin: 0 0 8px;
      font-size: 26px;
      font-weight: 650;
      line-height: 1.25;
      color: var(--el-text-color-primary);
      letter-spacing: -0.4px;
    }

    p {
      max-width: 720px;
      margin: 0;
      font-size: 13px;
      line-height: 1.6;
      color: var(--hr-muted);
    }
  }

  .filter-panel {
    padding: 18px 20px 20px;
    margin-bottom: 16px;
    background: var(--el-bg-color);
    border: 1px solid var(--hr-border);
    border-radius: 12px;
    box-shadow: var(--hr-shadow);

    &__heading {
      display: flex;
      gap: 12px;
      align-items: baseline;
      margin-bottom: 16px;

      strong {
        font-size: 13px;
        font-weight: 600;
      }

      span {
        font-size: 12px;
        color: var(--hr-muted);
      }
    }
  }

  .filter-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    align-items: flex-end;

    &--range,
    &--schedule {
      .search-item--scope {
        flex-basis: 340px;
      }
    }
  }

  .search-item {
    display: flex;
    flex: 0 1 180px;
    flex-direction: column;
    gap: 7px;
    min-width: 150px;

    &--scope {
      flex: 1 1 300px;
      min-width: 260px;
    }

    &--date-range {
      flex: 0 1 300px;
      min-width: 280px;
    }

    &--month {
      flex-basis: 160px;
      min-width: 150px;
    }

    .search-label {
      font-size: 12px;
      font-weight: 500;
      line-height: 1;
      color: var(--el-text-color-regular);
    }

    .filter-input,
    .range-date-picker,
    .el-date-editor {
      width: 100%;
    }
  }

  .filter-actions {
    display: flex;
    flex-shrink: 0;
    gap: 8px;
    align-items: center;
    margin-left: auto;

    .el-button + .el-button {
      margin-left: 0;
    }
  }

  .schedule-add-button {
    flex-shrink: 0;
    margin-left: 0;
  }

  .data-card {
    overflow: hidden;
    background: var(--el-bg-color);
    border: 1px solid var(--hr-border);
    border-radius: 12px;
    box-shadow: var(--hr-shadow);

    :deep(.el-card__body) {
      padding: 0;
    }

    &__heading {
      display: flex;
      gap: 16px;
      align-items: center;
      justify-content: space-between;
      min-height: 64px;
      padding: 14px 18px;
      border-bottom: 1px solid var(--hr-border);

      > div:first-child {
        display: flex;
        flex-direction: column;
        gap: 5px;
        min-width: 0;
      }

      strong {
        font-size: 14px;
        font-weight: 600;
      }

      span {
        font-size: 12px;
        color: var(--hr-muted);
      }
    }

    :deep(.table-header) {
      min-height: 54px;
      padding: 9px 18px;
      border-bottom: 1px solid var(--hr-border);
    }

    :deep(.art-table > .el-table) {
      margin-top: 0;
    }

    :deep(.custom-pagination) {
      padding: 2px 18px 16px;
    }
  }

  .record-count {
    flex-shrink: 0;
    padding: 4px 9px;
    font-size: 11px !important;
    color: var(--el-text-color-regular) !important;
    background: var(--hr-subtle);
    border-radius: 5px;
  }

  .table-actions {
    display: flex;
    gap: 8px;
    align-items: center;

    .el-button + .el-button {
      margin-left: 0;
    }
  }

  .table-caption {
    font-size: 12px;
    font-weight: 500;
    color: var(--hr-muted);
  }

  .inline-error {
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
    padding: 9px 12px;
    margin: 12px 18px 0;
    font-size: 12px;
    color: var(--el-color-danger);
    background: var(--el-color-danger-light-9);
    border: 1px solid var(--el-color-danger-light-7);
    border-radius: 7px;
  }

  .data-table {
    :deep(.el-table__header th.el-table__cell) {
      height: 44px;
      font-size: 12px;
      font-weight: 600;
      color: var(--el-text-color-regular);
      background: var(--el-fill-color-lighter);
    }

    :deep(.el-table__body td.el-table__cell) {
      height: 50px;
      font-size: 13px;
      color: var(--el-text-color-regular);
    }

    :deep(.el-table__row) {
      transition: background-color 0.15s ease;
    }
  }

  .metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 16px;
  }

  .metric-card {
    position: relative;
    min-width: 0;
    padding: 18px 20px;
    overflow: hidden;
    background: var(--el-bg-color);
    border: 1px solid var(--hr-border);
    border-radius: 12px;
    box-shadow: var(--hr-shadow);

    &::before {
      position: absolute;
      top: 18px;
      bottom: 18px;
      left: 0;
      width: 3px;
      content: '';
      background: var(--el-border-color);
      border-radius: 0 3px 3px 0;
    }

    &__label {
      display: block;
      margin-bottom: 10px;
      font-size: 12px;
      font-weight: 500;
      color: var(--hr-muted);
    }

    &__value {
      display: flex;
      gap: 7px;
      align-items: baseline;
      margin-bottom: 8px;

      strong {
        overflow: hidden;
        font-size: 27px;
        font-weight: 650;
        font-variant-numeric: tabular-nums;
        line-height: 1.2;
        color: var(--el-text-color-primary);
        text-overflow: ellipsis;
      }

      span {
        flex-shrink: 0;
        font-size: 12px;
        color: var(--hr-muted);
      }
    }

    &__hint {
      display: block;
      overflow: hidden;
      font-size: 11px;
      color: var(--el-text-color-placeholder);
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    &--primary::before {
      background: var(--el-color-primary);
    }

    &--primary .metric-card__value strong {
      color: var(--el-color-primary);
    }

    &--warning::before {
      background: var(--el-color-warning);
    }

    &--warning .metric-card__value strong {
      color: var(--el-color-warning);
    }
  }

  .range-table-card {
    :deep(.el-table__body .el-table__row) {
      cursor: pointer;
    }

    :deep(.el-table__body .el-table__row:hover > td.el-table__cell) {
      background: var(--el-color-primary-light-9);
    }
  }

  .employee-cell {
    display: flex;
    flex-direction: column;
    gap: 3px;

    strong {
      font-size: 13px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }

  .attendance-number {
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--el-text-color-primary);

    &.is-exception {
      display: inline-block;
      min-width: 28px;
      padding: 2px 6px;
      color: var(--el-color-warning);
      background: var(--el-color-warning-light-9);
      border-radius: 4px;
    }
  }

  .dialog-heading {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding-right: 28px;

    strong {
      font-size: 17px;
      font-weight: 650;
      color: var(--el-text-color-primary);
    }

    span {
      font-size: 12px;
      font-weight: 400;
      line-height: 1.5;
      color: var(--hr-muted);
    }
  }

  :global(.hr-dialog) {
    overflow: hidden;
    border-radius: 14px;
    box-shadow: 0 20px 60px rgb(15 23 42 / 18%);
  }

  :global(.hr-dialog .el-dialog__header) {
    padding: 20px 24px 17px;
    margin-right: 0;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }

  :global(.hr-dialog .el-dialog__headerbtn) {
    top: 14px;
    right: 14px;
    width: 32px;
    height: 32px;
  }

  :global(.hr-dialog .el-dialog__body) {
    max-height: 70vh;
    padding: 22px 24px;
    overflow: auto;
  }

  :global(.hr-dialog .el-dialog__footer) {
    padding: 13px 24px;
    background: var(--el-fill-color-lighter);
    border-top: 1px solid var(--el-border-color-lighter);
  }

  .dialog-form {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 2px 16px;

    .form-item--wide {
      grid-column: 1 / -1;
    }

    :deep(.el-form-item__label) {
      height: auto;
      margin-bottom: 7px;
      font-size: 12px;
      font-weight: 500;
      line-height: 1.4;
      color: var(--el-text-color-regular);
    }
  }

  .attendance-detail {
    display: flex;
    flex-direction: column;
    gap: 16px;

    &__metrics {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }

    &__table-heading {
      display: flex;
      gap: 12px;
      align-items: baseline;
      justify-content: space-between;
      padding-top: 2px;

      strong {
        font-size: 13px;
        font-weight: 600;
      }

      span {
        font-size: 11px;
        color: var(--hr-muted);
      }
    }

    &__empty {
      overflow: hidden;
      border: 1px dashed var(--el-border-color);
      border-radius: 8px;
    }
  }

  .attendance-person-card {
    display: flex;
    gap: 12px;
    align-items: center;
    padding: 14px 16px;
    background: var(--el-fill-color-lighter);
    border: 1px solid var(--hr-border);
    border-radius: 9px;

    &__avatar {
      display: inline-flex;
      flex: 0 0 38px;
      align-items: center;
      justify-content: center;
      width: 38px;
      height: 38px;
      font-size: 14px;
      font-weight: 600;
      color: var(--el-color-primary);
      background: var(--el-color-primary-light-9);
      border-radius: 9px;
    }

    &__identity {
      display: flex;
      flex: 1;
      flex-direction: column;
      gap: 4px;
      min-width: 0;

      strong {
        font-size: 15px;
        font-weight: 600;
      }

      span {
        overflow: hidden;
        font-size: 12px;
        color: var(--hr-muted);
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }

    &__count {
      flex-shrink: 0;
      font-size: 12px;
      color: var(--hr-muted);
    }
  }

  .attendance-metric {
    padding: 13px 16px;
    background: var(--el-bg-color);
    border: 1px solid var(--hr-border);
    border-radius: 8px;

    > span {
      display: block;
      margin-bottom: 7px;
      font-size: 11px;
      color: var(--hr-muted);
    }

    strong {
      font-size: 21px;
      font-weight: 650;
      font-variant-numeric: tabular-nums;
      color: var(--el-text-color-primary);
    }

    small {
      margin-left: 6px;
      font-size: 11px;
      font-weight: 400;
      color: var(--hr-muted);
    }

    &.is-warning strong {
      color: var(--el-color-warning);
    }
  }

  .attendance-detail-table {
    overflow: hidden;
    border: 1px solid var(--hr-border);
    border-radius: 8px;

    :deep(.el-table__header th.el-table__cell) {
      font-size: 11px;
      font-weight: 600;
      color: var(--el-text-color-regular);
      background: var(--el-fill-color-lighter);
    }

    :deep(.el-table__body td.el-table__cell) {
      font-size: 12px;
    }
  }

  .attendance-segments {
    display: flex;
    flex-direction: column;
    gap: 3px;
    font-size: 12px;
    line-height: 1.45;

    small {
      font-size: 10px;
      color: var(--hr-muted);
    }
  }

  .exception-value {
    display: inline-block;
    min-width: 26px;
    padding: 2px 5px;
    font-weight: 600;
    color: var(--el-color-warning);
    background: var(--el-color-warning-light-9);
    border-radius: 4px;
  }

  .shift-schedule-card {
    :deep(.el-card__body) {
      display: flex;
      flex-direction: column;
      padding: 0;
    }
  }

  .schedule-card-heading {
    flex-wrap: wrap;
  }

  .shift-legend {
    display: flex;
    flex-direction: row !important;
    flex-wrap: wrap;
    gap: 14px !important;
    align-items: center;

    > span {
      display: inline-flex;
      gap: 5px;
      align-items: center;
      font-size: 11px;
      white-space: nowrap;
    }

    i {
      width: 8px;
      height: 8px;
      border-radius: 2px;

      &.is-shift {
        background: var(--el-color-primary-light-5);
      }

      &.is-rest {
        background: var(--el-color-success-light-5);
      }

      &.is-pending {
        background: var(--el-fill-color-darker);
        border: 1px solid var(--el-border-color);
      }
    }
  }

  .shift-schedule-wrap {
    position: relative;
    height: clamp(360px, calc(100vh - 385px), 720px);
    min-height: 360px;
    overflow: hidden;

    :deep(.el-table) {
      height: 100%;
    }
  }

  .shift-schedule-table {
    --el-table-border-color: var(--el-border-color-lighter);
    --el-table-header-bg-color: var(--el-fill-color-lighter);

    font-size: 12px;

    :deep(.el-table__cell) {
      padding: 6px;
      border-right: 1px solid var(--el-border-color-lighter);
    }

    :deep(.el-table__header th.el-table__cell) {
      height: 52px;
      background: var(--el-fill-color-lighter);
    }

    :deep(.el-table__body td.el-table__cell) {
      height: 76px;
    }

    :deep(.el-table__body td.is-weekend-column) {
      background: var(--el-fill-color-lighter);
    }

    :deep(.el-table__fixed-left) {
      box-shadow: 4px 0 10px rgb(15 23 42 / 4%);
    }
  }

  .shift-person {
    display: flex;
    gap: 9px;
    align-items: center;
    min-width: 0;
    padding: 0 3px;
    text-align: left;

    &__avatar {
      display: inline-flex;
      flex: 0 0 30px;
      align-items: center;
      justify-content: center;
      width: 30px;
      height: 30px;
      font-size: 11px;
      font-weight: 600;
      color: var(--el-color-primary);
      background: var(--el-color-primary-light-9);
      border-radius: 7px;
    }

    > div {
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }

    strong {
      font-size: 12px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    > div > span {
      overflow: hidden;
      font-size: 10px;
      color: var(--hr-muted);
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .shift-day-header {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: center;
    line-height: 1.2;

    strong {
      font-size: 12px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: var(--el-text-color-primary);
    }

    span {
      font-size: 10px;
      color: var(--hr-muted);
    }

    &.is-weekend {
      strong,
      span {
        color: var(--el-color-warning);
      }
    }
  }

  .shift-cell {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: stretch;
    justify-content: center;
    width: 100%;
    min-height: 60px;
    padding: 5px;
    font: inherit;
    color: var(--el-text-color-primary);
    cursor: pointer;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    transition:
      border-color 0.15s ease,
      box-shadow 0.15s ease;

    &:hover:not(:disabled) {
      border-color: var(--el-color-primary-light-5);
      box-shadow: 0 0 0 2px var(--el-color-primary-light-9);
    }

    &:focus-visible {
      outline: 2px solid var(--el-color-primary);
      outline-offset: 1px;
    }

    &:disabled {
      cursor: default;
    }

    &--shift {
      background: var(--el-color-primary-light-9);
    }

    &--rest {
      color: var(--el-color-success-dark-2);
      background: var(--el-color-success-light-9);
      border-color: var(--el-color-success-light-7);
    }

    &--pending {
      color: var(--el-text-color-placeholder);
      background: var(--el-bg-color);
      border: 1px dashed var(--el-border-color);
    }
  }

  .shift-cell__segment {
    display: block;
    width: 100%;
    padding: 3px 4px;
    overflow: hidden;
    line-height: 1.35;
    text-align: center;
    background: var(--el-bg-color);
    border: 1px solid var(--el-color-primary-light-7);
    border-radius: 4px;

    strong {
      display: block;
      font-size: 10px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: var(--el-color-primary-dark-2);
      white-space: nowrap;
    }

    span {
      display: block;
      overflow: hidden;
      font-size: 9px;
      color: var(--hr-muted);
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .shift-cell__state,
  .shift-cell__pending,
  .shift-cell__more {
    font-size: 11px;
    font-weight: 500;
  }

  .shift-cell__more {
    color: var(--el-color-primary);
  }

  .shift-schedule-empty {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
  }

  .shift-schedule-summary {
    display: flex;
    flex-wrap: wrap;
    gap: 12px 28px;
    justify-content: flex-end;
    padding: 13px 18px;
    font-size: 12px;
    color: var(--hr-muted);
    border-top: 1px solid var(--hr-border);

    strong {
      margin: 0 2px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: var(--el-text-color-primary);
    }
  }

  .shift-day-form {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .shift-day-grid {
    display: grid;
    grid-template-columns: minmax(190px, 1fr) minmax(160px, 0.75fr) auto;
    gap: 16px;
    align-items: end;
  }

  .shift-day-field {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-width: 0;

    &--mode {
      min-width: 238px;
    }
  }

  .shift-day-field__label {
    font-size: 12px;
    font-weight: 500;
    color: var(--el-text-color-regular);
  }

  .shift-rest-panel {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 16px;
    background: var(--el-color-success-light-9);
    border: 1px solid var(--el-color-success-light-7);
    border-radius: 9px;

    p {
      margin: 0;
      font-size: 11px;
      line-height: 1.5;
      color: var(--hr-muted);
    }
  }

  .shift-segment-editor {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-top: 18px;
    border-top: 1px solid var(--hr-border);

    &__heading {
      display: flex;
      gap: 16px;
      align-items: center;
      justify-content: space-between;

      > div {
        display: flex;
        flex-direction: column;
        gap: 4px;
      }

      strong {
        font-size: 13px;
        font-weight: 600;
      }

      span {
        font-size: 11px;
        color: var(--hr-muted);
      }
    }

    &__footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      color: var(--hr-muted);
    }
  }

  .shift-segment-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-height: 320px;
    padding-right: 3px;
    overflow-y: auto;
  }

  .shift-segment-item {
    padding: 12px 14px 14px;
    background: var(--el-fill-color-lighter);
    border: 1px solid var(--hr-border);
    border-radius: 9px;

    &__heading {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 10px;

      > span {
        font-size: 11px;
        font-weight: 600;
        color: var(--el-color-primary);
        letter-spacing: 0.4px;
      }
    }
  }

  .shift-segment-grid {
    display: grid;
    grid-template-columns: 0.8fr 0.8fr 1.1fr 1.3fr;
    gap: 10px;
  }

  .shift-segment-field {
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;

    > span {
      font-size: 10px;
      color: var(--hr-muted);
    }

    :deep(.el-date-editor) {
      width: 100%;
    }
  }

  .shift-day-pending-tip {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding: 15px 16px;
    background: var(--el-fill-color-lighter);
    border: 1px dashed var(--el-border-color);
    border-radius: 8px;

    strong {
      font-size: 12px;
      font-weight: 600;
    }

    span {
      font-size: 11px;
      line-height: 1.6;
      color: var(--hr-muted);
    }
  }

  @media (width <= 1200px) {
    .workspace-main {
      padding: 24px 22px 34px;
    }

    .metrics-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .shift-day-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .shift-day-field--mode {
      grid-column: 1 / -1;
    }

    .shift-segment-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }

  @media (width <= 900px) {
    .workspace-sidebar {
      flex-basis: 200px;
      width: 200px;
    }

    .workspace-main {
      padding: 22px 18px 30px;
    }

    .filter-actions {
      margin-left: 0;
    }
  }

  @media (width <= 720px) {
    .workspace-shell {
      flex-direction: column;
    }

    .workspace-sidebar {
      flex: 0 0 auto;
      width: 100%;
      padding: 12px;
      border-right: 0;
      border-bottom: 1px solid var(--hr-border);
    }

    .workspace-brand {
      padding: 0 2px 12px;
      border-bottom: 0;
    }

    .workspace-brand__mark {
      flex-basis: 32px;
      width: 32px;
      height: 32px;
      border-radius: 8px;
    }

    .workspace-nav {
      flex-direction: row;
      gap: 4px;
      padding-top: 4px;
      overflow-x: auto;

      &__caption {
        display: none;
      }

      &__item {
        flex: 0 0 auto;
        width: auto;
        height: 36px;
        padding: 0 10px;
        white-space: nowrap;
      }

      &__indicator {
        display: none;
      }
    }

    .workspace-sidebar__footer,
    .page-header__module {
      display: none;
    }

    .workspace-main {
      padding: 20px 14px 28px;
    }

    .page-header {
      margin-bottom: 18px;
    }

    .page-header h1 {
      font-size: 23px;
    }

    .filter-panel {
      padding: 16px;
    }

    .filter-panel__heading,
    .attendance-detail__table-heading {
      flex-direction: column;
      gap: 4px;
    }

    .search-item,
    .search-item--scope,
    .search-item--date-range,
    .search-item--month {
      flex: 1 1 100%;
      min-width: 0;
    }

    .filter-actions {
      width: 100%;
    }

    .schedule-add-button {
      width: 100%;
      margin-left: 0;
    }

    .data-card__heading {
      align-items: flex-start;
    }

    .dialog-form {
      grid-template-columns: minmax(0, 1fr);
    }

    .dialog-form .form-item--wide {
      grid-column: auto;
    }

    .shift-day-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .shift-day-field--mode {
      grid-column: auto;
      min-width: 0;
    }

    .attendance-person-card__count {
      display: none;
    }
  }

  @media (width <= 520px) {
    .metrics-grid,
    .attendance-detail__metrics,
    .shift-segment-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .metric-card__hint {
      white-space: normal;
    }

    .shift-schedule-summary {
      justify-content: flex-start;
    }

    .shift-segment-editor__heading {
      align-items: flex-start;
    }

    :global(.hr-dialog .el-dialog__header) {
      padding: 18px;
    }

    :global(.hr-dialog .el-dialog__body) {
      padding: 18px;
    }

    :global(.hr-dialog .el-dialog__footer) {
      padding: 12px 18px;
    }
  }
</style>
