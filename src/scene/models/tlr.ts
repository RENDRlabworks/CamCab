import { roundRect, type Mold } from "./kit";
import { flip, frontElement, grip, ticks, turnY, turnZ } from "./parts";

/** Tall box, two lenses stacked on a front plate, open waist level hood. */
export function tlr(m: Mold) {
  const plan = roundRect(0.86, 0.7, 0.07, m.hero ? 6 : 2);

  m.loft("base", plan, [[0, 0.02], [0.02, 0], [0.06, 0]], { axis: "y", cap: "bottom" });
  m.loft("skin", plan, [[0.055, 0.012], [1.05, 0.012]], { axis: "y", cap: "none" });
  m.loft("plate", plan, [[1.04, 0], [1.1, 0], [1.12, 0.02]], { axis: "y" });

  // Focusing hood: a hollow, slightly flared box
  m.loft(
    "skin",
    roundRect(0.72, 0.56, 0.02, m.hero ? 3 : 1),
    [[1.115, 0.03], [1.42, 0], [1.42, 0.022]],
    { axis: "y", at: [0, 0, -0.03], cap: "none" },
  );
  m.loft(
    "rubber",
    roundRect(0.676, 0.516, 0.012, m.hero ? 3 : 1),
    [[1.42, 0], [1.135, 0.026]],
    { axis: "y", at: [0, 0, -0.03], cap: "none" },
  );
  m.box("window", [0.62, 0.46, 0.012], { axis: "y", at: [0, 1.132, -0.03], radius: 0.01, chamfer: 0.003 });

  // Lens board
  m.loft(
    "plate",
    roundRect(0.62, 0.98, 0.06, m.hero ? 8 : 3),
    [[0.33, 0], [0.425, 0], [0.45, 0.025]],
    { at: [0, 0.56, 0], cap: "top" },
  );

  // Taking lens below, viewing lens above
  for (const [y, r] of [[0.35, 0.2], [0.775, 0.185]] as const) {
    const at = [0, y, 0] as const;
    m.turn("barrel", [[0.44, r], [0.475, r], [0.488, r - 0.013], [0.488, r - 0.04]], { at, cap: "none" });
    m.turn("trim", [[0.48, r - 0.028], [0.545, r - 0.028], [0.556, r - 0.04], [0.556, r - 0.058]], { at, cap: "none" });
    frontElement(m, { at, z: 0.556, radius: r - 0.058, depth: 0.045 });
  }

  // Aperture and shutter wheels
  for (const x of [-0.222, 0.222]) {
    m.knob("trim", 0.056, 0.05, { axis: "z", at: [x, 0.572, 0.44], knurl: 26 });
    if (m.hero) m.knob("rubber", 0.034, 0.053, { axis: "z", at: [x, 0.572, 0.44] });
  }
  m.box("rubber", [0.4, 0.075, 0.012], { at: [0, 1.0, 0.45], radius: 0.012, chamfer: 0.004 });

  // Focus knob, viewer's right
  grip(m, "trim", 0.165, 0.42, 0.52, 40, { axis: "x", at: [0, 0.42, 0.02] });
  m.turn("rubber", [[0.515, 0.12], [0.526, 0.112]], { axis: "x", at: [0, 0.42, 0.02], cap: "top" });

  // Winding crank, viewer's left
  const left = turnY(Math.PI);
  m.knob("trim", 0.11, 0.035, { axis: "x", at: [-0.42, 0.62, 0], tilt: left });
  m.box("trim", [0.24, 0.05, 0.022], { axis: "x", at: [-0.468, 0.7, 0], radius: 0.024 });
  m.knob("rubber", 0.026, 0.09, { axis: "x", at: [-0.47, 0.79, 0], tilt: left });

  // Shutter release
  m.knob("trim", 0.03, 0.05, { axis: "z", at: [-0.24, 0.13, 0.44] });

  if (m.hero) {
    ticks(m, "mark", { at: [0, 0.35, 0.458], radius: 0.2, from: Math.PI * 0.3, to: Math.PI * 0.7, count: 9, length: 0.02 });
    // Distance scale around the focus knob
    for (let i = 0; i < 9; i++) {
      const a = -0.2 + i * 0.24;
      m.box("mark", [0.024, 0.006, 0.004], {
        axis: "x",
        at: [0.421, 0.42 + Math.sin(a) * 0.2, 0.02 + Math.cos(a) * 0.2],
        radius: 0.001,
        chamfer: 0.001,
      });
    }
    // Magnifier bracket inside the hood
    m.box("trim", [0.2, 0.012, 0.012], { at: [0, 1.4, -0.27], radius: 0.004, chamfer: 0.003 });
    for (const x of [-1, 1]) {
      m.turn("trim", [[0, 0.024], [0.02, 0.024], [0.032, 0.04], [0.04, 0.024]], {
        axis: "x",
        at: [x * 0.425, 0.98, 0],
        tilt: x < 0 ? left : undefined,
        cap: "top",
      });
    }
    // Exposure table on the back
    m.box("trim", [0.44, 0.3, 0.012], { at: [0, 0.62, -0.342], radius: 0.02, chamfer: 0.004 });
    m.box("rubber", [0.4, 0.26, 0.012], { at: [0, 0.62, -0.346], radius: 0.01, chamfer: 0.003 });
    for (let i = 0; i < 4; i++) {
      m.box("mark", [0.3, 0.007, 0.004], {
        at: [0, 0.7 - i * 0.052, -0.3525],
        radius: 0.001,
        chamfer: 0.001,
      });
    }
    m.box("trim", [0.16, 0.05, 0.02], { at: [0, 1.075, -0.355], tilt: turnZ(0), radius: 0.012 });
    m.knob("trim", 0.075, 0.012, { axis: "y", at: [0, 0.001, 0], tilt: flip() });
    m.knob("rubber", 0.04, 0.016, { axis: "y", at: [0, 0.001, 0], tilt: flip() });
  }
}
