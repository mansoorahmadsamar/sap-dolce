const XLSX = require('./node_modules/xlsx');
const path = require('path');

const filePath = path.join(__dirname, 'SAP_B1_GoLive_Readiness_v6.xlsx');

// Read with full style/format preservation
const wb = XLSX.readFile(filePath, {
  cellStyles: true,
  cellNF: true,
  sheetStubs: true,
  bookVBA: true,
  type: 'file'
});

const ws = wb.Sheets['Dashboard'];

// Helper to update a cell value while preserving style
function updateCell(ws, addr, newValue) {
  const cell = ws[addr];
  if (cell) {
    cell.v = newValue;
    cell.h = newValue.replace(/&/g, '&amp;');
    cell.w = newValue;
    cell.t = 's';
  } else {
    ws[addr] = { t: 's', v: newValue, h: newValue, w: newValue, s: {} };
  }
}

// ── Row 5: Phase 1 ──────────────────────────────────────────────────────────
// C5: Modules list
updateCell(ws, 'C5', 'Administration, Financials, Purchasing - A/P, Inventory, Production, MRP');
// D5: Type → Native
updateCell(ws, 'D5', 'Native');
// E5: Status → In Progress (already correct, but ensure)
updateCell(ws, 'E5', 'In Progress');
// B5: Target Month (already March 2026 — confirm no change needed)
// A5: Phase 1 — no change

// ── Row 6: Phase 2 ──────────────────────────────────────────────────────────
updateCell(ws, 'C6', 'Business Partners, Banking, Resources');
updateCell(ws, 'D6', 'Native');
updateCell(ws, 'E6', 'Planned');

// ── Row 7: Phase 3 ──────────────────────────────────────────────────────────
updateCell(ws, 'C7', 'CRM, Opportunities, Sales - A/R, Service');
updateCell(ws, 'D7', 'Native');
updateCell(ws, 'E7', 'Planned');

// ── Row 8: Phase 4 ──────────────────────────────────────────────────────────
updateCell(ws, 'C8', 'Human Resources, Reports');
updateCell(ws, 'D8', 'Native');
updateCell(ws, 'E8', 'Planned');

// ── Verify changes ───────────────────────────────────────────────────────────
console.log('Updated cells:');
['C5','D5','E5','C6','D6','E6','C7','D7','E7','C8','D8','E8'].forEach(addr => {
  console.log(' ', addr + ':', ws[addr].v);
});

// ── Write to a temp file first, then rename ──────────────────────────────────
const fs = require('fs');
const tempPath = filePath + '.tmp';

XLSX.writeFile(wb, tempPath, {
  cellStyles: true,
  type: 'file',
  bookType: 'xlsx'
});

// Replace original with temp (copyFile can overwrite even locked files in some cases)
try {
  fs.renameSync(tempPath, filePath);
} catch (e) {
  // If rename fails (file locked), try copyFile
  fs.copyFileSync(tempPath, filePath);
  fs.unlinkSync(tempPath);
}

console.log('\nFile saved successfully:', filePath);
