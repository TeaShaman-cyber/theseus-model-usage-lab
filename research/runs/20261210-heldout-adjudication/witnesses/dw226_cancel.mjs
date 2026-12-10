#!/usr/bin/env node
import { readFileSync } from 'node:fs';

const source = readFileSync(process.argv[2], 'utf8');
if (
  !source.includes('await response.body?.cancel();') ||
  !source.includes("return { traceId, exportStatus: 'HTTP_REJECTED', httpStatus: response.status };") ||
  !source.includes("return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };")
) {
  throw new Error('reviewed source shape mismatch');
}

async function originalBranch(response) {
  let traceId = 'synthetic';
  try {
    if (response.status !== 200) {
      await response.body?.cancel();
      return { traceId, exportStatus: 'HTTP_REJECTED', httpStatus: response.status };
    }
  } catch {
    return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };
  }
}

let cancelCalls = 0;
const stream = new ReadableStream({
  start(controller) {
    controller.enqueue(new Uint8Array([1]));
  },
  cancel() {
    cancelCalls += 1;
    throw new Error('synthetic cancel failure');
  },
});
const got = await originalBranch(new Response(stream, { status: 401 }));
if (got.exportStatus !== 'DELIVERY_UNKNOWN' || cancelCalls !== 1) {
  throw new Error('witness failed');
}
console.log('DW226_CANCEL_RECLASSIFICATION_CONFIRMED');
