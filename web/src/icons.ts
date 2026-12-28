// Small drawings: lines with round ends, like the letters. And the bottle caps of the perks.

const LINES: Record<string, string> = {
  cpu: '<rect x="4" y="7" width="16" height="12" rx="4"/><path d="M12 7V3.5M9 12.2v1.2M15 12.2v1.2M9.5 16.2h5M1.8 12v3M22.2 12v3"/>',
  quick: '<circle cx="12" cy="13.5" r="8"/><path d="M12 5.5V2.5M9.5 2.5h5M19 6.8l1.3-1.3M13 9.5l-2.6 4.2h3.4L11 18"/>',
  competition: '<path d="M6 2.8h12M6 21.2h12M7.5 2.8c0 5 3.2 6.6 4.5 9.2 1.3-2.6 4.5-4.2 4.5-9.2M7.5 21.2c0-5 3.2-6.6 4.5-9.2 1.3 2.6 4.5 4.2 4.5 9.2M10 18.6h4"/>',
  heart: '<path d="M12 20.2C5.5 15.8 3 12.4 3 8.9 3 6 5.1 4 7.6 4c1.8 0 3.4 1 4.4 2.7C13 5 14.6 4 16.4 4 18.9 4 21 6 21 8.9c0 3.5-2.5 6.9-9 11.3z"/>',
  gear: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>',
  sound: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9c1.6 1.7 1.6 4.3 0 6M18.3 6.5c3 3.1 3 7.9 0 11"/>',
  silent: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5"/>',
  back: '<path d="M19.5 12h-15M10.5 5.5L4 12l6.5 6.5"/>',
  go: '<path d="M4.5 12h15M13.5 5.5L20 12l-6.5 6.5"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  check: '<path d="M5 12.5l4.5 5L19 6.5"/>',
  help: '<path d="M8.5 8.8c0-2.2 1.6-3.6 3.6-3.6s3.6 1.4 3.6 3.3c0 2.8-3.6 2.8-3.6 5.7M12.1 18.6v.2"/>',
  code: '<path d="M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15"/>',
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5c0 3.6 2.9 6 6.5 6s6.5-2.4 6.5-6M12 17.5V21M9 21h6"/>',
  mute: '<path d="M9 7V6a3 3 0 0 1 6 0v5M9.3 12.5A3 3 0 0 0 13 13.8M5.5 11.5c0 3.6 2.9 6 6.5 6 1.2 0 2.3-.3 3.2-.7M18.5 11.5c0 .8-.1 1.5-.4 2.2M12 17.5V21M9 21h6M4 3.5l16 16"/>',
  camera: '<rect x="3" y="6.5" width="12.5" height="11" rx="3"/><path d="M15.5 10.5l5.5-3v9l-5.5-3"/>',
  dark: '<path d="M8 6.5h4.5a3 3 0 0 1 3 3v3.5M15.5 13.7l5.5 2.8v-9l-5 2.7M14.5 17.2c-.5.2-1 .3-2 .3H6a3 3 0 0 1-3-3v-5c0-1.4.8-2.5 2-2.9M4 3.5l16 16"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3.1-3.1a4 4 0 0 0-5.7-5.7l-1.3 1.3M14 10a4 4 0 0 0-5.7 0l-3.1 3.1a4 4 0 0 0 5.7 5.7l1.3-1.3"/>',
  wait: '<circle cx="12" cy="12" r="8.7"/><path d="M12 7v5l3 2.2"/>',
  chat: '<path d="M4 5.5h16v10.5h-8.5L7 20v-4H4z"/>',
  send: '<path d="M4 12l16-7.5-4.5 15-4-6zM11.5 13.5L20 4.5"/>',
  copy: '<rect x="8.5" y="8.5" width="11.5" height="11.5" rx="2.5"/><path d="M15.5 5.5V5A1.5 1.5 0 0 0 14 3.5H5A1.5 1.5 0 0 0 3.5 5v9A1.5 1.5 0 0 0 5 15.5h.5"/>',
  paste: '<path d="M8.5 5H6.5A1.5 1.5 0 0 0 5 6.5v12A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5v-12A1.5 1.5 0 0 0 17.5 5h-2"/><rect x="8.5" y="3" width="7" height="4" rx="1.2"/><path d="M12 10v6.3M9.2 13.7l2.8 2.8 2.8-2.8"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.4v.1"/>',
  lock: '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8.5 10.5V7.7a3.5 3.5 0 0 1 7 0v2.8"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m4 7.5 8 6 8-6"/>',
  phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.4"/><path d="M10.8 18.4h2.4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3.6 6 3.6 9s-.6 6-3.6 9c-3-3-3.6-6-3.6-9s.6-6 3.6-9"/>',
  leave: '<path d="M13.5 4H6.5A1.5 1.5 0 0 0 5 5.5v13A1.5 1.5 0 0 0 6.5 20h7M10.5 12h10M17 8.5l3.5 3.5-3.5 3.5"/>',
  again: '<path d="M19.5 12a7.5 7.5 0 1 1-2.3-5.4M19.5 3.5v4.3h-4.3"/>',
  talk: '<path d="M8.5 14.5c1 1.3 2.2 1.9 3.5 1.9s2.5-.6 3.5-1.9M9 9.5v.4M15 9.5v.4"/><circle cx="12" cy="12" r="8.7"/>',
  clip: '<rect x="3.5" y="5" width="17" height="14" rx="3"/><path d="M10.3 9.2v5.6l4.6-2.8z"/>',
  save: '<path d="M12 4v11M7.2 10.6L12 15.4l4.8-4.8M4.5 19.5h15"/>',
  film: '<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><path d="M8 5v14M16 5v14M3.5 9.7H8M3.5 14.3H8M16 9.7h4.5M16 14.3h4.5"/>',
  hatch: '<rect x="3.5" y="13" width="17" height="6.5" rx="1.5"/><path d="M6 13L17.5 4M17.5 4l1.8 2.3M9.5 16.2h5"/>',
  locker: '<rect x="6" y="2.8" width="12" height="18.4" rx="2"/><path d="M9 6.5h6M9 9h6M9 11.5h6M15.2 15v2"/>',
  left: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7.5M6 10.5h12"/><path d="M11.4 3.2C8.4 3.5 6.2 6 6.2 9v1.2h5.2z" fill="currentColor"/>',
  right: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7.5M6 10.5h12"/><path d="M12.6 3.2c3 .3 5.2 2.8 5.2 5.8v1.2h-5.2z" fill="currentColor"/>',
  boot: '<path d="M6.5 3.5h6.3v7.8c3.4 1 6.7 1.9 6.7 5.2v2.7h-13zM6.5 16.3h12.8M12.8 6.6h-2.6M12.8 9.4h-2.6"/>',
  hand: '<path d="M7.5 12.5V7.2a1.4 1.4 0 0 1 2.8 0V5a1.4 1.4 0 0 1 2.8 0v1.4a1.4 1.4 0 0 1 2.8 0v1.8a1.4 1.4 0 0 1 2.7 0v6.3c0 3.9-2.3 6.5-6 6.5-2.9 0-4.4-1.3-5.7-3.6L4.6 13.4c-.7-1.3.9-2.5 2-1.5z"/>',
  ball: '<circle cx="12" cy="12" r="8.7"/><path d="M12 3.3v17.4M3.3 12h17.4M5.9 5.9c3.2 3.3 3.2 8.9 0 12.2M18.1 5.9c-3.2 3.3-3.2 8.9 0 12.2"/>',
};
export type Icon = keyof typeof LINES | string;
/** `size` is meant for a rem of 15 pixels, and grows and shrinks with the words beside it. */
export const icon = (name: Icon, size = 24): string => `<svg class="icon" viewBox="0 0 24 24" width="${size / 15}rem" height="${size / 15}rem" aria-hidden="true">${LINES[name] ?? ""}</svg>`;

