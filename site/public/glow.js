// The living light of the logo and of the line under the subtitle: the main menu's shader of the mod
// (tools/engine/dx11_glow.hlsl) in WebGL, with the numbers of UHD\menu.txt. A picture of light is
// drawn so that its rays brighten and dim each on its own, light runs along the line, the whole
// breathes and a soft gleam crosses it now and then. Without WebGL the still pictures stay.

const FRAG = `
precision highp float;
varying vec2 vUv;
uniform sampler2D uTex;
uniform vec4 gt;   // time, strength, width / height, the picture's own number
uniform vec4 gk;   // height in points of the game's frame, pace, grain, curve of the opacity
uniform vec4 gc;   // the nebula's colour, how much the light takes it on
uniform vec4 gm;   // gleam, its period, depth of the breath, how far an eddy carries the light
uniform vec4 gr;   // rays: centre, how much they play, light running along the streaks
float gh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(gh(i), gh(i + vec2(1, 0)), f.x), mix(gh(i + vec2(0, 1)), gh(i + vec2(1, 1)), f.x), f.y); }
float gf(vec2 p) { return gn(p) * 0.55 + gn(p * 2.03 + 5.2) * 0.3 + gn(p * 4.1 + 1.7) * 0.15; }
float gpot(vec2 p, float t) {
  return gn(p + vec2(t * 0.23, t * 0.11)) + 0.6 * gn(p * 1.37 + vec2(-t * 0.17, t * 0.21) + 9.1); }
vec2 gcurl(vec2 p, float t) {
  const float e = 0.08;
  float dy = gpot(p + vec2(0, e), t) - gpot(p - vec2(0, e), t);
  float dx = gpot(p + vec2(e, 0), t) - gpot(p - vec2(e, 0), t);
  return vec2(dy, -dx) / (2.0 * e) * 0.35; }
void main() {
  float t = gt.x * gk.y, aspect = max(gt.z, 0.01), seed = gt.w;
  float h = max(gk.x, 1.0);
  vec2 size = vec2(h * aspect, h);
  vec2 uv = vUv;
  vec2 pt = uv * size + seed * 37.0;
  vec2 move = gcurl(pt / 26.0, t * 0.55) * 26.0 * 0.55
            + gcurl(pt / 11.0 + 3.3, t * 0.9) * 11.0 * 0.3
            + gcurl(pt / 5.0 + 7.7, t * 1.4) * 5.0 * 0.15;
  vec4 c = texture2D(uTex, uv + move * gm.w / size);
  float grain = gf(vec2(pt.x / 9.0 - t * 0.8, pt.y / 3.0)) * 0.5 + gf(vec2(pt.x / 14.0 + t * 0.5, pt.y / 4.0 + 4.1)) * 0.5;
  grain = mix(1.0, 0.45 + 1.1 * grain, gk.z);
  float breath = 1.0 - gm.z + 2.0 * gm.z * gn(pt / 90.0 + vec2(t * 0.07, -t * 0.05));
  float run = fract(gt.x / max(gm.y, 0.5) + seed * 0.618) * 1.6 - 0.3;
  float across = (uv.x - run) * aspect + (uv.y - 0.5) * 0.35;
  breath *= 1.0 + gm.x * exp(-across * across / 0.18);
  if (gr.z > 0.0) {
    vec2 d = (uv - gr.xy) * size;
    float r = length(d);
    vec2 dir = d / max(r, 0.001);
    float ray = gn(dir * 6.5 + vec2(t * 0.21, -t * 0.13)) * 0.6 + gn(dir * 15.0 + vec2(-t * 0.37, t * 0.29) + 3.1) * 0.4;
    float wave = 0.5 + 0.5 * sin(r / 16.0 - t * 1.9 + 6.2832 * gn(dir * 3.0 + 7.7));
    breath *= mix(1.0, (0.3 + 1.4 * ray) * (0.7 + 0.6 * wave), gr.z * clamp(r / 30.0, 0.0, 1.0));
  }
  if (gr.w > 0.0) {
    float run2 = gn(vec2(pt.x / 34.0 - t * 1.1, pt.y / 8.0)) * 0.55 + gn(vec2(pt.x / 21.0 + t * 0.7, pt.y / 6.0 + 2.3)) * 0.45;
    breath *= mix(1.0, 0.35 + 1.5 * run2 * run2 * 1.6, gr.w);
  }
  float lum = max(c.r, max(c.g, c.b));
  float white = clamp((min(c.r, min(c.g, c.b)) - 0.55) / 0.45, 0.0, 1.0);
  vec3 toned = mix(gc.rgb * lum, vec3(lum), white);
  c.rgb = mix(c.rgb, toned, gc.a);
  float a = clamp(pow(clamp(c.a, 0.0, 1.0), max(gk.w, 0.1)) * gt.y * breath * grain, 0.0, 1.0);
  gl_FragColor = vec4(c.rgb * a, a);
}`;

