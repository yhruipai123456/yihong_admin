<!-- 人力行政：部门→职位→人员 级联多选，支持搜索与手工输入 -->
<template>
  <div class="hr-scope-cascader">
    <ElCascader
      v-if="!inputMode"
      v-model="innerValue"
      :options="tree"
      :multiple="multiple"
      :check-strictly="false"
      :show-all-levels="true"
      :props="cascaderProps"
      :placeholder="placeholder"
      filterable
      clearable
      :disabled="disabled"
      :style="{ width }"
      @change="handleChange"
    />
    <ElInput
      v-else
      v-model="inputText"
      :placeholder="inputPlaceholder"
      clearable
      :disabled="disabled"
      :style="{ width }"
      @change="handleInputChange"
    />
    <ElButton
      v-if="allowInput"
      link
      size="small"
      class="mode-toggle"
      @click="toggleMode"
    >
      {{ inputMode ? '选择' : '输入' }}
    </ElButton>
  </div>
</template>

<script setup lang="ts">
  import { computed, onMounted, ref, watch } from 'vue'
  import { ElButton, ElCascader, ElInput } from 'element-plus'
  import { fetchEmploymentTree } from '@/api/workspace-hr-dp'

  interface TreeNode {
    value: string
    label: string
    children?: TreeNode[]
  }

  const props = withDefaults(
    defineProps<{
      modelValue?: any
      level?: 'position' | 'person'
      multiple?: boolean
      placeholder?: string
      width?: string
      disabled?: boolean
      allowInput?: boolean
      inputPlaceholder?: string
    }>(),
    {
      modelValue: undefined,
      level: 'person',
      multiple: true,
      placeholder: '请选择部门/职位/人员',
      width: '100%',
      disabled: false,
      allowInput: false,
      inputPlaceholder: '手动输入，多个用逗号分隔'
    }
  )

  interface ResolvedValue {
    departments: string[]
    positions: string[]
    users: string[]
    names: string[]
  }

  const emit = defineEmits<{
    (e: 'update:modelValue', value: any): void
    (e: 'change', value: any): void
    /** 展开后的选中明细：departments / positions / users（user_id 列表）/ names */
    (e: 'resolved', value: ResolvedValue): void
  }>()

  const tree = ref<TreeNode[]>([])
  const inputMode = ref(false)
  const inputText = ref('')

  // 级联 props：level=position 时只显示两级；checkStrictly=false 让勾选上级自动全选下级
  const cascaderProps = computed(() => ({
    multiple: props.multiple,
    checkStrictly: false,
    expandTrigger: 'click' as const
  }))

  const innerValue = computed({
    get: () => props.modelValue,
    set: (val: any) => emit('update:modelValue', val)
  })

  const loadTree = async () => {
    const res = await fetchEmploymentTree()
    let nodes = (res?.data?.tree as TreeNode[]) || []
    if (props.level === 'position') {
      // 职位级：保留部门->职位两级，去掉人员 children
      nodes = nodes.map((dept) => ({
        ...dept,
        children: (dept.children || []).map((pos) => ({ ...pos, children: undefined }))
      }))
    }
    tree.value = nodes
  }

  /** 把 ElCascader 的多选路径值展开为部门/职位/人员集合 */
  const resolveValue = (val: any): ResolvedValue => {
    const departments = new Set<string>()
    const positions = new Set<string>()
    const userLabels = new Map<string, string>()
    if (!val) return { departments: [], positions: [], users: [], names: [] }

    // 多选值形态：[[path...], [path...]]；单选：['部门','职位','人员']
    const paths: string[][] = Array.isArray(val)
      ? Array.isArray(val[0])
        ? (val as string[][])
        : [val as string[]]
      : []

    for (const path of paths) {
      if (!path || !path.length) continue
      const [dept, pos, user] = path
      if (dept) departments.add(dept)
      if (pos) positions.add(pos)
      if (user) {
        const departmentNode = tree.value.find((node) => node.value === dept)
        const positionNode = departmentNode?.children?.find((node) => node.value === pos)
        const userNode = positionNode?.children?.find((node) => node.value === user)
        userLabels.set(user, userNode?.label || user)
      }
    }
    return {
      departments: [...departments],
      positions: [...positions],
      users: [...userLabels.keys()],
      names: [...userLabels.values()]
    }
  }

  const emitResolved = (val: any) => {
    const resolved = resolveValue(val)
    if (props.level === 'position') {
      // 只到职位级时，users 无意义；names 用职位名
      resolved.names = [...resolved.positions]
    }
    emit('resolved', resolved)
  }

  const handleChange = (val: any) => {
    emit('change', val)
    emitResolved(val)
  }

  const handleInputChange = (val: string) => {
    const items = (val || '')
      .split(/[,，]/)
      .map((s) => s.trim())
      .filter(Boolean)
    emit('update:modelValue', items)
    emit('change', items)
    emit('resolved', {
      departments: [],
      positions: [],
      users: items,
      names: items
    })
  }

  const toggleMode = () => {
    inputMode.value = !inputMode.value
    if (inputMode.value && Array.isArray(props.modelValue)) {
      const resolved = resolveValue(props.modelValue)
      inputText.value = (resolved.names.length ? resolved.names : resolved.users).join(',')
    } else {
      handleInputChange(inputText.value)
    }
    emitResolved(props.modelValue)
  }

  watch(
    () => props.modelValue,
    (val) => {
      if (!inputMode.value) emitResolved(val)
    }
  )

  onMounted(loadTree)

  defineExpose({ loadTree, resolveValue })
</script>

<style scoped lang="scss">
  .hr-scope-cascader {
    display: flex;
    align-items: center;
    gap: 4px;
    width: 100%;
  }

  .mode-toggle {
    flex-shrink: 0;
    padding: 0 4px;
  }
</style>
