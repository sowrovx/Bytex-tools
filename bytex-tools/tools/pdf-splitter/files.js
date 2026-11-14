export const LIMITS = Object.freeze({ inputBytes:100*1048576, pages:1000, outputBytes:150*1048576, deadline:120000 });
export const size = bytes => `${(bytes/1048576).toFixed(2)} MiB (${bytes.toLocaleString()} bytes)`;
export function safeName(value, extension, fallback) {
  let clean=String(value).normalize('NFKC').replace(/[\x00-\x1f\x7f<>:"/\\|?*\u202a-\u202e\u2066-\u2069]/g,'-').trim().replace(/^[. ]+|[. ]+$/g,'');
  clean=clean.replace(/(?:\.(?:pdf|zip))+$/ig,'').replace(/^[. ]+|[. ]+$/g,'').slice(0,110);
  if (!clean || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(clean)) clean=fallback;
  return `${clean}.${extension}`;
}
