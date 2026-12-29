import createGlobe from "./cobe.js";

export const look = {
  theta: 0.3, mapSamples: 14000, mapBrightness: 6, diffuse: 1.2, dark: 1, shading: 0, mapFade: 0.12,
  baseColor: [0.1, 0.29, 0.23], mapColor: [0.62, 0.8, 0.7], markerColor: [0.95, 0.7, 0.24], glowColor: [0.06, 0.2, 0.16],
  scale: 1.15, markers: [],
};

export function start(box, button) {
  const canvas = document.createElement("canvas");
  const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
  if (!gl) return;
  canvas.setAttribute("aria-hidden", "true");
  box.append(canvas);
  const dpr = 2;
  let phi = 3.6, drag = null, visible = true, paused = false, frame = 0, last = 0;
  const globe = createGlobe(canvas, { ...look, phi, width: box.clientWidth, height: box.clientWidth, devicePixelRatio: dpr, ...(box.clientWidth < 260 ? { mapSamples: 5000, mapBrightness: 12, mapColor: [0.78, 0.9, 0.82] } : { mapSamples: 11000 }) });

  function tick(now) {
    frame = 0;
    if (drag === null && !paused) phi += Math.min(now - last, 50) * 0.00012;
    last = now;
    globe.update({ phi });
    run();
  }
  function run() {
    if (!frame && visible && (!paused || drag !== null)) frame = requestAnimationFrame(tick);
  }
  setTimeout(() => { box.classList.add("live"); button.hidden = false; }, 150);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; last = performance.now(); run(); }).observe(box);
  new ResizeObserver(() => { const w = box.clientWidth; globe.update({ width: w, height: w }); }).observe(box);
  canvas.addEventListener("pointerdown", (e) => { drag = e.clientX; canvas.setPointerCapture(e.pointerId); run(); });
  canvas.addEventListener("pointermove", (e) => { if (drag !== null) { phi += (e.clientX - drag) / 120; drag = e.clientX; } });
  for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, () => (drag = null));
  button.setAttribute("aria-label", "Pause globe rotation");
  button.addEventListener("click", () => {
    paused = !paused;
    button.textContent = paused ? "Play" : "Pause";
    button.setAttribute("aria-label", (paused ? "Play" : "Pause") + " globe rotation");
    last = performance.now();
    run();
  });
  run();
}
