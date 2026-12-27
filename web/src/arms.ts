// Both hands on the shotgun. The movements know nothing about it, so the arms are laid around it after them: the gun
// has its place in front of the body, and the hands go where one holds it. With the hands full, it hangs on the back.
import { type Bone, Group, Matrix4, type Object3D, Quaternion, Vector3 } from "three";

type Arm = { upper: Bone; fore: Bone; hand: Bone; fingers: Bone; pointer: Bone; long: [number, number] };
const V = () => new Vector3();
const a = V(), b = V(), c = V(), d = V(), e = V(), n = V(), q = new Quaternion(), r = new Quaternion(), m = new Matrix4();
/** Where the hands are on the gun, from its middle, along the barrels and up. */
const GRIP = [-0.185, -0.03] as const, FORE = [0.075, -0.038] as const;

export class Arms {
  /** The shotgun hangs here. Its barrels point along x. */
  readonly gun = new Group();
  private readonly arms: [left: Arm, right: Arm];
  private held = 0;
  private aimed = 0;

  constructor(private readonly scene: Group, bone: (name: string) => Bone, private readonly size: number, private readonly wide: boolean) {
    const arm = (s: string): Arm => ({ upper: bone(`upper_arm_${s}`), fore: bone(`forearm_${s}`), hand: bone(`hand_${s}`), fingers: bone(`fingers_${s}`), pointer: bone(`pointer_${s}`), long: [0, 0] });
    this.arms = [arm("L"), arm("R")];
    scene.add(this.gun);
  }

  /** After every movement. `free` says whether the hands have nothing else to do. */
  hold(armed: boolean, free: boolean, aims: boolean, seconds: number): void {
    if (!armed) { this.held = 0; return; }
    this.held += ((free ? 1 : 0) - this.held) * Math.min(1, seconds * 12);
    this.aimed += ((aims ? 1 : 0) - this.aimed) * Math.min(1, seconds * 22);
    const { scene, gun, size: k, arms: [left, right] } = this, w = this.held, up = this.aimed, far = this.wide ? 1 : 0;
    scene.updateWorldMatrix(true, true);
    // Between the shoulders, seen from the body: x to its left, y up, z ahead
    const mid = scene.worldToLocal(left.upper.getWorldPosition(a).add(right.upper.getWorldPosition(b)).multiplyScalar(0.5));
    if (w < 0.5) {                                              // on the back, the muzzles over the left shoulder
      const x = d.set(0.62, 0.78, -0.05).normalize(), z = e.set(0, 0, -1), y = n.crossVectors(z, x).normalize();
      gun.quaternion.setFromRotationMatrix(m.makeBasis(x, y, z.crossVectors(x, y)));
      gun.position.set(mid.x, mid.y - 0.16 * k, mid.z - (0.185 + 0.05 * far) * k);
    } else {
      const mix = (from: number, to: number) => from + (to - from) * up;
      const x = d.set(mix(0.52, 0.05), mix(0.30, 0.02), mix(0.80, 1)).normalize(), y = n.set(0, 1, 0).addScaledVector(x, -x.y).normalize(), z = e.crossVectors(x, y);
      gun.quaternion.setFromRotationMatrix(m.makeBasis(x, y, z));
      // The right hand first, and the gun around it
      gun.position.set(mid.x - mix(0.17 + 0.05 * far, 0.12) * k, mid.y - mix(0.33, 0.07) * k, mid.z + mix(0.225 + 0.07 * far, 0.25) * k).addScaledVector(x, -GRIP[0]).addScaledVector(y, -GRIP[1]);
    }
    gun.updateWorldMatrix(true, false);
    if (w < 0.02) return;
    const s = scene.getWorldQuaternion(new Quaternion()), gunX = V().set(1, 0, 0).applyQuaternion(gun.getWorldQuaternion(r)), gunY = V().set(0, 1, 0).applyQuaternion(r), gunZ = V().crossVectors(gunX, gunY);
    const full = Math.max(0, w * 2 - 1);
    // Right: the palm lies against the outside of the grip. Left: it carries the barrels from below
    const along = gunX.clone().multiplyScalar(0.86).addScaledVector(gunY, -0.50).normalize(), palm = gunZ.clone().multiplyScalar(-1);
    this.reach(right, gun.localToWorld(V().set(GRIP[0], GRIP[1], 0)), along, palm, V().set(-0.75, -0.65, -0.35).applyQuaternion(s), full);
    const across = gunX.clone().multiplyScalar(0.62).addScaledVector(gunZ, 0.78).normalize();
    this.reach(left, gun.localToWorld(V().set(FORE[0], FORE[1], 0)), across, gunY.clone(), V().set(0.55, -0.85, 0).applyQuaternion(s), full);
  }

  /** Bends one arm so that the middle of its hand comes to `to`, and turns the hand. */
  private reach(arm: Arm, to: Vector3, along: Vector3, palm: Vector3, elbow: Vector3, w: number): void {
    const { upper, fore, hand } = arm, k = this.size, was = [upper, fore, hand, arm.fingers, arm.pointer].map((o) => o.quaternion.clone());
    const wrist = to.clone().addScaledVector(along, -0.085 * k).addScaledVector(palm, -0.030 * k);
    const S = upper.getWorldPosition(V()), E = fore.getWorldPosition(V()), H = hand.getWorldPosition(V()), one = S.distanceTo(E), two = E.distanceTo(H);
    const line = wrist.clone().sub(S), far = Math.min(line.length(), (one + two) * 0.998); line.normalize();
    const cos = Math.min(1, Math.max(-1, (one * one + far * far - two * two) / (2 * one * far)));
    const out = elbow.clone().addScaledVector(line, -elbow.dot(line)).normalize();
    const bent = S.clone().addScaledVector(line, one * cos).addScaledVector(out, one * Math.sqrt(1 - cos * cos));
    this.point(upper, fore, bent.sub(S).normalize());
    this.point(fore, hand, S.addScaledVector(line, far).sub(fore.getWorldPosition(V())).normalize());
    // The hand: y runs along it, and z comes out of the palm
    const z = palm.clone().addScaledVector(along, -palm.dot(along)).normalize();
    world(hand, new Quaternion().setFromRotationMatrix(m.makeBasis(c.crossVectors(along, z), along, z)));
    arm.fingers.rotateX(1.15); arm.pointer.rotateX(0.55);
    if (w < 1) [upper, fore, hand, arm.fingers, arm.pointer].forEach((o, i) => { o.quaternion.slerpQuaternions(was[i]!, o.quaternion.clone(), w); });
    upper.updateWorldMatrix(false, true);
  }
  /** Turns a bone the shortest way, so that the next one lies in this direction. */
  private point(o: Bone, next: Bone, way: Vector3): void {
    const now = next.getWorldPosition(V()).sub(o.getWorldPosition(V())).normalize();
    world(o, new Quaternion().setFromUnitVectors(now, way).multiply(o.getWorldQuaternion(q)));
  }
}
/** Gives a bone a direction in the room. */
function world(o: Object3D, want: Quaternion): void { o.quaternion.copy(o.parent!.getWorldQuaternion(r).invert().multiply(want)); o.updateWorldMatrix(false, true); }
