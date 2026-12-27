// What is in each picture of the README. `do` arranges, `run` lets so many of 60 steps per second pass.
// The hatch is at 0, 0, the walls at 5 and 3. at(who, x, z, looks at x, z). hold(who, keys: 2 use, 4 grab, 8 throw, ahead, emote).
// `cam`: where it is, where it looks, how wide in degrees. Without it, the picture is what the player sees.
// People: 0 Manolo, 1 Naoto, 2 Tariq, 3 Téo, 4 Amara, 5 Elena, 6 Priya, 7 Ye.
export const scenes = [
  { name: "duel", people: [0, 7], cam: [0.1, 1.3, 2.7, 0, 0.8, 0, 52], steps: [{ do: "at(0,-1.25,0.35,1,0.2);at(1,1.25,0.3,-1,0.2)", run: 60 }] },
  { name: "open", people: [0, 6], steps: [{ do: "at(0,-0.9,0.2,1.2,-0.9);at(1,1.9,-0.6,-0.5,0)", run: 30 }, { do: "hold(0,2)", run: 80 }] },
  { name: "jump", people: [0, 6], cam: [1.9, 1.5, 2.5, -0.1, 0.65, 0], steps: [{ do: "at(0,-0.95,0.2,1,0);at(1,3.4,-1.6,0,0)", run: 30 }, { do: "hold(0,2)", run: 126 }, { do: "hold(0,0)", run: 4 }, { do: "hold(0,2)", run: 30 }] },
  { name: "grab", people: [7, 0], cam: [1.3, 1.35, 2.3, -0.6, 0.85, 0.4, 44], steps: [{ do: "at(0,-0.45,1.05,-0.8,0);at(1,-0.9,0.2,0,0)", run: 20 }, { do: "hold(1,2)", run: 60 }, { do: "hold(0,4)", run: 34 }] },
  { name: "fake", people: [6, 0], cam: [1.9, 1.35, 2.2, -0.2, 0.8, 0.3, 46], steps: [{ do: "at(0,-0.5,1.7,-0.8,0);at(1,-0.9,0.2,0,0)", run: 20 }, { do: "hold(1,2)", run: 60 }, { do: "hold(1,8)", run: 6 }, { do: "hold(1,0);hold(0,4)", run: 12 }] },
  { name: "itself", people: [3, 5], cam: [0.2, 1.5, 2.75, 0, 0.7, 0, 54], steps: [{ do: "at(0,-1.7,0.3,0,0);at(1,1.7,0.3,0,0)", run: 40 }, { do: "set('pop')", run: 40 }] },
  { name: "locker", people: [6, 1], cam: [2.2, 1.5, 2.3, 4.6, 1.1, -0.3], steps: [{ do: "at(0,3.4,0.4,5,0);at(1,-2,0.5,1,0);set('shine 1')", run: 90 }] },
  { name: "snow", people: [2, 4], steps: [{ do: "at(0,-1.6,0.6,1.6,0.3);at(1,1.6,0.3,-1.6,0.6);set('slot snowball',1)", run: 30 }, { do: "hold(1,8)", run: 60 }] },
  { name: "ball", people: [3, 1], cam: [-3.1, 1.5, 1.9, 0.9, 0.95, -0.2], steps: [{ do: "at(0,-1.7,0.4,1.9,0);at(1,1.9,0,-1.7,0.4);set('slot basketball',0)", run: 30 }, { do: "hold(0,8)", run: 17 }] },
  { name: "sweep", people: [4, 2], cam: [0.3, 1.1, 2.6, 1.3, 0.75, 0.9, 50], steps: [{ do: "at(0,-2.4,0.6,1,1);at(1,2.4,1,0,1);set('sweep',0,1.2,1)", run: 30 }, { do: "hold(1,0,1)", run: 34 }, { do: "hold(1,0)", run: 24 }] },
  { name: "shotgun", people: [5, 3], cam: [-0.5, 1.5, 2.1, -0.6, 1.15, 0, 50], steps: [{ do: "at(0,-1.4,0.4,1.9,0);at(1,0.9,-0.7,-1.4,0.4);set('slot shotgun',0)", run: 60 }] },
  { name: "doze", people: [1, 7], cam: [-0.9, 1.35, 2.6, -1.0, 0.95, 0.3], steps: [{ do: "at(0,-1.3,0.4,-1,2);at(1,1.0,-0.8,-1.3,0.4);hold(0,0,0,5)", run: 200 }] },
  { name: "phone", people: [2, 6], steps: [{ do: "at(0,-0.9,0.2,1.4,-0.6);at(1,1.7,-0.7,0,0)", run: 60 }, { do: "hold(0,2)", run: 80 }] },
  { name: "action", film: 15, wide: 720, people: [0, 7], cam: [0.9, 1.4, 2.7, -0.2, 0.75, 0.2, 50], steps: [{ do: "at(0,-0.9,0.2,0,0);at(1,1.6,1.6,-0.8,0.9)", run: 20 }, { do: "hold(0,2)", run: 24, film: true }, { do: "hold(1,1,1)", run: 40, film: true }, { do: "hold(1,0);look(1,Math.atan2(-0.7,-0.6))", run: 12, film: true }, { do: "hold(1,4)", run: 64, film: true }] },
];
