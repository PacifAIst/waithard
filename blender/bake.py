"""From shapes to light meshes with pictures: thins the nets, unfolds them, and paints colour, bumps, shine and dark corners."""
import heapq
import bpy, bmesh, numpy as np
from clay import *

def _object(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata((v * [1, -1, 1] * .01).tolist(), [], f[:, ::-1].tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def corners(ob):
    v = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3) * [100, -100, 100]

def _only(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

def thin(piece, keep=None, others=()):
    """A mesh of `piece` with about `piece.tris` triangles. `keep` says where to spend more of them."""
    v, f = net(piece.shape, *piece.box, piece.h)
    hidden = np.zeros(len(v), bool)                                           # what lies deep inside something else
    for o in others:
        inside = o.shape([v[:, i].astype(float) for i in range(3)]) < -2.2
        low, high = np.array(o.box)
        hidden |= inside & ((v > low) & (v < high) if not o.mirror else (np.abs(v * [1, 0, 0]) + v * [0, 1, 1] > low) & (np.abs(v * [1, 0, 0]) + v * [0, 1, 1] < high)).all(1)
    f = f[~hidden[f].all(1)]
    used, f = np.unique(f, return_inverse=True)
    v, f = v[used], f.reshape(-1, 4)
    ob = _object("piece", v, f)
    _only(ob)
    m = ob.modifiers.new("thin", "DECIMATE")
    m.ratio = min(1, piece.tris / (len(f) * 2))
    if keep is not None:
        g = ob.vertex_groups.new(name="keep")
        k = np.round(keep([v[:, i] for i in range(3)]), 1)
        for value in np.unique(k): g.add(np.flatnonzero(k == value).tolist(), float(value), "REPLACE")
        m.vertex_group, m.vertex_group_factor = "keep", 2.0
        m.invert_vertex_group = True
    bpy.ops.object.modifier_apply(modifier="thin")
    ob.vertex_groups.clear()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    v = corners(ob)
    p = [v[:, i] for i in range(3)]                                          # back onto the true surface
    for _ in range(2):
        d, n = piece.shape(p), slope(piece.shape, p, .05)
        p = [p[i] - np.clip(d, -.15, .15) * n[i] for i in range(3)]
    ob.data.vertices.foreach_set("co", (np.stack(p, 1) * [1, -1, 1] * .01).ravel())
    return ob

def normals_from(ob, piece):
    """Soft directions from the shape itself, so that a light mesh is shaded like the full one."""
    v = corners(ob)
    n = np.stack(slope(piece.shape, [v[:, i] for i in range(3)], .12), 1)
    return n * [1, -1, 1]

def _seam(ob, start, end, cost):
    """Marks the shortest way over the edges from one place to another as the cut."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    v = corners(ob)
    a, b = (int(np.linalg.norm(v - np.array(p), axis=1).argmin()) for p in (start, end))
    far, back, todo = {a: 0.0}, {}, [(0.0, a)]
    while todo:
        d, i = heapq.heappop(todo)
        if i == b: break
        if d > far[i]: continue
        for e in bm.verts[i].link_edges:
            j = e.other_vert(bm.verts[i]).index
            n = d + np.linalg.norm(v[i] - v[j]) * (1 + cost(v[j]))
            if n < far.get(j, 1e9):
                far[j], back[j] = n, (i, e)
                heapq.heappush(todo, (n, j))
    while b != a:
        b, e = back[b]
        e.seam = True
    bm.to_mesh(ob.data)
    bm.free()

def _one_sheet(ob):
    """A head in one piece, cut only at the back, where the hair hides it."""
    v = corners(ob)
    top, low = v[:, 2].max(), v[:, 2].min()
    y = v[np.abs(v[:, 0]) < 2]
    crown = y[y[:, 2] > top - 1.2][:, 1].mean() + 1.5
    nape = y[y[:, 2] < low + 1.0][:, 1].min()
    _seam(ob, (0, crown, top), (0, nape, low), lambda p: 3 * abs(p[0]) + 5 * max(0, p[1] - crown))
    _only(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=False, margin=0)
    bpy.ops.uv.minimize_stretch(blend=.35, iterations=200)
    bpy.ops.object.mode_set(mode="OBJECT")
    i, uv = np.empty(len(ob.data.loops), "i"), np.empty(len(ob.data.loops) * 2)       # the face gets more of the picture than neck and scalp
    ob.data.loops.foreach_get("vertex_index", i)
    ob.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    v = v[i] - v[v[:, 1].argmax()]
    middle = uv[np.linalg.norm(v, axis=1) < 3].mean(0)
    d = uv - middle
    r = np.linalg.norm(d, axis=1, keepdims=True)
    t = r / r.max()
    ob.data.uv_layers[0].data.foreach_set("uv", (middle + d * 2.1 / (1 + 1.1 * t)).ravel())

def _disc(ob):
    """An eyeball, seen from the front. Its back is never seen and goes."""
    v = corners(ob)
    y0 = (v[:, 1].min() + v[:, 1].max()) / 2 - .1
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(v[:, 1] < y0)], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    v = corners(ob)
    i = np.empty(len(ob.data.loops), "i")
    ob.data.loops.foreach_get("vertex_index", i)
    ob.data.uv_layers[0].data.foreach_set("uv", (v[i][:, [0, 2]] * .01).ravel())

def unfold(obs, pieces, big=None):
    """One picture for all pieces. Each gets the space that its surface needs."""
    for ob in obs:
        ob.data.uv_layers.new(name="uv")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs: ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.002, area_weight=.4, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for ob, piece in zip(obs, pieces):
        if getattr(piece, "sheet", None): {"one": _one_sheet, "disc": _disc}[piece.sheet](ob)
    for ob in obs: ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for ob, piece in zip(obs, pieces):
        k = getattr(piece, "scale", 1.0)
        if k != 1:
            u = np.empty(len(ob.data.loops) * 2)
            ob.data.uv_layers[0].data.foreach_get("uv", u)
            ob.data.uv_layers[0].data.foreach_set("uv", u * k)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=.0035, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")

def _texels(ob, size):
    """For each point of the picture: which triangle, and where in it."""
    me = ob.data
    n = len(me.loops)
    uv, vi = np.empty(n * 2), np.empty(n, "i")
    me.uv_layers[0].data.foreach_get("uv", uv)
    me.loops.foreach_get("vertex_index", vi)
    t = uv.reshape(-1, 3, 2) * size - .5
    ids, tri, bary = [], [], []
    low, high = np.floor(t.min(1)).astype(int), np.ceil(t.max(1)).astype(int)
    for i in range(len(t)):
        (x0, y0), (x1, y1) = np.maximum(low[i], 0), np.minimum(high[i], size - 1)
        a, b, c = t[i]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        X, Y = X.ravel(), Y.ravel()
        w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / area
        w0 = 1 - w1 - w2
        soft = .6 * np.array([np.linalg.norm(b - c), np.linalg.norm(c - a), np.linalg.norm(a - b)]) / abs(area)     # a little over the edge
        k = (w0 > -soft[0]) & (w1 > -soft[1]) & (w2 > -soft[2])
        ids.append((Y * size + X)[k]); tri.append(np.full(k.sum(), i)); bary.append(np.stack([w0, w1, w2], 1)[k])
    ids, tri, bary = np.concatenate(ids), np.concatenate(tri), np.concatenate(bary)
    _, first = np.unique(ids, return_index=True)
    bary = np.clip(bary[first], 0, 1)
    return ids[first], tri[first], bary / bary.sum(1, keepdims=True), vi.reshape(-1, 3)

def paint(ob, piece, size, color, bump, shine):
    """Fills the three pictures where this piece lies in them."""
    me = ob.data
    me.calc_tangents(uvmap="uv")
    n = len(me.loops)
    N, T, sign = np.empty(n * 3), np.empty(n * 3), np.empty(n)
    me.loops.foreach_get("normal", N); me.loops.foreach_get("tangent", T); me.loops.foreach_get("bitangent_sign", sign)
    N, T, sign = N.reshape(-1, 3, 3) * [1, -1, 1], T.reshape(-1, 3, 3) * [1, -1, 1], sign.reshape(-1, 3)
    ids, tri, w, vi = _texels(ob, size)
    v = corners(ob)
    colour, relief = piece.look
    for part in np.array_split(np.arange(len(ids)), max(1, len(ids) // 150000)):
        t, k = tri[part], w[part][:, :, None]
        p = (v[vi[t]] * k).sum(1).astype("f")
        p = [p[:, i] for i in range(3)]
        for _ in range(2):
            d, g = piece.shape(p), slope(piece.shape, p, .03)
            p = [(p[i] - np.clip(d, -.4, .4) * g[i]).astype("f") for i in range(3)]
        g = np.stack(slope(piece.shape, p, .02), 1)
        e = .025
        up = np.stack([relief([p[j] + e * (i == j) for j in range(3)]) - relief([p[j] - e * (i == j) for j in range(3)]) for i in range(3)], 1) / (2 * e)
        up = up - g * (up * g).sum(1, keepdims=True)
        g = g - np.clip(up, -1.5, 1.5)
        g /= np.linalg.norm(g, axis=1, keepdims=True)
        nn, tt = (N[t] * k).sum(1), (T[t] * k).sum(1)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        bb = np.cross(nn, tt) * -np.where(sign[t][:, :1] > 0, 1, -1)              # mirrored axes turn the cross product around
        local = np.stack([(g * tt).sum(1), (g * bb).sum(1), np.maximum((g * nn).sum(1), .05)], 1)
        local /= np.linalg.norm(local, axis=1, keepdims=True)
        c, r = colour(p)
        at = ids[part]
        lost = ~np.isfinite(local).all(1)                                     # where the surface has no direction, it looks straight out
        local[lost] = (0, 0, 1)
        good = np.isfinite(c).all(1) & np.isfinite(r)
        if not good.all(): c, r = np.where(good[:, None], c, c[good].mean(0)), np.where(good, r, .8)
        color[at], bump[at], shine[at] = np.clip(c, 0, 1), local, np.clip(r, .04, 1)
    return ids

def dark_corners(targets, size, samples=24):
    """How much of the sky each point sees. All meshes of the person are there to cast shade."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, False
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.light_settings.distance = .22
    out = []
    for ob in targets:
        im = bpy.data.images.new("ao", size, size, float_buffer=True)
        mat = bpy.data.materials.new("ao")
        mat.use_nodes = True
        t = mat.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = im
        mat.node_tree.nodes.active = t
        old = list(ob.data.materials)
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        _only(ob)
        bpy.ops.object.bake(type="AO", margin=8, use_clear=True)
        a = np.empty(size * size * 4, "f")
        im.pixels.foreach_get(a)
        ob.data.materials.clear()
        for m in old: ob.data.materials.append(m)
        a = a.reshape(size, size, 4)[..., 0]
        for _ in range(3): a = (a * 2 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 6
        out.append(a)
    return out

def bleed(pic, seen):
    """Fills the gaps with the colours around them, from coarse to fine, so that no edge shows from far away."""
    total, count = [pic * seen[..., None]], [seen[..., None].astype("f")]
    while total[-1].shape[0] > 1:
        t, c = total[-1], count[-1]
        four = lambda a: a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]
        t, c = four(t), four(c)
        total.append(t / np.maximum(c, 1e-9) * np.minimum(c, 1)); count.append(np.minimum(c, 1))
    full = total[-1] / np.maximum(count[-1], 1e-9)
    for t, c in zip(total[-2::-1], count[-2::-1]):
        full = np.repeat(np.repeat(full, 2, 0), 2, 1)
        full = t + full * (1 - c)
    return full.astype("f")

def screen(c): return np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055)
