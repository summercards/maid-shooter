const assert = require('node:assert/strict');
const fs = require('node:fs');
const psdVersion = require('../ag_psd_deps/node_modules/ag-psd/package.json').version;
const { readPsd, initializeCanvas } = require('../ag_psd_deps/node_modules/ag-psd');

initializeCanvas(
  () => { throw new Error('Expected raw PSD raster data without a canvas'); },
  (width, height) => ({
    width,
    height,
    data: new Uint8ClampedArray(width * height * 4),
  }),
);

const [psdPath, manifestPath] = process.argv.slice(2);
const manifestText = fs.readFileSync(manifestPath, 'utf8').replace(/^\uFEFF/, '');
const manifest = JSON.parse(manifestText);
const expected = manifest.layers.toSorted((left, right) => left.order - right.order);
const opened = readPsd(fs.readFileSync(psdPath), {
  useImageData: true,
  skipThumbnail: true,
  throwForMissingFeatures: true,
});

assert.deepEqual([opened.width, opened.height], manifest.canvas);
assert.deepEqual(opened.children.map(layer => layer.name), expected.map(layer => layer.id));
opened.children.forEach((layer, index) => {
  assert.deepEqual([layer.left, layer.top, layer.right, layer.bottom], expected[index].bbox);
  const { width, height, data } = layer.imageData;
  assert.equal(data.length, width * height * 4);
  assert(data.some((value, sampleIndex) => sampleIndex % 4 === 3 && value > 0));
});

console.log(JSON.stringify({
  reader: 'ag-psd',
  version: psdVersion,
  correct_layer_names_and_rectangles: opened.children.length,
  all_rgba_arrays_decoded: true,
}));
