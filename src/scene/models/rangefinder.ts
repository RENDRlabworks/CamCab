import { roundRect, type Mold } from "./kit";
import { flip, frontElement, grip, ticks, turnY, turnZ } from "./parts";

/** Low, wide and round at the ends, with a row of windows and a short lens. */
export function rangefinder(m: Mold) {
  const plan = roundRect(1.46, 0.33, 0.165, m.hero ? 14 : 5);

  m.loft("base", plan, [[0, 0.02], [0.02, 0], [0.07, 0], [0.076, 0.01]], { axis: "y", cap: "bottom" });
  m.loft("skin", plan, [[0.06, 0.012], [0.55, 0.012]], { axis: "y", cap: "none" });
  m.loft("plate", plan, [[0.534, 0.01], [0.54, 0], [0.745, 0], [0.768, 0.023]], { axis: "y" });

  // Raised finder housing on the viewer's right
  m.loft(
    "plate",
    roundRect(0.98, 0.29, 0.13, m.hero ? 10 : 4),
    [[0.74, 0], [0.83, 0], [0.85, 0.02]],
    { axis: "y", at: [0.19, 0, 0], cap: "top" },
  );

  // Finder windows
  const face = 0.158;
  const window = (slot: "window" | "mark", x: number, w: number, h: number) => {
    m.box("rubber", [w + 0.036, h + 0.036, 0.03], { at: [x, 0.668, face], radius: 0.014, chamfer: 0.005 });
    m.box(slot, [w, h, 0.03], { at: [x, 0.668, face + 0.003], radius: 0.008, chamfer: 0.004 });
  };
  window("window", 0.5, 0.17, 0.105);
  window("mark", 0.16, 0.2, 0.075);
  window("window", -0.085, 0.07, 0.055);

  // Lens
  const at = [-0.03, 0.315, 0] as const;
  m.turn("trim", [[0.14, 0.285], [0.178, 0.285], [0.19, 0.272], [0.19, 0.2]], { at, cap: "none" });
  m.turn("barrel", [[0.185, 0.245], [0.198, 0.256], [0.25, 0.256], [0.26, 0.246], [0.26, 0.2]], { at, cap: "none" });
  grip(m, "barrel", 0.262, 0.262, 0.335, 18, { at, depth: 0.02, land: 0.62 });
  m.turn("ring", [[0.33, 0.236], [0.372, 0.236]], { at, cap: "none" });
  m.turn(
    "barrel",
    [[0.365, 0.22], [0.375, 0.228], [0.43, 0.228], [0.446, 0.212], [0.446, 0.18]],
    { at, cap: "none" },
  );
  frontElement(m, { at, z: 0.446, radius: 0.18, depth: 0.045 });
  ticks(m, "mark", { at: [-0.03, 0.315, 0.224], radius: 0.256, from: Math.PI * 0.26, to: Math.PI * 0.74, count: 11, length: 0.026 });
  ticks(m, "signal", { at: [-0.03, 0.315, 0.352], radius: 0.236, from: Math.PI * 0.5, to: Math.PI * 0.5, count: 1, length: 0.026, width: 0.012 });
  // Focus tab
  m.box("trim", [0.07, 0.05, 0.05], { at: [-0.03, 0.04, 0.3], radius: 0.02 });

  // Top controls
  m.knob("trim", 0.088, 0.06, { axis: "y", at: [-0.41, 0.764, 0], knurl: 36 });
  m.knob("trim", 0.056, 0.03, { axis: "y", at: [-0.575, 0.764, 0.02], knurl: 24 });
  m.knob("trim", 0.026, 0.05, { axis: "y", at: [-0.575, 0.764, 0.02] });
  m.box("trim", [0.22, 0.04, 0.02], { axis: "y", at: [-0.62, 0.802, -0.075], tilt: turnY(0.5), radius: 0.018 });
  m.knob("trim", 0.078, 0.042, { axis: "y", at: [0.54, 0.846, 0], knurl: 28 });
  m.box("rubber", [0.16, 0.15, 0.014], { axis: "y", at: [0.12, 0.852, 0], radius: 0.008, chamfer: 0.004 });

  // Frame selector
  m.knob("trim", 0.034, 0.024, { axis: "z", at: [0.33, 0.44, 0.15] });
  m.box("trim", [0.032, 0.17, 0.018], { at: [0.318, 0.365, 0.18], tilt: turnZ(-0.14), radius: 0.015 });

  // Back
  m.knob("rubber", 0.055, 0.03, { axis: "z", at: [0.5, 0.67, -0.152], tilt: turnY(Math.PI) });
  m.knob("window", 0.034, 0.034, { axis: "z", at: [0.5, 0.67, -0.152], tilt: turnY(Math.PI) });

  if (m.hero) {
    m.box("trim", [0.014, 0.15, 0.026], { axis: "y", at: [0.05, 0.86, 0], radius: 0.004, chamfer: 0.004 });
    m.box("trim", [0.014, 0.15, 0.026], { axis: "y", at: [0.19, 0.86, 0], radius: 0.004, chamfer: 0.004 });
    m.knob("mark", 0.064, 0.003, { axis: "y", at: [-0.41, 0.824, 0], chamfer: 0.001 });
    m.knob("rubber", 0.058, 0.005, { axis: "y", at: [-0.41, 0.824, 0], chamfer: 0.001 });
    m.box("trim", [0.12, 0.028, 0.016], { axis: "y", at: [0.54, 0.896, 0], tilt: turnY(0.4), radius: 0.013 });
    for (const x of [-1, 1]) {
      m.turn("trim", [[0, 0.02], [0.02, 0.02], [0.03, 0.03], [0.036, 0.018]], {
        axis: "x",
        at: [x * 0.725, 0.62, 0],
        tilt: x < 0 ? turnY(Math.PI) : undefined,
        cap: "top",
      });
    }
    // Film speed dial on the door
    m.knob("trim", 0.12, 0.014, { axis: "z", at: [0, 0.31, -0.15], tilt: turnY(Math.PI), knurl: 40 });
    m.knob("rubber", 0.09, 0.018, { axis: "z", at: [0, 0.31, -0.15], tilt: turnY(Math.PI) });
    m.knob("trim", 0.085, 0.008, { axis: "y", at: [0.52, 0.001, 0], tilt: flip() });
    m.knob("trim", 0.045, 0.008, { axis: "y", at: [-0.52, 0.001, 0], tilt: flip() });
  }
}
