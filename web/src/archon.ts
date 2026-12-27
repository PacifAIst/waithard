// The Archon: a tall thing made of smoke, with a clock behind its head. (The first one, which old models still have, is made of light.) The rules say where it is, and this draws it.
import * as THREE from "three";
import { model } from "./load";
import { config } from "./rules";
import type { State } from "./state";
import type { Stage } from "./stage";

const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
/** A phone does without the haze around it. */
const small = matchMedia("(pointer: coarse)").matches;
const APPEARS = 2.2, GOES = 1.4, FLOATS = 0.10;

/** Thin where one looks straight at it, bright at the edges, and gone at the hem. */
function light(color: number, much: number, solid: number): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    uniforms: { time: { value: 0 }, seen: { value: 0 }, gone: { value: 0 }, color: { value: new THREE.Color(color) }, much: { value: much }, solid: { value: solid } },
    vertexShader: `uniform float time, gone; varying vec3 n, w, at;
      void main() {
        vec3 p = position; float low = clamp(1.0 - p.y / 1.5, 0.0, 1.0);
        p.x += low * low * 0.07 * sin(time * 1.3 + p.y * 3.1 + p.z * 4.0);
        p.z += low * low * (0.06 * sin(time * 1.05 + p.y * 2.3 + p.x * 5.0) - 0.10);
        p += normal * gone * (0.12 + 0.20 * sin(p.y * 23.0 + p.x * 17.0));
        p.y += gone * gone * 0.6;
        vec4 q = modelMatrix * vec4(p, 1.0);
        at = position; w = normalize(cameraPosition - q.xyz); n = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * viewMatrix * q;
      }`,
    fragmentShader: `uniform float time, seen, gone, much, solid; uniform vec3 color; varying vec3 n, w, at;
      float hash(vec3 p) { return fract(sin(dot(floor(p), vec3(12.99, 78.23, 37.72))) * 43758.55); }
      void main() {
        float edge = pow(1.0 - abs(dot(normalize(n), normalize(w))), 1.8);
        float drift = 0.72 + 0.28 * sin(at.y * 9.0 - time * 1.7 + at.x * 5.0);
        float hem = smoothstep(0.05, 0.75, at.y);
        // It comes, and goes, piece by piece
        float bit = hash(at * 46.0);
        if (bit > seen * 1.02 || bit < gone) discard;
        gl_FragColor = vec4(color * much * (solid + edge) * drift * mix(0.25, 1.0, hem) * (1.0 + 0.7 * gone) * (1.0 - 0.75 * gone * gone), 1.0);
      }`,
  });
}

