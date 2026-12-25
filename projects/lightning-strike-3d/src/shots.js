// WHAT HAPPENS WHEN LIGHTNING STRIKES A HUMAN? : Deep Dive 3D shot list
import * as THREE from 'three';
import { ctx, W, H, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import { camera } from './core/engine.js';
import { Human } from './core/human.js';
import * as SETS from './core/sets.js';
import { label, pill, warning, blackout } from './core/look2d.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const lerpV = (a, b, k) => a.clone().lerp(b, k);
function screen(p, cam) { const v = p.clone().project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; }

export function buildShots(E) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
  const cam = camera(30);
  const KLOOK = { aperture: 0.003, maxblur: 0.01, bloom: 0.35 },
        XLOOK = { aperture: 0.0018, bloom: 0.7, bloomThreshold: 0.35, vignette: 0.45 };

  // ── 3D Worlds ─────────────────────────────────────────────────────────
  const K = SETS.kitchen(E), hero = new Human({}); hero.group.position.set(0.1, 0, -0.6); K.scene.add(hero.group);
  const X = SETS.xrayStage(E), xh = new Human({}), xmat = SETS.xrayMaterial(); xh.setBodyMaterial(xmat);
  const I = SETS.insides(); xh.spine.add(I.group); X.scene.add(xh.group);

  const CYAN = new THREE.Color('#4FD1E8'), RED = new THREE.Color('#FF3B3B'), GOLD = new THREE.Color('#FFD43B'), WHITE = new THREE.Color('#FFFFFF');
  const chest = (h, k) => h.parts[0].scale.set(1 + 0.04 * k, 1 + 0.015 * k, 1 + 0.1 * k);
  const lungs = (k) => I.lungs.forEach((l) => l.scale.set(1 + 0.14 * k, 1 + 0.12 * k, 1 + 0.14 * k));
  const reset = () => { hero.pose({}); chest(hero, 0); xh.pose({}); chest(xh, 0); lungs(0); xmat.uniforms.uCol.value.copy(CYAN); };
  const kitchenRender = (focus, extra = {}) => E.render(K.scene, cam, { ...KLOOK, focus, ...extra });
  const FACE = V3(0.1, 1.68, -0.6);

  // ── SHOT 1 · 300 MILLION VOLTS: Direct lightning strike arc ──
  { const st = cut(0);
    add({ id: 'S01', at: st, note: 'lightning strike flash: 300 million volts arc', draw(lt, d, t, blit) {
      reset();
      const flash = Math.sin(lt * 40) > 0 ? 1 : 0;
      const k = eo(seg(lt, 0.1, 1.5));
      hero.pose({
        head: [12 * flash, -4 * flash, 0],
        spine: [6 * flash, 0, 0],
        lid: flash ? -0.4 : 0.2,
        shL: [15 * flash, 0, 20 * flash],
        shR: [15 * flash, 0, 20 * flash]
      });
      cam.position.copy(lerpV(V3(0.42, 1.74, 0.55), V3(0.22, 1.68, 0.12), eio(lt / d)));
      cam.lookAt(FACE);
      kitchenRender(cam.position.distanceTo(FACE), { bloom: 0.3 + 0.6 * flash, exposure: 0.9 + 1.2 * flash });
      blit();
      pill('300,000,000 VOLTS! ⚡', 540, 360, eob(seg(lt, 0.15, 0.45)), '#FFD43B', 'rgba(12,14,20,0.9)', 72);
    } });
    cue(st + 0.05, 'whoosh');
    cue(st + 0.2, 'slam', { gain: 0.9 });
    cue(st + 0.4, 'alarm', { dur: 2.0, gain: 0.7 });
  }

  // ── SHOT 2 · 50,000°F FLASH HEAT: 5x hotter than the sun ──
  { const st = cut(1);
    add({ id: 'S02', at: st, note: 'heat wave: 50,000 degrees flash heat', draw(lt, d, t, blit) {
      reset();
      const wave = Math.sin(lt * 12) * 0.05;
      hero.pose({ head: [-6, 6 + wave * 40, 0], lid: -0.3, shL: [10, 0, 12], shR: [10, 0, 12] });
      const a = lerp(0.65, 0.15, eio(lt / d));
      cam.position.set(0.1 + Math.sin(a) * 2.1, 1.52, -0.6 + Math.cos(a) * 2.1);
      cam.lookAt(0.1, 1.38, -0.6);
      kitchenRender(2.1, { warm: 0.8, bloom: 0.5 });
      blit();
      pill('50,000°F / 5X SUN TEMP! 🔥', 540, 1200, eob(seg(lt, 0.1, 0.38)), '#FF5A5A', 'rgba(12,14,20,0.9)', 70);
    } });
    cue(st, 'whoosh');
    cue(st + 0.2, 'sizzle', { dur: 2.5, gain: 0.8 });
  }

  // ── SHOT 3 · FLASH-BOIL SWEAT: Instant steam expansion ──
  { const st = cut(2);
    add({ id: 'S03', at: st, note: 'skin moisture flash boils into steam', draw(lt, d, t, blit) {
      reset();
      hero.pose({ head: [8, -4, 0], lid: 0.4 });
      cam.position.copy(lerpV(V3(0.35, 1.7, 0.38), V3(0.18, 1.66, 0.1), eio(lt / d)));
      cam.lookAt(FACE);
      kitchenRender(cam.position.distanceTo(FACE), { bloom: 0.6 });
      blit();
      pill('FLASH-BOILS TO STEAM 💨', 540, 360, eob(seg(lt, 0.15, 0.4)), '#C9D6DD', 'rgba(12,14,20,0.85)', 68);
    } });
    cue(st, 'whoosh');
    cue(st + 0.15, 'sizzle', { dur: 1.8, gain: 0.7 });
  }

  // ── SHOT 4 · EXPLOSIVE VAPOR BLAST: Clothes shredded ──
  { const st = cut(3);
    add({ id: 'S04', at: st, note: 'explosive steam blast shreds clothes and shoes', draw(lt, d, t, blit) {
      reset();
      const blast = Math.sin(lt * 15) * 0.08;
      hero.pose({
        spine: [8 * blast, 0, 0],
        head: [-14 * blast, 0, 0],
        shL: [35, 0, 50],
        shR: [35, 0, 50],
        lid: -0.4
      });
      cam.position.copy(lerpV(V3(-0.1, 1.45, 1.6), V3(0.05, 1.4, 1.1), eio(lt / d)));
      cam.lookAt(0.1, 1.3, -0.6);
      kitchenRender(cam.position.distanceTo(V3(0.1, 1.3, -0.6)), { bloom: 0.8 });
      blit();
      pill('EXPLOSIVE VAPOR BLAST! 💥', 540, 1180, eob(seg(lt, 0.15, 0.45)), '#FFD43B', 'rgba(12,14,20,0.9)', 72);
    } });
    cue(st, 'slam', { gain: 0.95 });
    cue(st + 0.2, 'whoosh');
  }

  // ── SHOT 5 · CARDIAC ARREST: Heart stops completely ──
  { const st = cut(4);
    add({ id: 'S05', at: st, note: 'cyan x-ray: massive electric shock stops heart', draw(lt, d, t, blit) {
      reset();
      xmat.uniforms.uCol.value.copy(CYAN).lerp(RED, clamp(lt / 0.5));
      I.heart.scale.setScalar(1.0); // flatline: no beating
      I.heart.material.emissiveIntensity = 0.8;
      xh.pose({ head: [10, 0, 0], lid: 0.5 });
      const H0 = V3(0.025, 1.41, 0.07);
      cam.position.copy(lerpV(V3(0.3, 1.48, 0.7), V3(0.12, 1.44, 0.42), eio(lt / d)));
      cam.lookAt(H0);
      E.render(X.scene, cam, { ...XLOOK, bloom: 0.85, focus: cam.position.distanceTo(H0), aperture: 0.0035 });
      blit();
      pill('HEART STOPS! ⚡💔', 540, 360, eob(seg(lt, 0.18, 0.45)), '#FF3B3B', 'rgba(12,14,20,0.9)', 74);
    } });
    cue(st, 'whoosh');
    cue(st + 0.2, 'thud', { gain: 0.85 });
    cue(st + 0.4, 'alarm', { dur: 2.2, gain: 0.8 });
  }

  // ── SHOT 6 · CAPILLARIES RUPTURE: Blood forced into skin ──
  { const st = cut(5);
    add({ id: 'S06', at: st, note: 'microscopic view: blood forced out of capillaries', draw(lt, d, t, blit) {
      reset();
      xmat.uniforms.uCol.value.copy(RED);
      xh.pose({ head: [-4, 15, 0], lid: 0.6 });
      const ARM = V3(0.35, 1.35, 0.05);
      cam.position.copy(lerpV(V3(0.7, 1.45, 0.6), V3(0.48, 1.38, 0.35), eio(lt / d)));
      cam.lookAt(ARM);
      E.render(X.scene, cam, { ...XLOOK, bloom: 0.75, focus: cam.position.distanceTo(ARM), aperture: 0.003 });
      blit();
      const [lx, ly] = screen(ARM, cam);
      label('CAPILLARY RUPTURE', 780, 520, lx, ly, eob(seg(lt, 0.2, 0.45)));
    } });
    cue(st, 'slide', { dur: 1.8, gain: 0.6 });
    cue(st + 0.3, 'pop', { gain: 0.7 });
  }

  // ── SHOT 7 · LICHTENBERG FIGURES: Fractal electrical branch scars ──
  { const st = cut(6);
    add({ id: 'S07', at: st, note: 'permanent branching fractal scars on chest and arms', draw(lt, d, t, blit) {
      reset();
      const p = 0.5 + 0.5 * Math.sin(lt * 8);
      xmat.uniforms.uCol.value.copy(RED).lerp(GOLD, 0.35 + 0.25 * p);
      xh.pose({ head: [6, -8, 0], spine: [4, 0, 0], lid: 0.3 });
      chest(xh, 1.1);
      cam.position.copy(lerpV(V3(-0.35, 1.5, 1.5), V3(-0.12, 1.45, 0.95), eio(lt / d)));
      cam.lookAt(0, 1.36, 0);
      E.render(X.scene, cam, { ...XLOOK, bloom: 0.85, focus: cam.position.distanceTo(V3(0, 1.36, 0)) });
      blit();
      pill('LICHTENBERG FIGURES ⚡🌿', 540, 1180, eob(seg(lt, 0.2, 0.5)), '#FFD43B', 'rgba(12,14,20,0.9)', 72);
    } });
    cue(st, 'whoosh');
    cue(st + 0.2, 'sparkle', { gain: 0.8 });
  }

  // ── SHOT 8 · RESOLUTION: Indoors safe, stay away from storms ──
  { const st = cut(7);
    add({ id: 'S08', at: st, note: 'hero safe indoors, look at camera, warning sign', draw(lt, d, t, blit) {
      reset();
      hero.pose({ head: [-2, 0, 0], lid: -0.1, look: [0, 0] });
      chest(hero, 0.4);
      cam.position.copy(lerpV(V3(0.0, 1.64, 0.95), V3(0.05, 1.65, 0.58), eio(lt / d)));
      cam.lookAt(0.1, 1.62, -0.6);
      kitchenRender(cam.position.distanceTo(FACE));
      blit();
      pill('NEVER STAY OUTSIDE! 🏠⚡', 540, 1180, eob(seg(lt, 0.25, 0.55)), '#7CF29A', 'rgba(12,14,20,0.85)', 74);
    } });
    cue(st, 'whoosh');
    cue(st + 0.2, 'sparkle', { gain: 0.7 });
  }

  return { shots: S, cues: CUES };
}
