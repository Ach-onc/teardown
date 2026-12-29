// Draws the chip's face in the background, so the page never freezes.
import { patch } from './chipface.js';
onmessage = async e => { for (const [i, size, x, y, px] of e.data) { const b = await createImageBitmap(patch(size, x, y, px), { imageOrientation: 'flipY' }); postMessage([i, b], [b]); } };
