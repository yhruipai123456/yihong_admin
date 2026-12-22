<!-- 导入 Excel 文件 -->
<template>
  <div class="excel-uploader">
    <ElUpload
      :auto-upload="false"
      accept=".xlsx, .xls"
      :show-file-list="false"
      @change="handleFileChange"
    >
      <ElButton type="primary" v-ripple>
        <slot>导入 Excel</slot>
      </ElButton>
    </ElUpload>
  </div>
</template>

<script setup lang="ts">
  import * as XLSX from 'xlsx'
  import type { UploadFile } from 'element-plus'

  defineOptions({ name: 'ArtExcelImport' })

  type ExcelWorkbook = ReturnType<typeof XLSX.read>

  const props = withDefaults(
    defineProps<{
      rawWorkbook?: boolean
    }>(),
    {
      rawWorkbook: false
    }
  )

  // Excel 导入工具函数
  async function readWorkbook(file: File): Promise<ExcelWorkbook> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader()

      reader.onload = (e) => {
        try {
          const data = e.target?.result
          const workbook = XLSX.read(data, { type: 'array', cellDates: true })
          resolve(workbook)
        } catch (error) {
          reject(error)
        }
      }

      reader.onerror = (error) => reject(error)
      reader.readAsArrayBuffer(file)
    })
  }

  // 定义 emits
  const emit = defineEmits<{
    'import-success': [data: Array<Record<string, unknown>>]
    'workbook-success': [payload: { workbook: ExcelWorkbook; fileName: string }]
    'import-error': [error: Error]
  }>()

  // 处理文件导入
  const handleFileChange = async (uploadFile: UploadFile) => {
    try {
      if (!uploadFile.raw) return
      const workbook = await readWorkbook(uploadFile.raw)
      if (props.rawWorkbook) {
        emit('workbook-success', {
          workbook,
          fileName: uploadFile.name || uploadFile.raw.name
        })
      } else {
        const firstSheetName = workbook.SheetNames[0]
        const results = XLSX.utils.sheet_to_json(workbook.Sheets[firstSheetName])
        emit('import-success', results as Array<Record<string, unknown>>)
      }
    } catch (error) {
      emit('import-error', error as Error)
    }
  }
</script>

<style scoped>
  .excel-uploader {
    display: inline-block;
  }
</style>
