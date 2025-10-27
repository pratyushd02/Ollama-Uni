const express = require('express');
const multer = require('multer');
const xlsx = require('xlsx');
const cors = require('cors');
const analyze = require('./analyze');

const app = express();
app.use(cors());
app.use(express.json());

const upload = multer({ storage: multer.memoryStorage() });

app.post('/api/upload', upload.single('file'), (req, res) => {
  if (!req.file) return res.status(400).json({ error: 'No file uploaded' });
  let workbook;
  try {
    workbook = xlsx.read(req.file.buffer, { type: 'buffer' });
  } catch (err) {
    return res.status(400).json({ error: 'Failed to parse Excel file', details: err.message });
  }
  const sheetName = workbook.SheetNames[0];
  const worksheet = workbook.Sheets[sheetName];
  const json = xlsx.utils.sheet_to_json(worksheet, { defval: null });
  if (!Array.isArray(json) || json.length === 0)
    return res.json({ meta: { rows: 0, cols: 0 }, table: [], numericCols: [], analyses: {} });
  const cols = Object.keys(json[0]);
  const numericCols = cols.filter(col => {
    const values = json.slice(0, 50).map(r => r[col]);
    let numCount = 0, nonEmpty = 0;
    for (const v of values) {
      if (v === null || v === undefined || v === '') continue;
      nonEmpty++;
      if (!isNaN(Number(v))) numCount++;
    }
    return nonEmpty === 0 ? false : (numCount / nonEmpty) >= 0.6;
  });
  const desc = {};
  for (const c of numericCols) desc[c] = analyze.descriptiveStats(json.map(r => r[c]));
  const missing = {};
  for (const c of cols) missing[c] = analyze.missingCounts(json.map(r => r[c]));
  const hists = {};
  for (const c of numericCols) hists[c] = analyze.histogramBins(json.map(r => r[c]), 10);
  const corr = analyze.correlationMatrix(json, numericCols);
  res.json({
    meta: { rows: json.length, cols: cols.length, columns: cols },
    table: json,
    numericCols,
    analyses: { descriptive: desc, missing, histograms: hists, correlation: corr }
  });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log('Server running on port', PORT));