import { roundRect, type Mold } from "./kit";
import { flip, frontElement, turnY } from "./parts";

/** Pocketable soap bar: soft edges, flash, a stubby zoom and one big button. */
export function pointAndShoot(m: Mold) {
  const y = 0.34;
  const front = roundRect(1.2, 0.68, 0.17, m.hero ? 14 : 5);
  const edge = m.hero ? 7 : 3;
  const soft = 0.085;

  // Rounded over at the front and back
  const back = Array.from({ length: edge + 1 }, (_, i): [number, number] => {
    const a = (i / edge) * (Math.PI / 2);
    return [-0.165 + soft * (1 - Math.cos(a)), soft * (1 - Math.sin(a))];
  });
  const fore = back.map(([z, inset]): [number, number] => [-z, inset]).reverse();
  m.loft("base", front, [...back, [0.02, 0]], { at: [0, y, 0], cap: "bottom", smooth: true });
  m.loft("plate", front, [[0.02, 0], ...fore], { at: [0, y, 0], cap: "top", smooth: true });
  // Seam where the shells meet
  m.loft("rubber", front, [[0.014, -0.002], [0.026, -0.002]], { at: [0, y, 0], cap: "none" });

  // Grip panel, viewer's left
  m.loft(
    "skin",
    roundRect(0.26, 0.5, 0.09, m.hero ? 10 : 4),
    [[0.15, 0], [0.175, 0], [0.19, 0.015]],
    { at: [-0.4, y - 0.01, 0], cap: "top" },
  );

  // Lens
  const at = [0.09, 0.29, 0] as const;
  m.turn("barrel", [[0.15, 0.25], [0.19, 0.25], [0.205, 0.235], [0.205, 0.19]], { at, cap: "none" });
  m.turn("ring", [[0.2, 0.198], [0.285, 0.198], [0.295, 0.188], [0.295, 0.15]], { at, cap: "none" });
  m.turn("barrel", [[0.29, 0.162], [0.365, 0.162], [0.378, 0.149], [0.378, 0.118]], { at, cap: "none" });
  frontElement(m, { at, z: 0.378, radius: 0.118, depth: 0.03 });

  // Flash, finder and focus windows
  m.box("rubber", [0.24, 0.13, 0.03], { at: [0.43, 0.555, 0.156], radius: 0.026, chamfer: 0.006 });
  m.box("mark", [0.21, 0.1, 0.03], { at: [0.43, 0.555, 0.16], radius: 0.016, chamfer: 0.006 });
  m.box("rubber", [0.32, 0.095, 0.03], { at: [0.08, 0.583, 0.154], radius: 0.026, chamfer: 0.006 });
  m.box("window", [0.13, 0.062, 0.03], { at: [0.155, 0.583, 0.158], radius: 0.01, chamfer: 0.004 });
  m.box("window", [0.09, 0.05, 0.03], { at: [-0.005, 0.583, 0.158], radius: 0.01, chamfer: 0.004 });

  // Shutter button and power switch
  m.knob("trim", 0.075, 0.018, { axis: "y", at: [-0.36, 0.676, 0] });
  m.knob("signal", 0.052, 0.034, { axis: "y", at: [-0.36, 0.676, 0], chamfer: 0.014 });
  m.box("trim", [0.13, 0.05, 0.016], { axis: "y", at: [-0.12, 0.684, 0], radius: 0.022, chamfer: 0.005 });

  // Back
  const behind = turnY(Math.PI);
  m.box("rubber", [0.2, 0.11, 0.02], { at: [0.15, 0.575, -0.162], radius: 0.03, chamfer: 0.005 });
  m.box("window", [0.11, 0.055, 0.02], { at: [0.15, 0.575, -0.165], radius: 0.01, chamfer: 0.003 });

  if (m.hero) {
    m.box("signal", [0.024, 0.024, 0.02], { at: [-0.2, 0.583, 0.158], radius: 0.011, chamfer: 0.003 });
    // Film window and data panel
    m.box("window", [0.07, 0.24, 0.014], { at: [0.36, 0.3, -0.162], radius: 0.02, chamfer: 0.004 });
    m.box("rubber", [0.26, 0.12, 0.014], { at: [-0.22, 0.46, -0.162], radius: 0.016, chamfer: 0.004 });
    for (let i = 0; i < 3; i++) {
      m.knob("trim", 0.018, 0.01, { axis: "z", at: [-0.3 + i * 0.08, 0.35, -0.162], tilt: behind });
    }
    m.knob("trim", 0.04, 0.008, { axis: "y", at: [0.05, 0.002, 0], tilt: flip() });
    m.box("trim", [0.02, 0.1, 0.05], { at: [0.605, 0.45, -0.02], radius: 0.008, chamfer: 0.006 });
  }
}
