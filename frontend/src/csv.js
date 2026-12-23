// Tiny CSV helpers (no extra packages).

// Snowflake downloads have UPPERCASE column names. The map expects lowercase ones.
export function lowerCaseHeader(text) {
  const i = text.search(/\r?\n/);
  if (i === -1) return text.toLowerCase();
  return text.slice(0, i).toLowerCase() + text.slice(i);
}

// Parses CSV text into a list of objects keyed by (lowercase) column name. Handles "quoted, values".
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') { cell += '"'; i++; } else { inQuotes = false; }
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(cell); cell = '';
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else {
      cell += ch;
    }
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  const clean = rows.filter((r) => r.length > 1 || (r[0] ?? '').trim() !== '');
  if (!clean.length) return [];
  const header = clean[0].map((h) => h.trim().toLowerCase());
  return clean.slice(1).map((r) => Object.fromEntries(header.map((h, i) => [h, (r[i] ?? '').trim()])));
}
