// The Archon: a tall thing made of light, with a clock behind its head. The rules say where it is, and this draws it.
import * as THREE from "three";
import { model } from "./load";
import { config } from "./rules";
import type { State } from "./state";
import type { Stage } from "./stage";

const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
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

export class Ghost {
  private readonly group = new THREE.Group();
  private readonly all: THREE.ShaderMaterial[] = [];
  private readonly hands: THREE.Object3D[] = [];
  private seen = 0;
  private turn = 0;

  private constructor(stage: Stage, scene: THREE.Group) {
    const body = light(0x9fc4ff, 0.42, 0.10), clock = light(0xffb84a, 0.95, 0.35);
    this.all.push(body, clock);
    scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.material = m.name.startsWith("body") ? body : clock;
      m.frustumCulled = false; m.castShadow = m.receiveShadow = false; m.renderOrder = 3;
    });
    for (const name of ["hour", "minute"]) { const o = scene.getObjectByName(name); if (o) this.hands.push(o); }
    this.group.add(scene); this.group.visible = false;
    stage.scene.add(this.group);
  }
  static async get(stage: Stage): Promise<Ghost> { return new Ghost(stage, (await model("archon", 2.7e5)).scene); }

  hide(): void { this.seen = 0; this.group.visible = false; }

  update(s: State, seconds: number): void {
    const a = s.archon;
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
