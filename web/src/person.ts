// One of the eight people: body, movements, and how they follow what the rules say.
import { type AnimationAction, AnimationClip, AnimationMixer, type Bone, Color, type Group, type Material, type Mesh, MeshBasicMaterial, type MeshStandardMaterial, type Object3D, Quaternion, type SkinnedMesh, type Texture, Vector3 } from "three";
import { Arms } from "./arms";
import { clips, model } from "./load";
import { config } from "./rules";
import { type Body, ITEMS } from "./state";

/** Their arms hang farther out, so they have movements of their own. */
const HEAVY = ["naoto", "amara"];
/** They were painted for daylight. Under a bulb half a metre away, that would be too much. */
const PALE = 0.50;
/** What the clothes of a twin are dyed with. */
const TWIN = "#7fd6a8";
const UPPER = /^(spine|chest|ribs|neck|head|jaw|eye|lid|brow|shoulder|upper_arm|forearm|hand|fingers|pointer)/;
const EMOTES = ["point", "laugh", "come", "angry", "doze", "more", "doze_on"];
/** Seconds of the jump that belong to the rules. What comes after is only the fall. */
const JUMP = 1.0, FALL = 0.5;
const UP = new Vector3(0, 1, 0), q = new Quaternion(), r = new Quaternion(), v = new Vector3();

export class Figure {
  private readonly mixer: AnimationMixer;
  private readonly all: Record<string, AnimationAction> = {};
  private readonly meshes: Mesh[] = [];
  private readonly materials: MeshStandardMaterial[] = [];
  private readonly neck: Bone;
  private readonly head: Bone;
  /** What someone carries hangs here. */
  readonly hand: Bone;
  /** And the shotgun here, because it needs both hands. */
  readonly arms: Arms;
  private pace = 0;
  private seen = 1;
  private headed = 0;
  private nods = 0;
  private gone = 0;
  private taken = 0;
  private limping = 0;
  private outline: SkinnedMesh[] = [];

  private constructor(readonly id: string, readonly scene: Group, moves: AnimationClip[], readonly size: number) {
    this.mixer = new AnimationMixer(scene);
    const wide = HEAVY.includes(id) ? "_wide" : "";
    const act = (name: string, only?: RegExp) => {
      const clip = moves.find((c) => c.name === name + wide);
      if (!clip) throw new Error(`no movement ${name}${wide}`);
      const mine = only ? new AnimationClip(`${name}_only`, clip.duration, clip.tracks.filter((t) => only.test(t.name))) : clip;
      const a = this.mixer.clipAction(mine).play().setEffectiveWeight(0);
      if (name !== "idle") a.timeScale = 0; // the rules say how far a movement is, not the clock
      this.all[name] = a;
    };
    for (const n of ["idle", "walk", "run", "open", "jump_in", "grab", "hold", "grabbed", "stun", "locker", "stomp"]) act(n);
    for (const n of EMOTES) act(`emote_${n}`);
    for (const n of ["throw", "lay"]) act(n, UPPER);
    const bone = (name: string) => { const b = scene.getObjectByName(name); if (!b) throw new Error(`no bone ${name}`); return b as Bone; };
    this.neck = bone("neck"); this.head = bone("head"); this.hand = bone("hand_R");
    this.arms = new Arms(scene, bone, size, HEAVY.includes(id));
    scene.traverse((o) => {
      const m = o as Mesh;
      if (!m.isMesh) return;
      m.castShadow = m.receiveShadow = true;
      m.frustumCulled = false;
      const s = m.material as MeshStandardMaterial;
      if (s.map) s.map.anisotropy = 8;
      if (s.alphaTest) s.alphaToCoverage = true;
      this.materials.push(s);
      this.meshes.push(m);
    });
  }

  static async get(id: string): Promise<Figure> {
    const [g, all] = await Promise.all([model(id), clips()]);
    let size = 1;
    g.scene.traverse((o) => { if (o.name === "rig") size = o.scale.x; });
    return new Figure(id, g.scene, all, size);
  }

