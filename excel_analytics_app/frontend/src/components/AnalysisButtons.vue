<template>
  <div style="border:1px solid #eee;padding:12px;border-radius:8px;margin-top:10px">
    <h3>Analyses</h3>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button @click="$emit('select',{type:'summary'})">Summary Stats</button>
      <button @click="$emit('select',{type:'missing'})">Missing Values</button>
      <button @click="$emit('select',{type:'correlation'})" :disabled="numericCols.length<2">Correlation</button>
      <div v-for="col in numericCols" :key="col">
        <button @click="$emit('select',{type:'hist', key:col})">Histogram: {{ col }}</button>
        <button @click="$emit('select',{type:'box', key:col})">Box: {{ col }}</button>
      </div>
    </div>
  </div>
</template>

<script>
export default { props: ['analyses','numericCols'] }
</script>
