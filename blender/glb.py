"""Makes a GLB file smaller without anybody seeing it: directions, weights and places in the picture don't need 32 bits."""
import io, json, struct, pathlib, sys
import numpy as np
from PIL import Image

KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def read(file):
    raw = pathlib.Path(file).read_bytes()
    n = struct.unpack("<I", raw[12:16])[0]
    return json.loads(raw[20:20 + n]), raw[28 + n:]

def array(j, blob, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    k, w = np.dtype(KIND[a["componentType"]]), WIDE[a["type"]]
    at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = v.get("byteStride", 0)
    if step and step != k.itemsize * w:
        return np.ndarray((a["count"], w), k, blob, at, (step, k.itemsize)).copy()
    return np.frombuffer(blob, k, a["count"] * w, at).reshape(-1, w)

def small(file):
    j, blob = read(file)
    new, views = bytearray(), []
    def view(data, **more):
        while len(new) % 4: new.append(0)
        views.append(dict(buffer=0, byteOffset=len(new), byteLength=len(data), **more))
        new.extend(data)
        return len(views) - 1
    use = {}
    for m in j.get("meshes", []):
        for p in m["primitives"]:
            for name, i in p["attributes"].items(): use[i] = name
            use[p["indices"]] = "indices"
    for i, a in enumerate(j["accessors"]):
        v, name = array(j, blob, i), use.get(i, "")
        if name == "NORMAL": v, a["componentType"], a["normalized"], step = np.c_[np.round(v * 127), np.zeros(len(v))].astype("i1"), 5120, True, 4
        elif name.startswith("TEXCOORD") and v.min() >= 0 and v.max() <= 1: v, a["componentType"], a["normalized"], step = np.round(v * 65535).astype("<u2"), 5123, True, 4
        elif name.startswith("JOINTS"): v, a["componentType"], step = v.astype("u1"), 5121, 4
        elif name.startswith("WEIGHTS"):
            w = np.round(v / v.sum(1, keepdims=True) * 255).astype(int)
            w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1)                # they always sum up to one
            v, a["componentType"], a["normalized"], step = w.astype("u1"), 5121, True, 4
        else: step = 0
        a.pop("byteOffset", None)
        more = {}
        if name: more["target"] = 34963 if name == "indices" else 34962
        if name and name != "indices": more["byteStride"] = step or v.itemsize * v.shape[1]
        a["bufferView"] = view(v.tobytes(), **more)
    for i, im in enumerate(j.get("images", [])):
        o = j["bufferViews"][im["bufferView"]]
        data = blob[o.get("byteOffset", 0):o.get("byteOffset", 0) + o["byteLength"]]
        if im["mimeType"] != "image/webp":                                    # the exporter mixes shine and shade into a PNG
            out = io.BytesIO()
            Image.open(io.BytesIO(data)).convert("RGB").save(out, "WEBP", quality=80, method=5)
            data, im["mimeType"] = out.getvalue(), "image/webp"
            for t in j["textures"]:
                if t.get("source") == i:
                    del t["source"]
                    t["extensions"] = {"EXT_texture_webp": {"source": i}}
            for k in ("extensionsUsed", "extensionsRequired"): j[k] = sorted(set(j.get(k, [])) | {"EXT_texture_webp"})
        im["bufferView"] = view(data)
    while len(new) % 4: new.append(0)
    j["bufferViews"], j["buffers"] = views, [dict(byteLength=len(new))]
    for m in j.get("materials", []): m["doubleSided"] = True                       # where an armpit folds, one sees cloth and not a hole
    for a in j.get("animations", []):                                          # bones only turn, and only the hips move: so every person keeps their own size and face
        a["channels"] = [c for c in a["channels"] if c["target"]["path"] == "rotation" or (c["target"]["path"] == "translation" and j["nodes"][c["target"]["node"]]["name"] == "hips")]
    if use:
        for k in ("extensionsUsed", "extensionsRequired"): j[k] = sorted(set(j.get(k, [])) | {"KHR_mesh_quantization"})
    text = json.dumps(j, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    pathlib.Path(file).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(new)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(new), b"BIN\0") + new)

if __name__ == "__main__":
    for f in sys.argv[1:]: small(f)