const VERT = `
attribute vec2 aPos;
varying vec2 vUv;
void main() { vUv = vec2(aPos.x * 0.5 + 0.5, 0.5 - aPos.y * 0.5); gl_Position = vec4(aPos, 0.0, 1.0); }`;

// UHD\menu.txt: GlowPace, GlowGrain, GlowCurve; GlowGleam, GlowGleamPeriod, GlowBreath
const COMMON = { pace: 1, grain: 0.5, curve: 2, gleam: 0.8, period: 6, breath: 0.25 };

// One live light: img is its picture.
function start(canvas, img, set) {
  const gl = canvas.getContext("webgl", { premultipliedAlpha: true, alpha: true, antialias: false });
  if (!gl) return false;

  const shader = (type, text) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, text);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const prog = gl.createProgram();
  gl.attachShader(prog, shader(gl.VERTEX_SHADER, VERT));
  gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);

  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const pos = gl.getAttribLocation(prog, "aPos");
  gl.enableVertexAttribArray(pos);
  gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0);

  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);

  const u = (name) => gl.getUniformLocation(prog, name);
  gl.uniform4f(u("gc"), set.tone[0] / 255, set.tone[1] / 255, set.tone[2] / 255, 1);
  gl.uniform4f(u("gm"), COMMON.gleam, COMMON.period, COMMON.breath, set.swirl);
  gl.uniform4f(u("gr"), 0.5, 0.5, set.rays, set.run);
  const gt = u("gt"), gk = u("gk");

  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let seen = true;
  new IntersectionObserver((e) => { seen = e[0].isIntersecting; }).observe(canvas);

  const frame = (now) => {
    if (seen && !document.hidden && canvas.clientWidth) {
      const aspect = img.naturalWidth / img.naturalHeight;
      const w = Math.round(Math.min(canvas.clientWidth * Math.min(devicePixelRatio, 2), img.naturalWidth));
      const h = Math.round(w / aspect);
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
        gl.viewport(0, 0, w, h);
      }
      gl.uniform4f(gk, set.height, COMMON.pace, COMMON.grain, COMMON.curve);
      gl.uniform4f(gt, still ? 3 : now / 1000, set.strength, aspect, set.seed);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    if (!still) requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  return true;
}

// tone: the gas colour of the nebula behind (UHD\skies.txt). height: the picture's height in points of
// the game's frame. The rest: GlowLogo, GlowRays, GlowLogoSwirl; GlowSub, GlowSubRun, GlowSubSwirl.
export function liveGlow(tone) {
  const sets = {
    logo: { height: 357, strength: 0.8, swirl: 0, rays: 0.8, run: 0, seed: 1 },
    sub: { height: 80, strength: 1, swirl: 0, rays: 0, run: 0.8, seed: 2 },
  };
  for (const img of document.querySelectorAll("img[data-glow]")) {
    const go = () => {
      try {
        const canvas = document.createElement("canvas");
        canvas.className = img.className;
        canvas.setAttribute("aria-hidden", "true");
        if (start(canvas, img, { ...sets[img.dataset.glow], tone })) img.replaceWith(canvas);
      } catch (err) {
        console.warn("glow:", err.message);
      }
    };
    if (img.complete && img.naturalWidth) go();
    else img.addEventListener("load", go, { once: true });
  }
}
