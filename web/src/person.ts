// One of the eight people: body, movements, and how they follow what the rules say.
import { type AnimationAction, AnimationMixer, type Group, type Mesh, type MeshStandardMaterial, type Texture } from "three";
import { clips, model } from "./load";
import { config } from "./rules";

/** Their arms hang farther out, so they have movements of their own. */
const HEAVY = ["haruto", "amara"];

/** They were painted for daylight. Under a bulb half a metre away, that would be too much. */
const PALE = 0.50;

export class Figure {
  private readonly mixer: AnimationMixer;
  private readonly acts: Record<"idle" | "walk" | "run", AnimationAction>;
  /** In the order of the rules: point, laugh, come, angry, doze. The last one is what dozing goes on with. */
  private readonly says: AnimationAction[];
  private said = 0;
  private readonly materials: MeshStandardMaterial[] = [];
  private pace = 0;
  private seen = 1;

  private constructor(readonly id: string, readonly scene: Group, all: Awaited<ReturnType<typeof clips>>, readonly size: number) {
    this.mixer = new AnimationMixer(scene);
    const wide = HEAVY.includes(id) ? "_wide" : "";
    const act = (name: string) => {
      const clip = all.find((c) => c.name === name + wide);
      if (!clip) throw new Error(`no movement ${name}${wide}`);
      return this.mixer.clipAction(clip).play();
    };
    this.acts = { idle: act("idle"), walk: act("walk"), run: act("run") };
    this.says = ["point", "laugh", "come", "angry", "doze", "doze_on"].map((e) => act(`emote_${e}`).setEffectiveWeight(0));
    scene.traverse((o) => {
      const m = o as Mesh;
      if (!m.isMesh) return;
      m.castShadow = m.receiveShadow = true;
      m.frustumCulled = false;
      const s = m.material as MeshStandardMaterial;
      if (s.map) s.map.anisotropy = 8;
      if (s.alphaTest) s.alphaToCoverage = true;
      this.materials.push(s);
    });
  }

  static async get(id: string): Promise<Figure> {
    const [g, all] = await Promise.all([model(id), clips()]);
    let size = 1;
    g.scene.traverse((o) => { if (o.name === "rig") size = o.scale.x; });
    return new Figure(id, g.scene, all, size);
  }

  /** The light of the room, for all that the three lamps don't reach. */
  lit(room: Texture, much: number): void { for (const m of this.materials) { m.color.setScalar(PALE); m.envMap = room; m.envMapIntensity = much; m.needsUpdate = true; } }

  /** 1 is solid, 0 is gone. Your own body fades when a wall pushes the camera into it. The shadow stays. */
  fade(seen: number): void {
    if (seen === this.seen) return;
    for (const m of this.materials) {
      if ((seen < 1) !== m.alphaHash) { m.alphaHash = seen < 1; m.needsUpdate = true; }
      m.opacity = seen;
    }
    this.seen = seen;
  }

  show(x: number, z: number, face: number, pace: number, stride: number, seconds: number, emote = 0, since = 0): void {
    this.scene.position.set(x, 0, z);
    this.scene.rotation.y = face;
    this.pace += (pace - this.pace) * Math.min(1, seconds * 14);
    const { walk, run } = config.move, going = Math.min(1, this.pace / (walk * 0.7)), fast = Math.min(1, Math.max(0, (this.pace - walk) / (run - walk)));
    const { idle, walk: w, run: r } = this.acts;
    // Emotes come and go softly, whatever the body did before
    let talk = 0;
    this.says.forEach((a, i) => {
      const first = this.says[4]!.getClip().duration, mine = i === 5 ? emote === 5 && since > first : i + 1 === emote && !(emote === 5 && since > first);
      const now = a.getEffectiveWeight(), next = now + ((mine ? 1 : 0) - now) * Math.min(1, seconds * (i === 5 || emote === 5 ? 16 : 11));
      a.setEffectiveWeight(next < 0.004 ? 0 : next);
      a.timeScale = 0;
      if (mine) a.time = i === 5 ? (since - first) % a.getClip().duration : Math.min(since, a.getClip().duration - 0.001);
      talk += a.getEffectiveWeight();
    });
    this.said = Math.min(1, talk);
    const rest = 1 - this.said;
    idle.setEffectiveWeight((1 - going) * rest);
    w.setEffectiveWeight(going * (1 - fast) * rest);
    r.setEffectiveWeight(going * fast * rest);
    w.time = stride * w.getClip().duration;
    r.time = stride * r.getClip().duration;
    w.timeScale = r.timeScale = 0; // the feet go by the rules, not by the clock
    this.mixer.update(seconds);
  }
}