/** Grey smoke that remembers a body. One sees through it, but not through its own far side: `mask` draws nothing and only keeps that away, and `haze` is what hangs around it. */
function smoke(kind: "mask" | "body" | "haze"): THREE.ShaderMaterial {
  const mask = kind === "mask", haze = kind === "haze";
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: mask, colorWrite: !mask, side: kind === "body" ? THREE.DoubleSide : THREE.FrontSide, depthFunc: THREE.LessEqualDepth,
    uniforms: { time: { value: 0 }, seen: { value: 0 }, gone: { value: 0 } },
    vertexShader: `uniform float time, gone; varying vec3 n, w, at, room; varying vec2 cord;
      void main() {
        vec3 p = position; float low = clamp(1.0 - p.y / 1.1, 0.0, 1.0), t = time;
        // Every cord creeps on its own, and what trails behind it drifts
        ${haze ? "p += normal * (0.022 + 0.020 * sin(t * 0.8 + p.y * 7.0 + uv.y * 11.0));" : ""}
        p += normal * 0.0035 * sin(t * 2.1 + uv.y * 40.0 + p.y * 26.0);
        p.x += low * low * 0.10 * sin(t * 0.9 + p.y * 4.0 + uv.y * 5.0) + 0.012 * sin(t * 0.7 + p.y * 2.2);
        p.z += low * low * (0.09 * sin(t * 0.75 + p.y * 3.1 + uv.y * 7.0) - 0.12);
        float top = smoothstep(2.12, 2.5, p.y); p.x += top * 0.07 * sin(t * 1.7 + p.y * 12.0 + uv.y * 9.0); p.z += top * 0.05 * sin(t * 1.3 + p.y * 9.0);
        p += normal * gone * (0.10 + 0.22 * sin(p.y * 19.0 + uv.y * 31.0)); p.y += gone * gone * (0.5 + 0.5 * uv.y);
        vec4 q = modelMatrix * vec4(p, 1.0);
        at = position; room = q.xyz; cord = uv; w = normalize(cameraPosition - q.xyz); n = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * viewMatrix * q;
      }`,
    fragmentShader: `uniform float time, seen, gone; varying vec3 n, w, at, room; varying vec2 cord;
      float hash(vec3 p) { return fract(sin(dot(p, vec3(12.99, 78.23, 37.72))) * 43758.55); }
      float noise(vec3 p) {
        vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        vec2 o = vec2(0.0, 1.0);
        return mix(mix(mix(hash(i), hash(i + o.yxx), f.x), mix(hash(i + o.xyx), hash(i + o.yyx), f.x), f.y), mix(mix(hash(i + o.xxy), hash(i + o.yxy), f.x), mix(hash(i + o.xyy), hash(i + o.yyy), f.x), f.y), f.z);
      }
      void main() {
        vec3 drift = at * vec3(5.0, 3.2, 5.0) - vec3(0.0, time * 0.42, time * 0.10);
        float cloud = 0.62 * noise(drift) + 0.38 * noise(drift * 2.7 + 7.0);
        // It gathers out of nothing, and comes apart again
        if (cloud > seen * 1.1 || cloud < gone * 1.05 - 0.05) discard;
        ${mask ? "gl_FragColor = vec4(0.0);" : haze ? `float face = max(0.0, dot(normalize(n), normalize(w))), up = distance(room, vec3(0.0, 2.25, 0.0));
        gl_FragColor = vec4(vec3(0.44, 0.45, 0.47) * (0.35 + 1.1 / (0.8 + up * up * 0.5)), 0.085 * face * face * smoothstep(0.30, 0.75, cloud) * smoothstep(0.0, 0.8, at.y) * (1.0 - 0.85 * smoothstep(1.70, 1.95, at.y)) * seen * (1.0 - gone));` : `vec3 m = normalize(n), eye = normalize(w); if (dot(m, eye) < 0.0) m = -m;
        // Fibres, along every cord
        m = normalize(m + 0.75 * (vec3(noise(at * vec3(150.0, 20.0, 150.0)), noise(at * vec3(130.0, 24.0, 130.0) + 31.0), noise(at * vec3(140.0, 18.0, 140.0) + 57.0)) - 0.5));
        vec3 lamp = vec3(0.0, 2.25, 0.0) - room; float far = length(lamp); lamp /= far;
        float lit = pow(0.5 + 0.5 * dot(m, lamp), 1.6) * 1.9 / (0.9 + far * far * 0.45), edge = pow(1.0 - dot(m, eye), 2.2);
        float deep = cord.x * cord.x * (3.0 - 2.0 * cord.x), tooth = step(1.5, cord.y) * step(cord.y, 2.5);
        float grain = 0.80 + 0.32 * noise(at * vec3(120.0, 26.0, 120.0)) + 0.12 * fract(cord.y * 7.3);
        vec3 grey = mix(vec3(0.030, 0.032, 0.036), vec3(0.60, 0.61, 0.63), deep) * grain;
        grey = mix(grey, vec3(0.62, 0.56, 0.44), tooth);
        vec3 c = grey * (lit * vec3(1.0, 0.86, 0.68) + vec3(0.085, 0.098, 0.12)) + vec3(0.42, 0.46, 0.52) * edge * (0.10 + 0.25 * lit) * (0.3 + 0.7 * deep);
        float hem = smoothstep(0.02, 1.05, at.y) * (1.0 - 0.8 * smoothstep(2.25, 2.55, at.y));
        float thick = mix(0.36, 0.86, smoothstep(0.28, 0.66, cloud)) * mix(0.70, 1.0, deep) * mix(1.0, 0.45, edge) * hem;
        gl_FragColor = vec4(c * (1.0 + 1.6 * gone), clamp(max(thick, max(tooth, step(2.5, cord.y)) * 0.93 * hem), 0.0, 0.95) * (1.0 - 0.8 * gone * gone));`}
      }`,
  });
}

