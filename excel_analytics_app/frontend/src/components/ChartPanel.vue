<template>
  <div style="margin-top:12px;padding:12px;border:1px solid #eee;border-radius:8px">
    <div v-if="current.type === 'summary'">
      <h3>Summary Statistics</h3>
      <table border="1" cellspacing="0" cellpadding="6">
        <thead>
          <tr><th>Column</th><th>count</th><th>mean</th><th>std</th><th>min</th><th>q1</th><th>median</th><th>q3</th><th>max</th></tr>
        </thead>
        <tbody>
          <tr v-for="(v,k) in analyses.descriptive" :key="k">
            <td>{{ k }}</td>
            <td>{{ formatNum(v.count) }}</td>
            <td>{{ formatVal(v.mean) }}</td>
            <td>{{ formatVal(v.std) }}</td>
            <td>{{ formatVal(v.min) }}</td>
            <td>{{ formatVal(v.q1) }}</td>
            <td>{{ formatVal(v.median) }}</td>
            <td>{{ formatVal(v.q3) }}</td>
            <td>{{ formatVal(v.max) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-else-if="current.type === 'missing'">
      <h3>Missing Values Per Column</h3>
      <table border="1" cellspacing="0" cellpadding="6">
        <thead><tr><th>Column</th><th>Missing Count</th></tr></thead>
        <tbody>
          <tr v-for="(v,k) in analyses.missing" :key="k"><td>{{ k }}</td><td>{{ v }}</td></tr>
        </tbody>
      </table>
    </div>

    <div v-else-if="current.type === 'correlation'">
      <h3>Correlation Matrix</h3>
      <div style="overflow:auto">
        <table border="1" cellspacing="0" cellpadding="6">
          <thead>
            <tr><th></th><th v-for="c in analyses.correlation.cols" :key="c">{{ c }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="(row,i) in analyses.correlation.matrix" :key="i">
              <td><strong>{{ analyses.correlation.cols[i] }}</strong></td>
              <td v-for="(val,j) in row" :key="j">{{ formatVal(val) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-else-if="current.type === 'hist'">
      <h3>Histogram - {{ current.key }}</h3>
      <canvas ref="chart" width="600" height="300"></canvas>
    </div>

    <div v-else-if="current.type === 'box'">
      <h3>Box Plot (approximated) - {{ current.key }}</h3>
      <canvas ref="chart" width="600" height="200"></canvas>
    </div>

    <div v-else>
      <p>Select an analysis to view</p>
    </div>
  </div>
</template>

<script>
import { onMounted, ref, watch } from 'vue'
import { Chart, BarController, CategoryScale, LinearScale, BarElement, BoxPlotController, LineController, PointElement, LineElement } from 'chart.js'
Chart.register(BarController, CategoryScale, LinearScale, BarElement, LineController, PointElement, LineElement);

// Note: Chart.js doesn't have an official BoxPlot in core; we'll approximate with a simple line + whisker using dataset
export default {
  props: ['current','analyses','table','columns'],
  setup(props) {
    const chart = ref(null)
    let instance = null

    function formatVal(v) {
      if (v === null || v === undefined) return ''
      return Number.isFinite(v) ? v.toFixed(3) : v
    }

    const renderChart = () => {
      if (!chart.value) return
      // destroy existing
      if (instance) instance.destroy()
      if (props.current.type === 'hist') {
        const hist = props.analyses.histograms[props.current.key]
        const cfg = {
          type: 'bar',
          data: {
            labels: hist.bins,
            datasets: [{ label: props.current.key, data: hist.counts }]
          },
          options: { responsive: true, plugins: { legend: { display: false } } }
        }
        instance = new Chart(chart.value.getContext('2d'), cfg)
      } else if (props.current.type === 'box') {
        const stats = props.analyses.descriptive[props.current.key]
        // simple box summary visualization: use horizontal bar + markers for q1, median, q3
        const min = stats.min, q1 = stats.q1, med = stats.median, q3 = stats.q3, max = stats.max
        const cfg = {
          type: 'bar',
          data: {
            labels: [props.current.key],
            datasets: [
              { label: 'IQR', data: [q3 - q1], backgroundColor: 'rgba(0,0,0,0.1)', barThickness: 40, base: q1 },
              { label: 'median', type: 'line', data: [med], pointRadius: 4, fill: false }
            ]
          },
          options: {
            indexAxis: 'y',
            scales: {
              x: { min: Math.min(min, q1), max: Math.max(max, q3) }
            },
            plugins: { legend: { display: false } }
          }
        }
        instance = new Chart(chart.value.getContext('2d'), cfg)
      }
    }

    watch(() => props.current, () => { setTimeout(renderChart, 50) }, { deep: true })

    onMounted(() => { setTimeout(renderChart, 200) })
    return { chart, formatVal }
  }
}
</script>
