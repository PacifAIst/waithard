// The shack: boards, the lamp, dust, the rain behind the cracks, hatch and lockers.
import * as THREE from "three";
import { model, place } from "./load";
import { config } from "./rules";
import { settings, watch } from "./settings";

const EXPOSURE = 2.9;
/** How hard the wind pushes the lamp. */
const SWINGS = 4.2;
const FIRE = [0.62, 0.115, 0.012] as const;
const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
const between = ([a, b]: [number, number]) => a + Math.random() * (b - a);

export class Stage {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(config.camera.wide, 1, 0.04, 40);
  readonly draw: THREE.WebGLRenderer;
  /** What the room looks like from its middle, for people and iron. */
  room!: THREE.Texture;
  lid!: THREE.Object3D;
  /** The doors of both lockers, and what one sees behind them while they shine. */
  readonly doors: THREE.Object3D[] = [];
  readonly insides: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>[] = [];
  /** Comes out of the open hatch. */
  readonly spirit = new THREE.PointLight(0xd6e8bd, 0, 7, 1.6);
  /** A locker that shines, or a shot. */
  readonly shine = new THREE.PointLight(0xbfe0ff, 0, 9, 1.3);
  /** For faces in the menu. */
  readonly soft = new THREE.PointLight(0xffc690, 0, 8, 1.4);
  /** The lamp over the hatch, with its bulb. */
  private hung: THREE.Object3D[] = [];
  private readonly lamps: { light: THREE.SpotLight; full: number; dark: number; until: number; next: number; glow: THREE.Sprite }[] = [];
  private readonly shell: THREE.MeshStandardMaterial[] = [];
  private bulb!: THREE.MeshStandardMaterial;
  private readonly time = { value: 0 };
  /** The fire of PWF burns, for the one who lit it. */
  lit = false;
  private fire!: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>;
  private brightest = 1;
  /** While this is above zero, the lamp goes wild. */
  wild = 0;
  /** The wind in the shack, which pushes the lamp. */
  wind: [number, number] = [0, 0];
  private readonly swing = new THREE.Group();
  /** How far the lamp hangs to the side, in radians, and how fast that changes. */
  private readonly hangs = { x: 0, z: 0, vx: 0, vz: 0 };
  private readonly rests: [THREE.Vector3, THREE.Vector3][] = [];
  /** In the menu, the lamp is weaker, because somebody stands right in front of it. */
  dim = 1;

  constructor(canvas: HTMLCanvasElement) {
    this.draw = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.draw.shadowMap.enabled = true;
    this.draw.shadowMap.type = THREE.PCFShadowMap;
    this.draw.toneMapping = THREE.ACESFilmicToneMapping;
    watch(() => { this.draw.toneMappingExposure = EXPOSURE * settings.brightness; });
    this.scene.background = new THREE.Color(0x010101);
    this.camera.rotation.order = "YXZ";
    this.scene.add(this.spirit, this.shine, this.soft);
    this.spirit.position.set(0, 0.25, 0);
  }

