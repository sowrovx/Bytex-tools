/* Pure, atomic page-expression parsing; output is always source-document order. */
export function parseSelection(expression, count) {
  const input = expression.trim();
  if (!input) throw new Error('Enter page numbers or ranges, for example 1-3, 5.');
  const selected = new Set();
  for (const raw of input.split(',')) {
    const term = raw.trim(), match = /^(\d+)(?:\s*[-–]\s*(\d+))?$/.exec(term);
    if (!match) throw new Error(`“${term || '(empty entry)'}” is not a page number or range. Use whole numbers, commas and hyphens.`);
    const start = Number(match[1]), end = Number(match[2] || match[1]);
    if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 1 || end < 1) throw new Error('Page numbers must be whole numbers starting at 1.');
    if (start > count || end > count) throw new Error(`This document has ${count} pages. Page ${Math.max(start, end)} does not exist.`);
    if (start > end) throw new Error(`Range ${start}-${end} is reversed. Put the smaller page number first.`);
    for (let page = start; page <= end; page++) selected.add(page);
  }
  return [...selected].sort((a,b) => a-b);
}
export function formatSelection(pages) {
  const sorted = [...pages].sort((a,b)=>a-b), ranges = [];
  for (let i=0;i<sorted.length;i++) {
    const start=sorted[i];let end=start;
    while (sorted[i+1]===end+1) end=sorted[++i];
    ranges.push(start===end?String(start):`${start}-${end}`);
  }
  return ranges.join(', ');
}
