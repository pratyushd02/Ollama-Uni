<template>
  <div style="display:none; width: 1024px; padding:20px; background:white; color:black" id="report-view">
    <h1>Excel Analytics Report</h1>
    <div v-if="data">
      <p><strong>Rows:</strong> {{ data.table.length }} | <strong>Columns:</strong> {{ data.columns.length }}</p>
      <h2>Summary Statistics</h2>
      <table border="1" cellspacing="0" cellpadding="6" style="width:100%;border-collapse:collapse">
        <thead><tr><th>Column</th><th>count</th><th>mean</th><th>std</th><th>min</th><th>q1</th><th>median</th><th>q3</th><th>max</th></tr></thead>
        <tbody>
          <tr v-for="(v,k) in data.analyses.descriptive" :key="k">
            <td>{{ k }}</td>
            <td>{{ v.count }}</td>
            <td>{{ fmt(v.mean) }}</td>
            <td>{{ fmt(v.std) }}</td>
            <td>{{ fmt(v.min) }}</td>
            <td>{{ fmt(v.q1) }}</td>
            <td>{{ fmt(v.median) }}</td>
            <td>{{ fmt(v.q3) }}</td>
            <td>{{ fmt(v.max) }}</td>
          </tr>
        </tbody>
      </table>

      <h2>Missing Values</h2>
      <table border="1" cellspacing="0" cellpadding="6" style="width:400px">
        <thead><tr><th>Column</th><th>Missing</th></tr></thead>
        <tbody>
          <tr v-for="(v,k) in data.analyses.missing" :key="k"><td>{{ k }}</td><td>{{ v }}</td></tr>
        </tbody>
      </table>

      <h2>Correlation (if available)</h2>
      <div v-if="data.analyses.correlation && data.analyses.correlation.cols">
        <table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse">
          <thead><tr><th></th><th v-for="c in data.analyses.correlation.cols" :key="c">{{ c }}</th></tr></thead>
          <tbody>
            <tr v-for="(row,i) in data.analyses.correlation.matrix" :key="i">
              <td><strong>{{ data.analyses.correlation.cols[i] }}</strong></td>
              <td v-for="(val,j) in row" :key="j">{{ fmt(val) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2>Notes</h2>
      <p>This report contains summary stats/histograms/correlation for numeric columns extracted from the uploaded spreadsheet.</p>
    </div>
  </div>
</template>

<script>
export default {
  props: ['data','current'],
  methods: {
    fmt(v){
      if (v === null || v === undefined) return ''
      return (typeof v === 'number') ? v.toFixed(3) : v
    }
  }
}
</script>