export class Ghost {
  private readonly group = new THREE.Group();
  private readonly all: THREE.ShaderMaterial[] = [];
  private readonly hands: THREE.Object3D[] = [];
  private seen = 0;
  private turn = 0;

  private constructor(stage: Stage, scene: THREE.Group, private readonly id: number) {
    let old = true;
    scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && o.name === "body" && (o as THREE.Mesh).geometry.hasAttribute("uv")) old = false; });
    const body = old ? light(0x9fc4ff, 0.42, 0.10) : smoke("body"), mask = smoke("mask"), haze = smoke("haze"), clock = light(0xffb84a, old ? 0.95 : 0.55, old ? 0.35 : 0.22), masks: THREE.Mesh[] = [];
    this.all.push(body, clock, mask, haze);
    scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.material = m.name.startsWith("body") ? body : clock;
      m.frustumCulled = false; m.castShadow = m.receiveShadow = false; m.renderOrder = 4;
      if (!old && m.material === body) masks.push(m);
    });
    for (const m of masks) for (const [what, order] of [[mask, 3], [haze, 5]] as const) {
      if (what === haze && (small || id > 0)) continue;
      const k = new THREE.Mesh(m.geometry, what); k.position.copy(m.position); k.quaternion.copy(m.quaternion); k.scale.copy(m.scale); k.frustumCulled = false; k.renderOrder = order; m.parent!.add(k);
    }
    // They don't sway together
    for (const m of this.all) m.uniforms.time!.value = id * 17;
    for (const name of ["hour", "minute"]) { const o = scene.getObjectByName(name); if (o) this.hands.push(o); }
    this.group.add(scene); this.group.visible = false;
    stage.scene.add(this.group);
  }
  /** As many as can be there at once. All of them share one shape. */
  static async get(stage: Stage): Promise<Ghost[]> {
    const { scene } = await model("archon", 1.7e6);
    const scenes = Array.from({ length: config.archon.troll_archons }, (_, id) => (id ? scene.clone(true) : scene));
    return scenes.map((one, id) => new Ghost(stage, one, id));
  }

  hide(): void { this.seen = 0; this.group.visible = false; }

  update(s: State, seconds: number): void {
    const a = s.archons.find((one) => one[6] === this.id);
    // Whoever lets go of somebody fades. One that was shot bursts
    this.seen = a ? Math.min(1, this.seen + seconds / APPEARS) : Math.max(0, this.seen - seconds / GOES);
    this.group.visible = this.seen > 0;
    if (!this.group.visible) return;
    const gone = a ? Math.min(1, a[4] / (config.archon.dies * 0.8)) : 0;
    for (const m of this.all) { const u = m.uniforms; if (!calm) u.time!.value += seconds; u.seen!.value = this.seen; u.gone!.value = gone; }
    if (!a) return;
    const [x, z, face, age] = a, d = Math.atan2(Math.sin(face - this.turn), Math.cos(face - this.turn));
    this.turn = age < 0.1 ? face : this.turn + d * Math.min(1, seconds * 5);
    this.group.position.set(x, FLOATS + (calm ? 0 : 0.05 * Math.sin(age * 1.4)), z);
    this.group.rotation.y = this.turn;
    // The clock goes faster and faster
    this.hands[0]?.rotation.set(0, 0, -age * (0.12 + age * 0.004)); this.hands[1]?.rotation.set(0, 0, -age * (1.4 + age * 0.05));
  }
}