/** What is painted on each cap, in the order of config.toml. */
const CAPS: Record<string, [string, string]> = {
  p1983: ["#c98a2c", '<path d="M7 17.5v-4.6a5 5 0 0 1 10 0v4.6M4.8 17.5h14.4M12 14.2v-1.8M12 4.4V2.8M5.4 7L4.2 5.8M18.6 7l1.2-1.2M3.6 12H2.2M21.8 12h-1.4"/>'],
  // A plaster, and a flame
  wh: ["#3c8a82", '<g transform="rotate(-45 12 12)"><rect x="2.6" y="8" width="18.8" height="8" rx="4"/><path d="M8.6 8v8M15.4 8v8"/></g><path d="M12 9.9v4.2M9.9 12h4.2"/>'],
  pwf: ["#c4511c", '<path d="M12.4 3.2c.6 3.4 5.6 5.4 5.6 10.5a6 6 0 0 1-12 0c0-2.3 1.1-3.9 2.4-5.2.2 1.5.8 2.3 1.7 2.8.1-3.3.6-5.9 2.3-8.1z"/><path d="M12.2 19.6c-1.7 0-2.7-1.2-2.7-2.7 0-1.6 1.5-2.2 2.4-3.9 1.4 1.2 2.8 2.3 2.8 4 0 1.5-1 2.6-2.5 2.6z"/>'],
  pmde: ["#7b4e7e", '<circle cx="12" cy="12.3" r="5.6"/><circle cx="5.3" cy="11.5" r="1.9"/><circle cx="18.7" cy="11.5" r="1.9"/><path d="M10 11v.3M14 11v.3M9.8 14.3c1.3 1.3 3.1 1.3 4.4 0"/>'],
  rm: ["#5f7a4a", '<path d="M8 19.5h8M8.5 17.5l7-2.3M8.5 14.2l7-2.3M8.5 10.9l7-2.3M8 7.3h8M12 7.3V4M10 5.8L12 3.7l2 2.1"/>'],
  nowe: ["#8a3b22", '<path d="M8 4.5h8M8 19.5h8M9 4.5c0 4 2.1 5 3 7.5.9-2.5 3-3.5 3-7.5M9 19.5c0-4 2.1-5 3-7.5.9 2.5 3 3.5 3 7.5M4 7l16 10"/>'],
  smart_masochist: ["#a8405a", '<path d="M12 18.5c-5-3.4-7-6-7-8.7C5 7.5 6.6 6 8.5 6c1.4 0 2.7.8 3.5 2.1C12.8 6.8 14.1 6 15.5 6 17.4 6 19 7.5 19 9.8c0 2.7-2 5.3-7 8.7zM9.3 13.3l5.2-4M10.7 9.7l2.4 3.3"/>'],
  pesst: ["#58656e", '<path d="M7 20v-6.5h9.5V20M7 13.5V4.5M7 10.5h2.5M16.5 13.5h.5"/><circle cx="14.5" cy="7" r="3.3"/><path d="M14.5 5.4V7l1.1.8"/>'],
};
const TEETH = 21;
const edge = (() => {
  let d = "";
  for (let i = 0; i < TEETH * 2; i++) {
    const a = (i / TEETH) * Math.PI, r = i % 2 ? 44.5 : 49, b = ((i + 0.5) / TEETH) * Math.PI;
    d += `${i ? "Q" : "M"}${i ? `${(50 + 48 * Math.sin(b - Math.PI / TEETH)).toFixed(1)} ${(50 - 48 * Math.cos(b - Math.PI / TEETH)).toFixed(1)} ` : ""}${(50 + r * Math.sin(a)).toFixed(1)} ${(50 - r * Math.cos(a)).toFixed(1)}`;
  }
  return `${d}Z`;
})();
/** A bottle cap: crimped edge, enamel, a drawing, and a chip where it was opened. */
export function cap(id: string): string {
  const [color, lines] = CAPS[id] ?? ["#555", ""];
  return `<svg class="cap" viewBox="0 0 100 100" aria-hidden="true"><path d="${edge}" fill="#2b211a"/><path d="${edge}" fill="${color}" opacity=".55"/><circle cx="50" cy="50" r="39.5" fill="${color}"/><circle cx="50" cy="50" r="39.5" fill="none" stroke="#000" stroke-opacity=".28" stroke-width="2.5"/>`
    + `<path d="M22 31a35 35 0 0 1 33-17" fill="none" stroke="#fff" stroke-opacity=".38" stroke-width="4" stroke-linecap="round"/><path d="M71 80l6-9 6 2-4 9z" fill="#3a2a1f"/><g transform="translate(20 20) scale(2.5)" class="lines">${lines}</g></svg>`;
}
