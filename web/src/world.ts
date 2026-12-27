// What the rules put into the shack: items on the floor and in the air, sweeps, the lid, the doors, and what flies up when something hits.
import * as THREE from "three";
import { Ghost } from "./archon";
import { model } from "./load";
import type { Figure } from "./person";
import { config } from "./rules";
import type { Stage } from "./stage";
import { ITEMS, type News, type State } from "./state";

const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
const any = () => Math.random() * 2 - 1;
const soft = (t: number) => { const k = Math.min(1, Math.max(0, t)); return k * k * (3 - 2 * k); };
/** How big an item looks on the floor, how high it floats, and how it lies in the hand: along the hand, out of the palm, and turned. */
const LIE: Record<string, { up: number; hand: [number, number, number]; turn: [number, number, number] }> = {
  snowball: { up: 0.14, hand: [0, 0.095, 0.045], turn: [0, 0, 0] }, basketball: { up: 0.20, hand: [0, 0.10, 0.115], turn: [0, 0, 0] },
  sweep: { up: 0.10, hand: [0, 0.13, 0.03], turn: [1.4, 0, 0] }, hatch_point: { up: 0.24, hand: [0, 0.1, 0], turn: [0, 0, 0] }, shotgun: { up: 0.22, hand: [0, 0, 0], turn: [0, 0, 0] },
};
const MOST = 320;

export class World {
  private readonly items: Record<string, THREE.Object3D> = {};
  private readonly lying: { o: THREE.Object3D; ring: THREE.Mesh; kind: number; x: number; z: number }[] = [];
  private readonly flying: { o: THREE.Object3D; kind: number }[] = [];
  private readonly laid: { o: THREE.Object3D; lamp: THREE.Sprite }[] = [];
  private readonly fallen: { o: THREE.Object3D; speed: THREE.Vector3; left: number }[] = [];
  private readonly carried: (THREE.Object3D | null)[] = [null, null];
  private readonly holds = [0, 0];
  private readonly spot: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>;
  private readonly spotted: THREE.Object3D;
  private readonly beam: THREE.Mesh<THREE.CylinderGeometry, THREE.ShaderMaterial>;
  private readonly zs: { s: THREE.Sprite; age: number }[] = [];
  private readonly bits: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly dust = { at: new Float32Array(MOST * 3), look: new Float32Array(MOST * 4), size: new Float32Array(MOST), speed: new Float32Array(MOST * 3), life: new Float32Array(MOST * 2), falls: new Float32Array(MOST), next: 0 };
  private readonly glow: THREE.Texture;
  private time = 0;
  private flash = 0;
  private open = 0;