  /** The light of the room, for all that the lamp doesn't reach. A twin wears another colour. */
  lit(room: Texture, much: number, twin = false): void {
    for (const m of this.materials) { m.color.setScalar(PALE); m.envMap = room; m.envMapIntensity = much; m.needsUpdate = true; }
    if (twin) for (const o of this.meshes) if (/^(torso|legs)/.test(o.name) || /^(torso|legs)/.test(o.parent?.name ?? "")) (o.material as MeshStandardMaterial).color.set(TWIN).multiplyScalar(PALE * 1.25);
  }

  /** 1 is solid, 0 is gone. Your own body fades when a wall pushes the camera into it. The shadow stays. */
  fade(seen: number): void {
    if (seen === this.seen) return;
    for (const m of this.materials) {
      if ((seen < 1) !== m.alphaHash) { m.alphaHash = seen < 1; m.needsUpdate = true; }
      m.opacity = seen;
    }
    this.seen = seen;
  }

  /** The line around someone with Smart Masochist, drawn from the body itself, a little larger and from behind. */
  line(color: string | null): void {
    if (color && !this.outline.length) {
      for (const m of this.meshes) {
        const s = m as SkinnedMesh;
        if (!s.isSkinnedMesh || (m.material as Material).alphaTest > 0) continue;
        const thin = new MeshBasicMaterial({ color, side: 1, fog: false, toneMapped: false });
        thin.onBeforeCompile = (shader) => { shader.vertexShader = shader.vertexShader.replace("#include <begin_vertex>", `vec3 transformed = position + normalize(normal) * ${(config.perks.smart_masochist.outline / this.size).toFixed(4)};`); };
        const copy = s.clone() as SkinnedMesh;
        copy.material = thin; copy.castShadow = copy.receiveShadow = false; copy.bind(s.skeleton, s.bindMatrix);
        s.parent!.add(copy);
        this.outline.push(copy);
      }
    }
    for (const m of this.outline) { m.visible = color !== null; if (color) (m.material as MeshBasicMaterial).color = new Color(color); }
  }

  /** Only stands there, for the menu. */
  poses(seconds: number, emote = 0, since = 0): void {
    this.show({ act: "", part: 0, seconds: 0, emote, since, pace: 0, stride: 0, throwing: 0, slot: 0, look: [this.scene.rotation.y, 0] }, this.scene.position.x, this.scene.position.z, this.scene.rotation.y, 0, seconds);
  }

