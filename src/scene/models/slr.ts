import { polygon, roundRect, type Mold } from "./kit";
import { flip, frontElement, grip, ticks, turnY, turnZ } from "./parts";

/** Pentaprism hump, big lens, dials either side. */
export function slr(m: Mold) {
  const plan = roundRect(1.44, 0.36, 0.12, m.hero ? 10 : 4);

  m.loft("base", plan, [[0, 0.03], [0.03, 0], [0.1, 0], [0.106, 0.01]], { axis: "y", cap: "bottom" });
  m.loft("skin", plan, [[0.09, 0.012], [0.61, 0.012]], { axis: "y", cap: "none" });
  m.loft("plate", plan, [[0.594, 0.01], [0.6, 0], [0.79, 0], [0.83, 0.04]], { axis: "y" });

  // Pentaprism: the front profile with its sloped shoulders, bevelled fore and aft
  m.loft(
    "plate",
    polygon([[-0.32, 0.68], [0.32, 0.68], [0.32, 0.88], [0.165, 1.09], [-0.165, 1.09], [-0.32, 0.88]]),
    [[-0.175, 0.075], [-0.09, 0], [0.205, 0], [0.24, 0.035]],
  );
  m.box("rubber", [0.16, 0.12, 0.018], { axis: "y", at: [0, 1.097, 0.05], radius: 0.01, chamfer: 0.004 });
  if (m.hero) {
    for (const x of [-0.07, 0.07]) {
      m.box("trim", [0.022, 0.12, 0.026], { axis: "y", at: [x, 1.109, 0.05], radius: 0.004, chamfer: 0.004 });
    }
  }

  // Lens
  const at = [0, 0.4, 0] as const;
  m.turn("plate", [[0.15, 0.37], [0.2, 0.37], [0.212, 0.356], [0.212, 0.3]], { at, cap: "none" });
  m.turn("trim", [[0.2, 0.325], [0.245, 0.325], [0.255, 0.315], [0.255, 0.28]], { at, cap: "none" });
  m.turn("barrel", [[0.25, 0.292], [0.262, 0.304], [0.335, 0.304], [0.345, 0.294], [0.345, 0.26]], { at, cap: "none" });
  m.turn("ring", [[0.34, 0.286], [0.378, 0.286]], { at, cap: "none" });
  grip(m, "rubber", 0.322, 0.374, 0.55, 44, { at });
  m.turn(
    "barrel",
    [[0.54, 0.3], [0.55, 0.306], [0.635, 0.306], [0.652, 0.29], [0.652, 0.252]],
    { at, cap: "none" },
  );
  frontElement(m, { at, z: 0.652, radius: 0.252, depth: 0.07 });
  ticks(m, "mark", { at: [0, 0.4, 0.3], radius: 0.304, from: Math.PI * 0.28, to: Math.PI * 0.72, count: 9 });
  ticks(m, "mark", { at: [0, 0.4, 0.592], radius: 0.306, from: Math.PI * 0.34, to: Math.PI * 0.66, count: 6, length: 0.022 });
  m.knob("signal", 0.016, 0.012, { axis: "y", at: [0, 0.4 + 0.318, 0.228] });

  // Top controls, viewer's left: release, advance lever, speed dial
  m.knob("trim", 0.1, 0.066, { axis: "y", at: [-0.41, 0.826, 0], knurl: 40 });
  m.knob("trim", 0.05, 0.03, { axis: "y", at: [-0.585, 0.826, 0.065] });
  m.knob("trim", 0.03, 0.05, { axis: "y", at: [-0.585, 0.826, 0.065] });
  m.knob("trim", 0.075, 0.036, { axis: "y", at: [-0.585, 0.826, -0.055] });
  m.box("trim", [0.24, 0.045, 0.02], { axis: "y", at: [-0.64, 0.868, -0.115], tilt: turnY(0.42), radius: 0.02 });
  // Viewer's right: rewind crank
  m.knob("trim", 0.088, 0.04, { axis: "y", at: [0.54, 0.826, 0], knurl: 32 });
  m.box("trim", [0.15, 0.035, 0.018], { axis: "y", at: [0.54, 0.877, 0], tilt: turnY(-0.5), radius: 0.016 });

  // Front controls
  m.knob("trim", 0.036, 0.026, { axis: "z", at: [-0.5, 0.53, 0.165] });
  m.box("trim", [0.034, 0.17, 0.018], { at: [-0.507, 0.455, 0.198], tilt: turnZ(0.08), radius: 0.016 });
  m.knob("trim", 0.032, 0.03, { axis: "z", at: [0.45, 0.4, 0.165] });

  // Back
  m.box("rubber", [0.23, 0.15, 0.06], { at: [0, 0.88, -0.2], radius: 0.03 });
  m.box("window", [0.14, 0.08, 0.012], { at: [0, 0.88, -0.232], radius: 0.012, chamfer: 0.003 });

  if (m.hero) {
    m.knob("mark", 0.072, 0.003, { axis: "y", at: [-0.41, 0.892, 0], chamfer: 0.001 });
    m.knob("rubber", 0.066, 0.005, { axis: "y", at: [-0.41, 0.892, 0], chamfer: 0.001 });
    m.knob("trim", 0.014, 0.034, { axis: "y", at: [0.598, 0.88, 0.032] });
    for (const x of [-1, 1]) {
      m.turn("trim", [[0, 0.02], [0.02, 0.02], [0.03, 0.032], [0.036, 0.02]], {
        axis: "x",
        at: [x * 0.715, 0.7, 0],
        tilt: x < 0 ? turnY(Math.PI) : undefined,
        cap: "top",
      });
    }
    // Film memo frame on the door
    m.box("trim", [0.34, 0.2, 0.012], { at: [0.02, 0.34, -0.17], radius: 0.02, chamfer: 0.004 });
    m.box("rubber", [0.29, 0.15, 0.012], { at: [0.02, 0.34, -0.174], radius: 0.01, chamfer: 0.003 });
    // Base plate: tripod socket and battery cover
    m.knob("trim", 0.05, 0.008, { axis: "y", at: [0, 0.001, 0], tilt: flip() });
    m.knob("rubber", 0.028, 0.012, { axis: "y", at: [0, 0.001, 0], tilt: flip() });
    m.knob("trim", 0.075, 0.007, { axis: "y", at: [0.3, 0.001, 0], tilt: flip() });
  }
}