  private constructor(private readonly stage: Stage, all: THREE.Group, private readonly ghosts: Ghost[]) {
    for (const name of ITEMS) {
      if (!name) continue;
      const o = all.getObjectByName(name);
      if (!o) throw new Error(`items.glb has no ${name}`);
      o.traverse((m) => { const s = (m as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (s) { m.castShadow = m.receiveShadow = true; s.envMap = stage.room; s.envMapIntensity = 2.2; } });
      this.items[name] = o;
    }
    this.glow = dot();
    this.spot = new THREE.Mesh(new THREE.RingGeometry(config.sweep.trigger - 0.025, config.sweep.trigger, 56), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
    this.spot.rotation.x = -Math.PI / 2; this.spot.visible = false;
    this.spotted = this.items.sweep!.clone();
    this.spotted.traverse((m) => { const n = m as THREE.Mesh; if (n.isMesh) { const s = (n.material as THREE.MeshStandardMaterial).clone(); s.transparent = true; s.opacity = 0.45; s.depthWrite = false; n.material = s; n.castShadow = false; } });
    this.spotted.visible = false;
    // The light that stands over the open hatch
    this.beam = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.44, 1.9, 4, 1, true, Math.PI / 4), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 }, much: { value: 0 } },
      vertexShader: "varying vec2 u; varying vec3 n; varying vec3 w; void main() { u = uv; vec4 p = modelMatrix * vec4(position, 1.0); w = normalize(cameraPosition - p.xyz); n = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * p; }",
      fragmentShader: `uniform float time, much; varying vec2 u; varying vec3 n; varying vec3 w;
        void main() {
          float up = 1.0 - u.y, a = u.x * 25.13;
          float rays = 0.62 + 0.20 * sin(a * 2.0 + time * 0.55) + 0.18 * sin(a * 5.0 - time * 0.38 + 1.0);
          float k = pow(max(0.0, u.y < 0.02 ? 0.0 : 1.0 - u.y), 1.7) * rays * pow(abs(dot(n, w)), 0.7);
          gl_FragColor = vec4(vec3(0.62, 0.72, 0.42) * k * much, 1.0);
        }`,
    }));
    this.beam.position.y = 0.95 + 0.02; this.beam.visible = false;
    this.bits = this.points();
    stage.scene.add(this.spot, this.spotted, this.beam, this.bits);
    const z = letter();
    for (let i = 0; i < 4; i++) {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: z, transparent: true, depthWrite: false, opacity: 0, color: 0xe9e4c8 }));
      s.visible = false; stage.scene.add(s); this.zs.push({ s, age: -i * 0.9 });
    }
  }
  static async get(stage: Stage): Promise<World> { const [items, ghosts] = await Promise.all([model("items", 4.4e5), Ghost.get(stage)]); return new World(stage, items.scene, ghosts); }

  /** Puts everything away. */
  clear(figures: (Figure | null)[]): void {
    for (const l of [...this.lying.splice(0), ...this.laid.splice(0), ...this.flying.splice(0), ...this.fallen.splice(0)]) this.drop(l.o);
    this.carried.forEach((o, i) => { o?.removeFromParent(); this.carried[i] = null; this.holds[i] = 0; });
    for (const f of figures) f?.line(null);
    this.spot.visible = this.spotted.visible = this.beam.visible = false;
    for (const z of this.zs) z.s.visible = false;
    this.open = this.flash = 0;
    for (const g of this.ghosts) g.hide();
    this.stage.spirit.intensity = this.stage.shine.intensity = 0;
    this.stage.lid.rotation.x = 0;
    this.stage.doors.forEach((d, i) => { d.rotation.y = 0; this.stage.insides[i]!.visible = false; });
  }
  private drop(o: THREE.Object3D): void { o.removeFromParent(); }
  private new(kind: number): THREE.Object3D { const o = new THREE.Group(); o.add(this.items[ITEMS[kind]!]!.clone()); this.stage.scene.add(o); return o; }

  /** `me` sees it. `blend` is how far the picture is between two ticks. */
  update(s: State, seconds: number, figures: (Figure | null)[], early: boolean): void {
    this.time += seconds;
    const t = this.time;
    // ---- the hatch
    this.stage.lid.rotation.x = -s.hatch.lid * THREE.MathUtils.degToRad(110);
    this.open += ((s.hatch.lid > 0.2 ? s.hatch.lid : 0) - this.open) * Math.min(1, seconds * 6);
    const breath = 0.86 + 0.14 * Math.sin(t * 1.7) * (calm ? 0 : 1);
    this.stage.spirit.intensity = 2.3 * this.open * breath;
    this.beam.visible = this.open > 0.02;
    this.beam.material.uniforms.time!.value = t;
    this.beam.material.uniforms.much!.value = 0.30 * this.open * breath;
    for (const z of this.zs) {
      z.age += seconds;
      if (z.age > 3.4) z.age = this.open > 0.5 ? 0 : -1;
      const k = z.age / 3.4;
      z.s.visible = z.age > 0 && this.beam.visible;
      if (!z.s.visible) continue;
      z.s.position.set(0.16 * Math.sin(t * 0.9 + k * 5) + 0.20 * k, 0.05 + 1.75 * k, -0.05);
      z.s.scale.setScalar(0.09 + 0.17 * k);
      z.s.material.rotation = -0.22 + 0.2 * Math.sin(k * 6);
      z.s.material.opacity = 0.8 * this.open * Math.sin(Math.PI * Math.min(1, k * 1.05)) ** 0.8;
    }
    // ---- the lockers
    let bright = 0;
    s.lockers.forEach(([door, shines, soon], i) => {
      this.stage.doors[i]!.rotation.y = -door * 1.75;
      const on = shines || (early && soon), inside = this.stage.insides[i]!;
      if (on) {
        const flicker = calm ? 0.8 : 0.72 + 0.28 * Math.sin(t * 9) * Math.sin(t * 3.7 + 1);
        const shut = (1 - door) ** 2 * flicker; // through an open door, it comes as one wide beam
        inside.material.color.setRGB(0.70 * shut, 0.88 * shut, shut);
        if (this.flash <= 0) { this.stage.shine.position.set((i ? 1 : -1) * (4.05 + 0.6 * door), 1.0 + 0.2 * door, 0); this.stage.shine.color.set(0xbfe0ff); }
        bright = Math.max(bright, (3.2 + 6 * door) * flicker);
      }
      inside.visible = on;
    });
    this.flash = Math.max(0, this.flash - seconds * 9);
    this.stage.shine.intensity = Math.max(bright, this.flash * 60);
    // ---- on the floor
    while (this.lying.length > s.lying.length) { const l = this.lying.pop()!; this.drop(l.o); this.drop(l.ring); }
    s.lying.forEach(([kind, x, z, age, left, fx, fz], i) => {
      let l = this.lying[i];
      if (!l || l.kind !== kind || l.x !== x || l.z !== z) {
        if (l) { this.drop(l.o); this.drop(l.ring); }
        const ring = new THREE.Mesh(new THREE.CircleGeometry(0.42, 40), new THREE.MeshBasicMaterial({ map: this.glow, color: kind === 4 ? 0xffc24b : 0xffb566, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 }));
        ring.rotation.x = -Math.PI / 2;
        this.stage.scene.add(ring);
        l = this.lying[i] = { o: this.new(kind), ring, kind, x, z };
      }
      const grown = age < 0.5 ? 1 + 2.7 * (age / 0.5 - 1) ** 3 + 1.7 * (age / 0.5 - 1) ** 2 : 1, going = left >= 0 && left < 0.4 ? left / 0.4 : 1;
      l.o.position.set(x, LIE[ITEMS[kind]!]!.up + (calm ? 0 : 0.025 * Math.sin(t * 2.2 + x)), z);
      l.o.rotation.y = t * 1.1;
      l.o.scale.setScalar(Math.max(0.001, grown * going));
      l.ring.position.set(x, 0.012, z);
      let glows = soft(age * 2);
      // A ball that nobody caught comes back from the wall, in smaller and smaller leaps
      const rolls = config.items.rolls, far = Math.hypot(x - fx, z - fz);
      if (far > 0.05 && age < rolls + 0.4) {
        const k = Math.min(1, age / rolls), out = 1 - (1 - k) ** 2, hop = Math.abs(Math.cos(k * 2.5 * Math.PI)) * (1 - k) ** 1.4;
        l.o.position.set(fx + (x - fx) * out, 0.12 + 1.0 * hop + (LIE.basketball!.up - 0.12) * soft((age - rolls) / 0.4), fz + (z - fz) * out);
        l.o.rotation.set((z - fz) * out * 6, 0, -(x - fx) * out * 6);
        l.o.scale.setScalar(1);
        glows = soft((age - rolls) / 0.4);
      } else l.o.rotation.x = l.o.rotation.z = 0;
      (l.ring.material as THREE.MeshBasicMaterial).opacity = 0.34 * glows * going * (0.85 + 0.15 * Math.sin(t * 3));
    });
    // ---- in the air
    while (this.flying.length > s.flying.length) this.drop(this.flying.pop()!.o);
    s.flying.forEach(([kind, x, y, z], i) => {
      let f = this.flying[i];
      if (!f || f.kind !== kind) { if (f) this.drop(f.o); f = this.flying[i] = { o: kind === 5 ? this.salt() : this.new(kind), kind }; }
      f.o.position.set(x, y, z);
      f.o.rotation.x += seconds * 9; f.o.rotation.z += seconds * 4;
      if (kind === 1 && Math.random() < 0.5) this.puff([x, y, z], 1, 0.15, [0.85, 0.9, 1], 0.012, 0.4, 2);
    });
    // ---- sweeps
    while (this.laid.length > s.sweeps.length) this.drop(this.laid.pop()!.o);
    s.sweeps.forEach(([x, z, , ready], i) => {
      let l = this.laid[i];
      if (!l) {
        const o = this.new(3), lamp = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.glow, color: 0xffa02c, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
        lamp.position.y = 0.115; o.add(lamp);
        l = this.laid[i] = { o, lamp };
      }
      l.o.position.set(x, 0, z);
      l.o.rotation.y = x * 7 + z * 3;
      const on = ready ? Math.max(0, Math.sin(t * 2 * Math.PI * 0.9)) ** 3 : 1;
      l.lamp.scale.setScalar(0.07 + 0.16 * on); l.lamp.material.opacity = 0.25 + 0.75 * on;
    });
    // ---- a ball that has missed bounces on for a moment
    for (let i = this.fallen.length - 1; i >= 0; i--) {
      const f = this.fallen[i]!;
      f.left -= seconds; f.speed.y -= 9.8 * seconds;
      f.o.position.addScaledVector(f.speed, seconds);
      if (f.o.position.y < 0.12) { f.o.position.y = 0.12; f.speed.y = Math.abs(f.speed.y) * 0.62; f.speed.x *= 0.8; f.speed.z *= 0.8; }
      for (const [k, half] of [["x", 4.85], ["z", 2.85]] as const) if (Math.abs(f.o.position[k]) > half) { f.o.position[k] = Math.sign(f.o.position[k]) * half; f.speed[k] *= -0.6; }
      f.o.rotation.x += f.speed.z * seconds * 8; f.o.rotation.z -= f.speed.x * seconds * 8;
      f.o.scale.setScalar(Math.max(0.001, Math.min(1, f.left / 0.3)));
      if (f.left <= 0) { this.drop(f.o); this.fallen.splice(i, 1); }
    }
    // ---- in the hand
    s.bodies.forEach((b, i) => {
      const kind = b.throwing > 0 && b.slot === 0 && ITEMS[this.holds[i]!] === "shotgun" ? this.holds[i]! : b.throwing > 0.15 && b.slot === 0 ? 0 : b.slot;
      if (kind === this.holds[i] || !figures[i]) return;
      this.carried[i]?.removeFromParent();
      this.carried[i] = null; this.holds[i] = kind;
      if (!kind) return;
      const name = ITEMS[kind]!, o = this.items[name]!.clone(), how = LIE[name]!;
      o.position.set(...how.hand); o.rotation.set(...how.turn);
      if (name === "sweep") o.scale.setScalar(0.8);
      if (name === "shotgun") { o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); figures[i]!.arms.gun.add(o); } else figures[i]!.hand.add(o);
      this.carried[i] = o;
    });
    // ---- where a sweep would lie
    this.spot.visible = this.spotted.visible = !!s.spot;
    if (s.spot) {
      const [x, z, why] = s.spot;
      this.spot.position.set(x, 0.015, z);
      this.spot.material.color.set(why ? 0xc4562a : 0x9ad4b4);
      this.spotted.position.set(x, 0, z);
      this.spotted.visible = why === 0;
    }
    // ---- the wind carries dust through the shack
    for (const g of this.ghosts) g.update(s, seconds);
    // It leaves smoke behind
    for (const [x, z, face, , dies] of s.archons) if (!dies && Math.random() < 0.25) this.puff([x + any() * 0.3 - 0.25 * Math.sin(face), 0.1 + Math.random() * 1.1, z + any() * 0.3 - 0.25 * Math.cos(face)], 1, 0.10, [0.40, 0.40, 0.41], 0.035, 2.2, -0.12);
    this.stage.wind = s.wind;
    if (s.wind[0] || s.wind[1]) for (let i = 0; i < 8; i++) this.puff([any() * 4.6, 0.1 + Math.random() * 1.9, any() * 2.7], 1, 0.3, [0.75, 0.62, 0.45], 0.016, 0.55, 0, [s.wind[0] * 9, 0.1, s.wind[1] * 9]);
    this.move(seconds);
  }

  /** What one sees of something that has just happened. */
  news([what, who, x, z, n]: News, s: State): void {
    const body = who < 2 ? s.bodies[who]! : null;
    if (what === "Hit" && body) {
      const at: [number, number, number] = [body.at[0], 1.25, body.at[1]];
      if (n === 1) this.puff(at, 46, 1.9, [0.86, 0.92, 1], 0.028, 0.8, 5);
      else if (n === 2) { this.puff(at, 14, 1.0, [0.7, 0.5, 0.3], 0.02, 0.5, 3); this.bounce(x, z, 1.2); }
      else this.puff(at, 40, 2.4, [0.95, 0.95, 0.9], 0.012, 0.6, 6);
    } else if (what === "HitsWall") {
      if (n === 1) this.puff([x, 1.1, z], 30, 1.3, [0.86, 0.92, 1], 0.024, 0.7, 5);
      else if (n !== 2) this.puff([x, 1.2, z], 26, 1.6, [0.95, 0.95, 0.9], 0.012, 0.5, 6);
    } else if (what === "SweepGoes") { this.puff([x, 0.12, z], 44, 2.3, [1, 0.62, 0.2], 0.018, 0.6, 5); this.puff([x, 0.2, z], 18, 0.8, [0.4, 0.36, 0.32], 0.07, 1.1, -0.3); this.flash = 0.35; this.stage.shine.position.set(x, 0.4, z); this.stage.shine.color.set(0xffb060); }
    else if ((what === "Shot" || what === "ShotgunBursts") && body) {
      const f = body.look[0], sx = body.at[0] + 0.6 * Math.sin(f), sz = body.at[1] + 0.6 * Math.cos(f);
      this.flash = 1; this.stage.shine.position.set(sx, 1.35, sz); this.stage.shine.color.set(0xffc070);
      this.puff([sx, 1.35, sz], 40, what === "Shot" ? 2.6 : 3.4, [1, 0.8, 0.5], 0.02, 0.45, 2); this.puff([sx, 1.35, sz], 26, 0.7, [0.5, 0.48, 0.45], 0.09, 1.4, -0.4);
    } else if (what === "HatchSlams") this.puff([0, 0.08, 0], 34, 1.1, [0.55, 0.45, 0.34], 0.024, 0.9, 1.2);
    else if (what === "ArchonDies" || what === "ArchonGoes") { this.puff([x, 1.2, z], 70, what === "ArchonDies" ? 2.4 : 0.8, [0.62, 0.63, 0.66], 0.05, 1.8, -0.6); this.flash = what === "ArchonDies" ? 0.8 : 0; this.stage.shine.position.set(x, 1.4, z); this.stage.shine.color.set(0xbcd4ff); }
    else if (what === "ArchonTakes" && body) this.puff([x, 1.1, z], 60, 0.9, [0.5, 0.51, 0.54], 0.05, 1.8, -0.7);
    else if (what === "ItemTaken" || what === "ItemThere") this.puff([x, 0.25, z], 16, 0.7, [1, 0.76, 0.3], 0.014, 0.7, -0.5);
  }

  private bounce(x: number, z: number, y: number): void {
    const o = this.new(2);
    o.position.set(x * 0.98, y, z * 0.98);
    this.fallen.push({ o, speed: new THREE.Vector3(-Math.sign(x) * (0.5 + Math.random()), 0.8, any() * 0.8), left: 2.6 });
  }
  private salt(): THREE.Object3D {
    const o = new THREE.Group(), s = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.glow, color: 0xfff0d0, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    s.scale.setScalar(0.3); o.add(s); this.stage.scene.add(o); return o;
  }

  // ---- small things that fly around for a moment
  puff(at: [number, number, number], many: number, fast: number, color: [number, number, number], size: number, life: number, falls: number, along: [number, number, number] = [0, 0.35 * fast, 0]): void {
    const d = this.dust;
    for (let i = 0; i < many; i++) {
      const k = d.next; d.next = (d.next + 1) % MOST;
      const up = any(), a = Math.random() * 2 * Math.PI, r = Math.sqrt(1 - up * up), v = fast * (0.35 + 0.65 * Math.random());
      d.at.set(at, k * 3);
      d.speed.set([along[0] + r * Math.cos(a) * v, along[1] + up * v, along[2] + r * Math.sin(a) * v], k * 3);
      const b = 0.75 + 0.35 * Math.random();
      d.look.set([color[0] * b, color[1] * b, color[2] * b, 1], k * 4);
      d.size[k] = size * (0.6 + 0.8 * Math.random());
      const l = life * (0.6 + 0.6 * Math.random()); d.life[k * 2] = l; d.life[k * 2 + 1] = l;
      d.falls[k] = falls;
    }
  }
  private move(seconds: number): void {
    const d = this.dust;
    for (let k = 0; k < MOST; k++) {
      const left = d.life[k * 2]!;
      if (left <= 0) { d.look[k * 4 + 3] = 0; continue; }
      d.life[k * 2] = left - seconds;
      d.speed[k * 3 + 1]! -= d.falls[k]! * seconds;
      const slow = Math.exp(-seconds * 1.6);
      for (let i = 0; i < 3; i++) { d.speed[k * 3 + i]! *= slow; d.at[k * 3 + i]! += d.speed[k * 3 + i]! * seconds; }
      if (d.at[k * 3 + 1]! < 0.01 && d.falls[k]! > 0) { d.at[k * 3 + 1] = 0.01; d.speed[k * 3] = d.speed[k * 3 + 2] = 0; }
      d.look[k * 4 + 3] = Math.max(0, Math.min(1, (left / d.life[k * 2 + 1]!) * 1.8));
    }
    for (const n of ["position", "look", "size"]) this.bits.geometry.getAttribute(n).needsUpdate = true;
  }
  private points(): THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial> {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(this.dust.at, 3));
    g.setAttribute("look", new THREE.BufferAttribute(this.dust.look, 4));
    g.setAttribute("size", new THREE.BufferAttribute(this.dust.size, 1));
    const p = new THREE.Points(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { high: { value: 1 } },
      vertexShader: "uniform float high; attribute vec4 look; attribute float size; varying vec4 c; void main() { c = look; vec4 q = viewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * q; gl_PointSize = c.a > 0.0 ? clamp(size * high * 1.6 / -q.z, 1.0, 120.0) : 0.0; }",
      fragmentShader: "varying vec4 c; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; float a = c.a * smoothstep(1.0, 0.25, r); if (a < 0.01) discard; gl_FragColor = vec4(c.rgb * 0.55, a); }",
    }));
    p.frustumCulled = false;
    p.onBeforeRender = (d) => { p.material.uniforms.high!.value = d.domElement.height; };
    return p;
  }
}

function dot(): THREE.Texture {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d")!, r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.35, "rgba(255,255,255,.42)"); r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}
/** A Z like the three of the logo. */
function letter(): THREE.Texture {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d")!;
  g.fillStyle = "#fff"; g.font = "110px 'Wait Hard Sign', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("Z", 64, 70);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