  show(b: Pick<Body, "act" | "part" | "seconds" | "emote" | "since" | "pace" | "stride" | "throwing" | "slot" | "look"> & { limps?: boolean }, x: number, z: number, face: number, stride: number, seconds: number): void {
    this.scene.position.set(x, 0, z);
    this.scene.rotation.y = face;
    this.pace += (b.pace - this.pace) * Math.min(1, seconds * 14);
    const { walk, run } = config.move, going = Math.min(1, this.pace / (walk * 0.7)), fast = Math.min(1, Math.max(0, (this.pace - walk) / (run - walk)));
    this.gone = b.act === "gone" ? this.gone + seconds : 0;
    this.scene.visible = this.gone < FALL;
    // Whoever an Archon has touched rises, and is gone
    if (b.act === "taken") { this.taken = b.part; this.scene.position.y = 1.1 * b.part ** 2; this.fade(Math.max(0, 1 - Math.max(0, b.part - 0.45) / 0.5)); } else if (this.taken) { this.taken = 0; this.fade(1); }

    // One movement for the whole body, and all others make room for it
    let now: string | null = null, at = 0;
    const doze = this.all.emote_doze!.getClip().duration;
    switch (b.act) {
      case "open": now = "open"; at = b.part * 3; break;
      case "jump": now = "jump_in"; at = b.part * JUMP; break;
      case "gone": now = "jump_in"; at = JUMP + this.gone; break;
      case "locker": now = "locker"; at = b.part; break;
      case "grab": now = "grab"; at = b.seconds; break;
      case "stomp": now = "stomp"; at = b.seconds; break;
      case "holds": now = "hold"; at = b.part; break;
      case "caught": now = "grabbed"; at = b.part; break;
      case "taken": now = "stun"; at = b.seconds % 1; break;
      case "stun": case "burnt": now = "stun"; at = b.seconds % 1; break;
      default:
        if (b.emote === 5 && b.since > doze) { now = "emote_doze_on"; at = (b.since - doze) % this.all.emote_doze_on!.getClip().duration; }
        else if (b.emote) { now = `emote_${EMOTES[b.emote - 1]!}`; at = b.since; }
    }
    const quick = b.act ? (b.act === "caught" || b.act === "grab" ? 26 : 16) : b.emote === 5 ? 14 : 10;
    let busy = 0;
    for (const [name, a] of Object.entries(this.all)) {
      if (name === "idle" || name === "walk" || name === "run" || name === "throw" || name === "lay") continue;
      const mine = name === now, old = a.getEffectiveWeight(), next = old + ((mine ? 1 : 0) - old) * Math.min(1, seconds * quick);
      a.setEffectiveWeight(next < 0.004 ? 0 : next);
      if (mine) a.time = Math.min(at, a.getClip().duration - 0.001);
      busy += a.getEffectiveWeight();
    }
    const rest = 1 - Math.min(1, busy), { idle, walk: w, run: ran, throw: thrown, lay } = this.all;
    idle!.setEffectiveWeight((1 - going) * rest);
    w!.setEffectiveWeight(going * (1 - fast) * rest);
    ran!.setEffectiveWeight(going * fast * rest);
    // A limp: one foot stays down for longer, and the body dips when the other one carries it
    this.limping += ((b.limps ? 1 : 0) - this.limping) * Math.min(1, seconds * 5);
    const lame = this.limping * going, uneven = stride + lame * 0.085 * Math.sin(2 * Math.PI * stride);
    w!.time = (uneven % 1) * w!.getClip().duration;
    ran!.time = (uneven % 1) * ran!.getClip().duration;
    const dips = lame * Math.max(0, Math.sin(2 * Math.PI * (stride - 0.5))) ** 1.5;
    if (b.act !== "taken") this.scene.position.y = -0.045 * dips;
    this.scene.rotation.z = -0.075 * dips; this.scene.rotation.order = "YXZ";
    // Throwing takes only the upper body, on top of whatever the legs do
    const t = b.throwing;
    thrown!.setEffectiveWeight(t > 0 ? 14 * Math.min(1, t / 0.05, Math.max(0, (0.42 - t) / 0.1)) : 0);
    thrown!.time = Math.min(t, 0.399);
    lay!.setEffectiveWeight(this.laying > 0 ? 14 * Math.min(1, (0.5 - this.laying) / 0.08, this.laying / 0.12) : 0);
    lay!.time = 0.499 - this.laying;
    this.laying = Math.max(0, this.laying - seconds);
    this.mixer.update(seconds);

    // The head follows the eyes of the player, as far as a neck can turn
    const free = !b.act && !b.emote, far = Math.atan2(Math.sin(b.look[0] - face), Math.cos(b.look[0] - face));
    const want = free ? Math.max(-1.15, Math.min(1.15, Math.abs(far) > 2.5 ? 0 : far)) : 0, nod = free ? Math.max(-0.5, Math.min(0.55, b.look[1] + 0.1)) : 0;
    this.headed += (want - this.headed) * Math.min(1, seconds * 9);
    this.nods += (nod - this.nods) * Math.min(1, seconds * 9);
    if (Math.abs(this.headed) + Math.abs(this.nods) > 0.01) {
      this.turn(this.neck, this.headed * 0.42, this.nods * 0.4, face);
      this.turn(this.head, this.headed * 0.58, this.nods * 0.6, face);
    }
    // It is gone from the slot with the shot, and from the hands only after the kick
    this.gunned = ITEMS[b.slot] === "shotgun" || (this.gunned && b.throwing > 0);
    this.arms.hold(this.gunned, !b.act && !b.emote, b.throwing > 0, seconds);
  }
  private laying = 0;
  private gunned = false;
  /** Bends down once to put something on the floor. */
  lays(): void { this.laying = 0.5; }

  /** Turns a bone around the axes of the room. */
  private turn(b: Bone, yaw: number, nod: number, face: number): void {
    (b.parent as Object3D).updateWorldMatrix(true, false);
    b.parent!.getWorldQuaternion(q);
    r.setFromAxisAngle(UP, yaw).multiply(new Quaternion().setFromAxisAngle(v.set(Math.cos(face), 0, -Math.sin(face)), -nod));
    b.quaternion.premultiply(q.clone().invert().multiply(r).multiply(q));
  }
}
