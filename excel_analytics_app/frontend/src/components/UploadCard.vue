<template>
  <div style="border:1px solid #ddd;padding:16px;border-radius:8px;margin-bottom:16px">
    <h2>Upload Excel file</h2>
    <input type="file" @change="onFile" accept=".xlsx,.xls,.csv" />
    <div style="margin-top:10px">
      <button :disabled="!file" @click="upload" style="padding:8px 12px">Upload & Analyze</button>
    </div>
    <div v-if="status" style="margin-top:8px">{{ status }}</div>
  </div>
</template>

<script>
import axios from 'axios'
export default {
  data() { return { file: null, status: '' } },
  methods: {
    onFile(e) {
      this.file = e.target.files[0]
      this.status = ''
    },
    async upload() {
      if (!this.file) return
      const form = new FormData()
      form.append('file', this.file)
      this.status = 'Uploading...'
      try {
        const resp = await axios.post('http://localhost:3000/api/upload', form, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        this.$emit('uploaded', {
          analyses: resp.data.analyses,
          table: resp.data.table,
          numericCols: resp.data.numericCols,
          columns: resp.data.meta.columns
        })
        this.status = 'Upload complete'
      } catch (err) {
        this.status = 'Upload failed: ' + (err.response?.data?.error || err.message)
      }
    }
  }
}
</script>
