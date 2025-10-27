<template>
  <div class="container" style="max-width:1100px;margin:20px auto;font-family:Arial,Helvetica,sans-serif">
    <h1>Excel Analytics Dashboard</h1>
    <UploadCard @uploaded="onUploaded" />
    <div v-if="data">
      <AnalysisButtons :analyses="data.analyses" :numericCols="data.numericCols" @select="onSelect" />
      <ChartPanel :current="current" :analyses="data.analyses" :table="data.table" :columns="data.columns" />
      <div style="margin-top:20px">
        <button @click="downloadPDF" style="padding:8px 14px">Download PDF Report</button>
      </div>
      <ReportView ref="reportRef" :data="data" :current="current" />
    </div>
  </div>
</template>

<script>
import UploadCard from './components/UploadCard.vue'
import AnalysisButtons from './components/AnalysisButtons.vue'
import ChartPanel from './components/ChartPanel.vue'
import ReportView from './components/ReportView.vue'
import html2canvas from 'html2canvas'
import jsPDF from 'jspdf'

export default {
  components: { UploadCard, AnalysisButtons, ChartPanel, ReportView },
  data() {
    return {
      data: null,
      current: { type: null, key: null } // e.g., {type:'hist', key:'colName'}
    }
  },
  methods: {
    onUploaded(payload) {
      this.data = payload
      this.current = { type: 'summary', key: null }
    },
    onSelect(sel) {
      this.current = sel
    },
    async downloadPDF() {
      // Render the hidden ReportView into PDF
      const node = this.$refs.reportRef.$el
      // enlarge width for better rendering
      const canvas = await html2canvas(node, { scale: 2 })
      const imgData = canvas.toDataURL('image/jpeg', 0.95)
      const pdf = new jsPDF('p', 'mm', 'a4')
      const imgProps = pdf.getImageProperties(imgData)
      const pdfWidth = pdf.internal.pageSize.getWidth()
      const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width
      pdf.addImage(imgData, 'JPEG', 0, 0, pdfWidth, pdfHeight)
      pdf.save('report.pdf')
    }
  }
}
</script>
