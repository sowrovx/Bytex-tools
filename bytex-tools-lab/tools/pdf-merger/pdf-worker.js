'use strict';
importScripts('vendor/pdf-lib-1.17.1.min.js', 'pdf-processing.js');
self.onmessage = async ({ data }) => {
  try {
    if (data.type === 'inspect') self.postMessage({ type: 'done', result: await ByteXPDF.inspect(data.file) });
    else if (data.type === 'merge') {
      const result = await ByteXPDF.merge(data.files, message => self.postMessage({ type: 'progress', message }));
      self.postMessage({ type: 'done', result }, [result.bytes.buffer]);
    }
  } catch (error) { self.postMessage({ type: 'error', message: error.message || 'PDF processing failed. Try exporting a fresh PDF.' }); }
};