  async build(): Promise<void> {
    const [cabin, hatch, locker, sign, light] = await Promise.all([model("cabin", 3.6e6), model("hatch", 4.4e5), model("locker", 5.7e5), model("sign", 5e4), new THREE.TextureLoader().loadAsync(place("light.webp"))]);
    light.flipY = false;
    light.colorSpace = THREE.SRGBColorSpace;
    light.channel = 1;
    const spot = (name: string) => { const o = cabin.scene.getObjectByName(name); if (!o) throw new Error(`cabin.glb has no ${name}`); return o; };
    this.brightest = spot("lamp_1").userData.brightest as number;
    cabin.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const s = m.material as THREE.MeshStandardMaterial;
      s.side = THREE.FrontSide;
      if (s.name === "wood" || s.name === "things") {
        s.lightMap = light;
        s.lightMapIntensity = this.brightest;
        s.map!.anisotropy = 8;
        this.shell.push(s);
        m.receiveShadow = true;
        const lamp = o.name.startsWith("hanging") || !!o.parent?.name.startsWith("hanging");
        m.castShadow = lamp || o.name.startsWith("things") || !!o.parent?.name.startsWith("things");
        if (lamp) this.hung.push(m);
      } else if (s.name === "night") m.material = this.night();
      else if (s.name === "bulb") { this.bulb = s; this.hung.push(m); }
    });
    this.scene.add(cabin.scene);
    this.scene.add(hatch.scene);
    this.lid = hatch.scene.getObjectByName("lid")!;
    const slits = leaks();
    for (const [name, turn] of [["locker_spot_1", Math.PI / 2], ["locker_spot_2", -Math.PI / 2]] as const) {
      const l = locker.scene.clone();
      l.position.copy(spot(name).position);
      l.rotation.y = turn;
      this.doors.push(l.getObjectByName("door")!);
      // Light that comes out of the slits and all around the door
      const inside = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.4), new THREE.MeshBasicMaterial({ map: slits, color: 0x000000, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
      inside.position.set(0, 1.01, 0.075); inside.visible = false;
      l.add(inside);
      this.insides.push(inside);
      this.scene.add(l);
    }
    sign.scene.position.set(-1.0, 1.27, -2.985); // north wall, beside the window
    sign.scene.rotation.z = -0.07;
    this.scene.add(sign.scene);
    for (let i = 1; cabin.scene.getObjectByName(`lamp_${i}`); i++) this.lamp(spot(`lamp_${i}`));
    this.hang();
    this.stove(spot("fire").position);
    this.dust();
    this.capture();
    for (const g of [hatch.scene, ...this.scene.children.filter((c) => c !== cabin.scene && c !== this.swing)]) g.traverse((o) => {
      const m = o as THREE.Mesh, s = m.material as THREE.MeshStandardMaterial | undefined;
      if (!m.isMesh || !s?.isMeshStandardMaterial) return;
      m.castShadow = m.receiveShadow = true;
      s.envMap = this.room; s.envMapIntensity = 1.2; s.map!.anisotropy = 8;
    });
  }

  /** Hangs the lamp up at the end of its cable, so that it can swing. */
  private hang(): void {
    const box = new THREE.Box3(), l = this.lamps[0]!;
    for (const m of this.hung) box.expandByObject(m);
    this.swing.position.set(l.light.position.x, box.max.y, l.light.position.z);
    this.scene.add(this.swing);
    this.swing.updateMatrixWorld();
    for (const m of this.hung) this.swing.attach(m);
    for (const o of [l.light, l.light.target, l.glow]) this.rests.push([o.position, o.position.clone().sub(this.swing.position)]);
  }
  private swings(seconds: number): void {
    const h = this.hangs, pull = 11, slows = 0.7;
    if (calm || (!this.wind[0] && !this.wind[1] && Math.abs(h.x) + Math.abs(h.z) + Math.abs(h.vx) + Math.abs(h.vz) < 1e-4)) return;
    for (let left = seconds; left > 0; left -= 1 / 120) {
      const t = Math.min(left, 1 / 120);
      h.vx += (this.wind[0] * SWINGS - pull * h.x - slows * h.vx) * t; h.vz += (this.wind[1] * SWINGS - pull * h.z - slows * h.vz) * t;
      h.x += h.vx * t; h.z += h.vz * t;
    }
    this.swing.rotation.set(-h.z, 0, h.x);
    for (const [at, rest] of this.rests) at.copy(rest).applyEuler(this.swing.rotation).add(this.swing.position);
  }

  private lamp(at: THREE.Object3D): void {
    const d = at.userData as { power: number; angle: number; color: [number, number, number] };
    // Real light would burn out whoever stands right under a bulb. This one is as bright on the floor and gentler near by
    const floor = at.position.y, soft = 1.2;
    const l = new THREE.SpotLight(new THREE.Color(...d.color), (d.power / (4 * Math.PI)) * floor ** (soft - 2), 0, THREE.MathUtils.degToRad(d.angle), 0.3, soft);
    l.position.copy(at.position).y -= 0.01;
    l.target.position.set(l.position.x, 0, l.position.z);
    l.castShadow = true;
    l.shadow.mapSize.set(2048, 2048);
    l.shadow.camera.near = 0.12;
    l.shadow.camera.far = 9;
    l.shadow.bias = -0.0006;
    l.shadow.normalBias = 0.025;
    l.shadow.radius = 2.5;
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: spark(), color: 0xffa050, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.30 }));
    glow.position.copy(l.position);
    glow.scale.setScalar(0.62);
    this.scene.add(l, l.target, glow);
    this.lamps.push({ light: l, full: l.intensity, dark: 1, until: 0, next: between(config.lamps.flickers_every), glow });
  }

  /** The night outside: nearly black, and it rains. */
  private night(): THREE.Material {
    return new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { time: this.time },
      vertexShader: "varying vec3 p; void main() { p = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }",
      fragmentShader: `uniform float time; varying vec3 p;
        float dice(vec2 q) { return fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453); }
        float drops(vec2 u, float wide, float fast) {
          float row = floor(u.x / wide), h = u.y * 0.55 + time * fast * (0.8 + 0.4 * dice(vec2(row, 1.0))) + dice(vec2(row, 7.0)) * 9.0;
          float one = dice(vec2(row, floor(h)));
          return step(0.72, one) * smoothstep(0.0, 0.25, fract(h)) * smoothstep(0.42, 0.25, fract(h)) * smoothstep(0.5, 0.1, abs(fract(u.x / wide) - 0.5));
        }
        void main() {
          vec2 u = vec2(p.x + p.z, p.y);
          float trees = smoothstep(0.02, -0.02, p.y - 1.30 - 0.22 * sin(u.x * 2.3) - 0.12 * sin(u.x * 6.1 + 1.0) - 0.05 * sin(u.x * 17.0));
          vec3 c = mix(vec3(0.020, 0.034, 0.064), vec3(0.045, 0.072, 0.125), smoothstep(0.9, 2.3, p.y));
          c = mix(c, vec3(0.006, 0.010, 0.016), trees);
          c += vec3(0.10, 0.14, 0.20) * (0.55 * drops(u, 0.012, 5.0) + 0.4 * drops(u + 3.3, 0.007, 4.0));
          gl_FragColor = vec4(c * 0.55, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  private stove(at: THREE.Vector3): void {
    this.fire = new THREE.Mesh(new THREE.PlaneGeometry(0.17, 0.12), new THREE.MeshBasicMaterial({ color: new THREE.Color(...FIRE) }));
    this.fire.position.copy(at);
    this.fire.rotation.y = Math.PI;
    this.scene.add(this.fire);
  }

  /** Dust hangs in the light of the lamps and moves very slowly. */
  private dust(): void {
    const many = 420, at = new Float32Array(many * 3), kind = new Float32Array(many);
    for (let i = 0; i < many; i++) { at.set([(Math.random() - 0.5) * 9.6, 0.1 + Math.random() * 2.1, (Math.random() - 0.5) * 5.6], i * 3); kind[i] = Math.random(); }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(at, 3));
    g.setAttribute("kind", new THREE.BufferAttribute(kind, 1));
    const p = new THREE.Points(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { time: this.time, lamps: { value: this.lamps.map((l) => l.light.position) }, high: { value: 1 } },
      vertexShader: `uniform float time; uniform vec3 lamps[${this.lamps.length}]; uniform float high; attribute float kind; varying float bright;
        void main() {
          vec3 p = position; float t = time * (0.05 + 0.06 * kind), k = kind * 40.0;
          p += 0.22 * vec3(sin(t * 1.7 + k), 0.7 * sin(t * 1.1 + k * 2.0), cos(t * 1.3 + k * 3.0));
          bright = 0.0;
          for (int i = 0; i < ${this.lamps.length}; i++) { vec3 d = p - lamps[i]; float r = dot(d, d); bright += step(d.y, 0.0) * smoothstep(0.10, 0.45, -d.y / sqrt(r)) / (0.5 + r); }
          vec4 q = viewMatrix * vec4(p, 1.0);
          gl_Position = projectionMatrix * q;
          gl_PointSize = clamp((0.0045 + 0.005 * kind) * high / -q.z, 0.0, 9.0);
          bright *= smoothstep(0.25, 0.9, -q.z) * (0.35 + 0.65 * kind);
        }`,
      fragmentShader: "varying float bright; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; gl_FragColor = vec4(vec3(1.0, 0.72, 0.44) * bright * 0.34 * smoothstep(1.0, 0.1, r), 1.0); }",
    }));
    p.frustumCulled = false;
    p.onBeforeRender = (d) => { (p.material as THREE.ShaderMaterial).uniforms.high!.value = d.domElement.height; };
    this.scene.add(p);
  }

  private capture(): void {
    const target = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType }), cube = new THREE.CubeCamera(0.1, 20, target);
    cube.position.set(0.6, 1.25, 0.3);
    this.scene.add(cube);
    this.draw.shadowMap.needsUpdate = true;
    cube.update(this.draw, this.scene);
    const p = new THREE.PMREMGenerator(this.draw);
    this.room = p.fromCubemap(target.texture).texture;
    this.scene.remove(cube);
    p.dispose();
    target.dispose();
  }

  size(w: number, h: number, sharp: number): void {
    this.draw.setPixelRatio(sharp);
    this.draw.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  /** Hides the lamp while it hangs between the camera and what the camera looks at, `far` metres away. */
  clear(far: number): void {
    const l = this.lamps[0]!, way = this.camera.getWorldDirection(new THREE.Vector3()), to = l.light.position.clone().sub(this.camera.position);
    const along = THREE.MathUtils.clamp(to.dot(way), 0, Math.max(far, 0.3)), off = to.addScaledVector(way, -along).length();
    const seen = off > 0.42;
    for (const o of this.hung) o.visible = seen;
    l.glow.visible = seen;
  }

  frame(seconds: number): void {
    if (!calm) this.time.value += seconds;
    this.swings(seconds);
    let sum = 0;
    for (const l of this.lamps) {
      l.next -= seconds;
      if (l.next < 0 && !calm) { l.until = between(config.lamps.lasts); l.next = between(config.lamps.flickers_every); }
      let want = 1;
      if (l.until > 0) { l.until -= seconds; want = Math.sin(this.time.value * 17) > 0.2 ? config.lamps.darkest : 0.95; } // at most 3 times per second
      // The hidden one goes down much farther, but never faster than 2.5 times per second: more can make people ill
      if (this.wild > 0) want = calm ? 0.75 : Math.sin(this.wild * 2 * Math.PI * 2.5) > 0 ? 0.06 : 1.25;
      l.dark += (want - l.dark) * Math.min(1, seconds * 22);
      l.light.intensity = l.full * l.dark * this.dim;
      l.glow.material.opacity = 0.30 * l.dark;
      sum += l.dark / this.lamps.length;
    }
    for (const s of this.shell) s.lightMapIntensity = this.brightest * (0.25 + 0.75 * sum);
    this.bulb.emissiveIntensity = 7 * sum;
    const t = this.time.value;
    this.fire.material.color.setRGB(...FIRE).multiplyScalar((this.lit ? 2.2 : 1) * (0.8 + 0.14 * Math.sin(t * 7.3) + 0.10 * Math.sin(t * 13.1 + 1) + 0.06 * Math.sin(t * 23.7)));
    this.fire.scale.setScalar(this.lit ? 1.35 : 1);
    this.draw.render(this.scene, this.camera);
  }
}

/** A locker door as light sees it: the gap around it, and two times five slits. 1.2 by 2.4 metres. */
function leaks(): THREE.Texture {
  const c = document.createElement("canvas"); c.width = 256; c.height = 512;
  const g = c.getContext("2d")!, k = 256 / 1.2, x = (m: number) => 128 + m * k, y = (m: number) => 256 + (1.01 - m) * k;
  const draw = (blur: number, wide: number, bright: number) => {
    g.filter = `blur(${blur}px)`; g.strokeStyle = `rgba(255,255,255,${bright})`; g.lineWidth = wide; g.lineCap = "round";
    g.strokeRect(x(-0.40), y(1.98), 0.80 * k, 1.94 * k);
    for (const mid of [1.66, 0.34]) for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(x(-0.19), y(mid + i * 0.062)); g.lineTo(x(0.19), y(mid + i * 0.062)); g.stroke(); }
  };
  draw(14, 16, 0.55); draw(4, 5, 0.6); draw(0.6, 1.8, 1);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

function spark(): THREE.Texture {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d")!, r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.12, "rgba(255,255,255,.45)"); r.addColorStop(0.4, "rgba(255,255,255,.10)"); r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}
