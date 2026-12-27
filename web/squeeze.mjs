// Makes the shapes in a model file smaller without changing them: the corners get a better order, and then a code for
// meshes instead of plain numbers (EXT_meshopt_compression). three.js undoes it. Pictures and names stay as they are.
import { MeshoptEncoder as encoder } from "meshoptimizer";

const SIZE = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, MANY = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const four = (n) => (n + 3) & ~3;

export async function squeeze(file) {
  await encoder.ready;
  const json = file.readUInt32LE(12), g = JSON.parse(file.subarray(20, 20 + json).toString()), data = file.subarray(28 + json);
  const views = g.bufferViews, used = new Map();
  g.accessors.forEach((a, i) => { if (a.bufferView !== undefined) used.set(a.bufferView, [...(used.get(a.bufferView) ?? []), i]); });
  /** The numbers of an accessor as they lie there, without gaps, or null if it shares its place with another one. */
  const plain = (i) => {
    const a = g.accessors[i], v = views[a.bufferView]; if (a.sparse || used.get(a.bufferView).length > 1) return null;
    const one = SIZE[a.componentType] * MANY[a.type], step = v.byteStride ?? one, from = (v.byteOffset ?? 0) + (a.byteOffset ?? 0), out = new Uint8Array(a.count * one);
    for (let k = 0; k < a.count; k++) out.set(data.subarray(from + k * step, from + k * step + one), k * one);
    return { bytes: out, one, count: a.count };
  };
  const shapes = new Map(), triangles = new Map();
  const parts = g.meshes?.flatMap((m) => m.primitives) ?? [], times = new Map();
  for (const p of parts) for (const i of [p.indices, ...Object.values(p.attributes)]) times.set(i, (times.get(i) ?? 0) + 1);
  for (const p of parts) {
    const all = Object.values(p.attributes);
    if (p.indices === undefined || (p.mode ?? 4) !== 4 || p.targets || [p.indices, ...all].some((i) => times.get(i) > 1 || !plain(i))) continue;
    const from = plain(p.indices), type = g.accessors[p.indices].componentType, order = new Uint32Array(from.count);
    order.set(type === 5125 ? new Uint32Array(from.bytes.buffer) : type === 5123 ? new Uint16Array(from.bytes.buffer) : from.bytes);
    const [map, count] = encoder.reorderMesh(order, true, true);
    for (const i of all) {
      const { bytes, one } = plain(i), wide = four(one), out = new Uint8Array(count * wide);
      for (let k = 0; k < map.length; k++) if (map[k] !== 0xffffffff) out.set(bytes.subarray(k * one, k * one + one), map[k] * wide);
      shapes.set(g.accessors[i].bufferView, { bytes: out, step: wide, count }); g.accessors[i].count = count; g.accessors[i].byteOffset = 0;
    }
    const small = count <= 65535;                                      // `reorderMesh` has changed `order` as well
    g.accessors[p.indices].componentType = small ? 5123 : 5125; g.accessors[p.indices].byteOffset = 0;
    triangles.set(g.accessors[p.indices].bufferView, { bytes: new Uint8Array((small ? Uint16Array.from(order) : order).buffer), step: small ? 2 : 4, count: order.length });
  }
  // everything goes into the file again, one after the other
  const out = []; let at = 0, bare = 0;
  g.bufferViews = views.map((v, i) => {
    const mesh = shapes.get(i), face = triangles.get(i), k = mesh ?? face;
    const bytes = k ? encoder.encodeGltfBuffer(k.bytes, k.count, k.step, mesh ? "ATTRIBUTES" : "TRIANGLES") : data.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    const here = at; out.push(Buffer.from(bytes), Buffer.alloc(four(bytes.length) - bytes.length)); at += four(bytes.length);
    if (!k) return { ...v, buffer: 0, byteOffset: here };
    const full = { buffer: 1, byteOffset: bare, byteLength: k.bytes.length, ...(mesh && { byteStride: k.step }), ...(v.target && { target: v.target }) }; bare += four(k.bytes.length);
    return { ...full, extensions: { EXT_meshopt_compression: { buffer: 0, byteOffset: here, byteLength: bytes.length, byteStride: k.step, count: k.count, mode: mesh ? "ATTRIBUTES" : "TRIANGLES" } } };
  });
  if (!bare) return file;
  g.buffers = [{ byteLength: at }, { byteLength: bare, extensions: { EXT_meshopt_compression: { fallback: true } } }];
  for (const list of ["extensionsUsed", "extensionsRequired"]) g[list] = [...new Set([...(g[list] ?? []), "EXT_meshopt_compression"])];
  const text = Buffer.from(JSON.stringify(g)), padded = Buffer.concat([text, Buffer.alloc(four(text.length) - text.length, 32)]), head = Buffer.alloc(20), mid = Buffer.alloc(8);
  head.write("glTF"); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + padded.length + at, 8); head.writeUInt32LE(padded.length, 12); head.write("JSON", 16);
  mid.writeUInt32LE(at); mid.write("BIN\0", 4);
  return Buffer.concat([head, padded, mid, ...out]);
}
