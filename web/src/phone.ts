// What the Android app lends to the page. In a browser, none of it is there. The other side is Phone in MainActivity.java.
type App = {
  share(text: string): void; copy(text: string): void; paste(): string; full(on: boolean): void; busy(what: number): void; came(): void;
  begin(name: string, kind: string): number; write(file: number, base64: string): boolean; end(file: number): boolean;
};
export const app = (window as unknown as { waithardApp?: App }).waithardApp ?? null;

let told = 0;
/** Whether a room is open, and whether somebody speaks in it. The numbers are the same as in MainActivity.java. */
export function busy(room: boolean, voice: boolean): void {
  const now = !room ? 0 : voice ? 2 : 1;
  if (now !== told) { told = now; app?.busy(now); }
}
