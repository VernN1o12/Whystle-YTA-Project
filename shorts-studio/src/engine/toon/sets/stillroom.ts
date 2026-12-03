// A dark study frozen mid-second: a tall window throwing one hard warm shaft across suspended dust,
// a desk with a mug caught mid-fall, droplets hanging in the air, and a stopped wall clock.
// Phase 0 = the room as it was; phase 1 = the light dies (the "black screen"); phase 2 = the photon streak.
// All materials are unique to this set, so the phase can dim them without touching another world.

import * as THREE from "three";
import { Batch, lam } from "../../bridge/build";
import { ctex, rep } from "../../bridge/paint";
import { NOINK } from "../../bridge/ink";
import { addBox, addCyl, bookStack } from "../props";
import type { SetHandle } from "../types";

const plaster = () =>
  ctex("stillPlaster", 1024, 1024, (g, r) => {
    g.fillStyle = "#6a5e53";
    g.fillRect(0, 0, 1024, 1024);
    for (let i = 0; i < 2200; i++) {
      const x = r() * 1024, y = r() * 1024, rx = 12 + r() * 70, ry = 8 + r() * 30;
      g.fillStyle = r() < 0.5 ? `rgba(224,208,186,${0.02 + r() * 0.04})` : `rgba(48,40,36,${0.02 + r() * 0.05})`;
      g.beginPath();
      g.ellipse(x, y, rx, ry, r() * Math.PI, 0, Math.PI * 2);
      g.fill();
    }
    for (let i = 0; i < 700; i++) {
      const x = r() * 1024, y = r() * 1024, l = 18 + r() * 60;
      g.strokeStyle = `rgba(230,216,196,${0.015 + r() * 0.03})`;
      g.lineWidth = 1 + r() * 2;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + l * 0.2, y + l);
      g.stroke();
    }
  });

const boards = () =>
  ctex("stillBoards", 1024, 1024, (g, r) => {
    const COLS = ["#5b4634", "#523e2e", "#634c38", "#4a382a", "#584333"];
    const bh = 128;
    for (let i = 0; i < 8; i++) {
      const y = i * bh;
      g.fillStyle = COLS[i % COLS.length];
      g.fillRect(0, y, 1024, bh);
      for (let k = 0; k < 24; k++) {
        const gy = y + 6 + r() * (bh - 12);
        g.strokeStyle = r() < 0.5 ? `rgba(30,20,14,${0.05 + r() * 0.06})` : `rgba(214,184,150,${0.02 + r() * 0.04})`;
        g.lineWidth = 1 + r() * 2;
        g.beginPath();
        g.moveTo(-20, gy);
        g.bezierCurveTo(300, gy + (r() - 0.5) * 8, 700, gy + (r() - 0.5) * 8, 1044, gy + (r() - 0.5) * 5);
        g.stroke();
      }
      g.fillStyle = "rgba(24,16,12,0.4)";
      g.fillRect(0, y + bh - 3, 1024, 3);
      const jx = (i * 331 + 90) % 1024;
      g.fillRect(jx, y, 3, bh);
    }
    for (let i = 0; i < 7000; i++) {
      g.fillStyle = `rgba(235,214,186,${0.008 + r() * 0.014})`;
      g.fillRect(r() * 1024, r() * 1024, 2, 1);
    }
  });

const rugTex = () =>
  ctex("stillRug", 512, 512, (g, r) => {
    g.fillStyle = "#43302e";
    g.fillRect(0, 0, 512, 512);
    g.strokeStyle = "#8a5a3a";
    g.lineWidth = 22;
    g.strokeRect(11, 11, 490, 490);
    g.strokeStyle = "#b08a4a";
    g.lineWidth = 5;
    g.strokeRect(30, 30, 452, 452);
    g.fillStyle = "rgba(176,138,74,0.25)";
    for (let y = 70; y < 460; y += 90) {
      for (let x = 70; x < 460; x += 90) {
        g.beginPath();
        g.moveTo(x, y - 22);
        g.lineTo(x + 22, y);
        g.lineTo(x, y + 22);
        g.lineTo(x - 22, y);
        g.closePath();
        g.fill();
      }
    }
    for (let i = 0; i < 3800; i++) {
      g.fillStyle = `rgba(235,205,170,${0.012 + r() * 0.02})`;
      g.fillRect(r() * 512, r() * 512, 2, 1);
    }
  });

const gardenGlass = () =>
  ctex("stillWindow", 512, 640, (g, r) => {
    const sky = g.createLinearGradient(0, 0, 0, 640);
    sky.addColorStop(0, "#232a4a");
    sky.addColorStop(0.55, "#3b3f5c");
    sky.addColorStop(0.8, "#6a5560");
    sky.addColorStop(1, "#8a6247");
    g.fillStyle = sky;
    g.fillRect(0, 0, 512, 640);
    g.fillStyle = "#e8c37a";
    g.beginPath();
    g.arc(392, 150, 34, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "rgba(232,195,122,0.18)";
    g.beginPath();
    g.arc(392, 150, 86, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "#171a24";
    for (const [x, y, w, h] of [[0, 470, 170, 170], [150, 500, 130, 140], [350, 480, 162, 160]] as [number, number, number, number][]) {
      g.fillRect(x, y, w, h);
      g.fillStyle = "#22252f";
      g.fillRect(x + 16, y + 26, 26, 30);
      g.fillStyle = "#171a24";
    }
    g.fillStyle = "#e8b45c";
    for (let i = 0; i < 14; i++) {
      g.fillRect(20 + r() * 470, 500 + r() * 110, 5 + r() * 6, 4);
    }
    for (let i = 0; i < 900; i++) {
      g.fillStyle = `rgba(255,246,224,${0.02 + r() * 0.04})`;
      g.fillRect(r() * 512, r() * 640, 2, 1);
    }
  });

const beamTex = () =>
  ctex("stillBeam", 512, 256, (g) => {
    g.clearRect(0, 0, 512, 256);
    for (let y = 0; y < 256; y += 2) {
      const vy = Math.sin((y / 256) * Math.PI);
      for (let x = 0; x < 512; x += 4) {
        const u = x / 512;
        const a = 0.34 * vy * vy * (1 - u) * (1 - u) * (0.7 + 0.3 * Math.sin(x * 0.05));
        if (a <= 0.002) continue;
        g.fillStyle = `rgba(255,231,180,${a.toFixed(4)})`;
        g.fillRect(x, y, 4, 2);
      }
    }
  });

const glowTex = () =>
  ctex("stillGlow", 256, 256, (g) => {
    const gr = g.createRadialGradient(128, 128, 4, 128, 128, 126);
    gr.addColorStop(0, "rgba(255,244,214,0.95)");
    gr.addColorStop(0.35, "rgba(255,226,168,0.4)");
    gr.addColorStop(1, "rgba(255,214,150,0)");
    g.fillStyle = gr;
    g.fillRect(0, 0, 256, 256);
  });

const trailTex = () =>
  ctex("stillTrail", 512, 96, (g) => {
    const gr = g.createLinearGradient(0, 0, 512, 0);
    gr.addColorStop(0, "rgba(255,240,205,0)");
    gr.addColorStop(0.55, "rgba(255,240,205,0.30)");
    gr.addColorStop(0.88, "rgba(255,250,232,0.62)");
    gr.addColorStop(0.98, "rgba(255,252,240,0.18)");
    gr.addColorStop(1, "rgba(255,252,240,0)");
    g.fillStyle = gr;
    g.fillRect(0, 0, 512, 96);
    const core = g.createLinearGradient(0, 0, 512, 0);
    core.addColorStop(0, "rgba(255,252,240,0)");
    core.addColorStop(0.55, "rgba(255,252,240,0.22)");
    core.addColorStop(0.90, "rgba(255,255,250,0.85)");
    core.addColorStop(1, "rgba(255,255,250,0)");
    g.fillStyle = core;
    g.fillRect(0, 43, 512, 10);
    // soften the top and bottom edges so the streak has no rectangle border
    const fade = g.createLinearGradient(0, 0, 0, 96);
    fade.addColorStop(0, "rgba(0,0,0,1)");
    fade.addColorStop(0.28, "rgba(0,0,0,0)");
    fade.addColorStop(0.72, "rgba(0,0,0,0)");
    fade.addColorStop(1, "rgba(0,0,0,1)");
    g.globalCompositeOperation = "destination-out";
    g.fillStyle = fade;
    g.fillRect(0, 0, 512, 96);
    g.globalCompositeOperation = "source-over";
  });

const clockFace = () =>
  ctex("stillClock", 512, 512, (g) => {
    g.clearRect(0, 0, 512, 512);
    g.fillStyle = "#141019";
    g.beginPath();
    g.arc(256, 256, 250, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "#efe2c6";
    g.beginPath();
    g.arc(256, 256, 222, 0, Math.PI * 2);
    g.fill();
    g.strokeStyle = "#2a2028";
    g.lineWidth = 6;
    g.beginPath();
    g.arc(256, 256, 222, 0, Math.PI * 2);
    g.stroke();
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
      const r0 = i % 3 === 0 ? 168 : 188, r1 = 210;
      g.strokeStyle = "#2a2028";
      g.lineWidth = i % 3 === 0 ? 12 : 7;
      g.beginPath();
      g.moveTo(256 + Math.cos(a) * r0, 256 + Math.sin(a) * r0);
      g.lineTo(256 + Math.cos(a) * r1, 256 + Math.sin(a) * r1);
      g.stroke();
    }
    // hour hand at ten, minute hand at two, second hand stopped at seven
    g.strokeStyle = "#2a2028";
    g.lineWidth = 20;
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(256, 256);
    g.lineTo(256 + Math.cos(Math.PI * 2 * (10 / 12) - Math.PI / 2) * 120, 256 + Math.sin(Math.PI * 2 * (10 / 12) - Math.PI / 2) * 120);
    g.stroke();
    g.lineWidth = 14;
    g.beginPath();
    g.moveTo(256, 256);
    g.lineTo(256 + Math.cos(Math.PI * 2 * (2 / 12) - Math.PI / 2) * 176, 256 + Math.sin(Math.PI * 2 * (2 / 12) - Math.PI / 2) * 176);
    g.stroke();
    g.strokeStyle = "#b53a30";
    g.lineWidth = 7;
    g.beginPath();
    g.moveTo(256, 256);
    g.lineTo(256 + Math.cos(Math.PI * 2 * (7 / 12) - Math.PI / 2) * 196, 256 + Math.sin(Math.PI * 2 * (7 / 12) - Math.PI / 2) * 196);
    g.stroke();
    g.fillStyle = "#b53a30";
    g.beginPath();
    g.arc(256, 256, 14, 0, Math.PI * 2);
    g.fill();
  });

const lightCard = () =>
  ctex("stillLightCard", 640, 920, (g) => {
    g.fillStyle = "#efe5cf";
    g.fillRect(0, 0, 640, 920);
    g.strokeStyle = "#2a2028";
    g.lineWidth = 14;
    g.strokeRect(14, 14, 612, 892);
    g.fillStyle = "#2a2028";
    g.font = "700 46px Georgia, serif";
    g.textAlign = "center";
    g.fillText("LIGHT IN A ROOM", 320, 100);
    g.fillStyle = "#b53a30";
    g.fillRect(120, 126, 400, 5);
    g.fillStyle = "#2a2028";
    g.font = "700 132px Georgia, serif";
    g.fillText("300,000", 320, 300);
    g.font = "600 42px Georgia, serif";
    g.fillText("kilometres per second", 320, 360);
    g.strokeStyle = "#2a2028";
    g.lineWidth = 5;
    g.beginPath();
    g.moveTo(70, 420);
    g.lineTo(570, 420);
    g.stroke();
    g.fillStyle = "#2a2028";
    g.font = "700 54px Georgia, serif";
    g.fillText("ONE NANOSECOND", 320, 510);
    g.fillStyle = "#b53a30";
    g.font = "700 84px Georgia, serif";
    g.fillText("= 30 CM", 320, 610);
    // a ruler under the label
    g.strokeStyle = "#2a2028";
    g.lineWidth = 6;
    g.beginPath();
    g.moveTo(90, 740);
    g.lineTo(550, 740);
    g.stroke();
    for (let i = 0; i <= 10; i++) {
      const x = 90 + i * 46;
      g.lineWidth = i % 5 === 0 ? 6 : 3;
      g.beginPath();
      g.moveTo(x, 700);
      g.lineTo(x, 740);
      g.stroke();
    }
    g.fillStyle = "#5a4a40";
    g.font = "500 34px Georgia, serif";
    g.fillText("one billionth of a second", 320, 820);
  });

export const buildStillRoom = (): SetHandle => {
  const root = new THREE.Group();
  const room = new THREE.Group();
  root.add(room);

  const dims: { mat: THREE.MeshBasicMaterial | THREE.MeshLambertMaterial; base: THREE.Color }[] = [];
  const track = <T extends THREE.MeshBasicMaterial | THREE.MeshLambertMaterial>(m: T): T => {
    dims.push({ mat: m, base: m.color.clone() });
    return m;
  };

  const M = {
    floor: track(lam("stillFloor", () => ({ map: rep(boards(), 3, 3) }))),
    wall: track(lam("stillWall", () => ({ map: rep(plaster(), 2.2, 1.4), color: "#d8cab9" }))),
    ceiling: track(lam("stillCeiling", () => ({ color: "#3a3038" }))),
    wood: track(lam("stillWood", () => ({ color: "#6b4a30" }))),
    woodDark: track(lam("stillWoodDark", () => ({ color: "#46301f" }))),
    brass: track(lam("stillBrass", () => ({ color: "#c9a24a" }))),
    paper: track(lam("stillPaper", () => ({ color: "#e9dfc9" }))),
    rug: track(lam("stillRugMat", () => ({ map: rugTex() }))),
    mug: track(lam("stillMug", () => ({ color: "#b5573f" }))),
    mugRim: track(lam("stillMugRim", () => ({ color: "#e8dcc6" }))),
    bookA: track(lam("stillBookA", () => ({ color: "#7d3a44" }))),
    bookB: track(lam("stillBookB", () => ({ color: "#3f5f8c" }))),
    bookC: track(lam("stillBookC", () => ({ color: "#556b3c" }))),
  };

  const b = new Batch();

  // ---- shell ----
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), M.floor);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, 0.6);
  floor.receiveShadow = true;
  room.add(floor);

  const back = new THREE.Mesh(new THREE.PlaneGeometry(9, 3.4), M.wall);
  back.position.set(0, 1.7, -2.92);
  back.receiveShadow = true;
  room.add(back);

  const left = new THREE.Mesh(new THREE.PlaneGeometry(9, 3.4), M.wall);
  left.rotation.y = Math.PI / 2;
  left.position.set(-3.0, 1.7, 0.6);
  left.receiveShadow = true;
  room.add(left);

  const right = new THREE.Mesh(new THREE.PlaneGeometry(9, 3.4), M.wall);
  right.rotation.y = -Math.PI / 2;
  right.position.set(3.0, 1.7, 0.6);
  right.receiveShadow = true;
  room.add(right);

  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), M.ceiling);
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(0, 3.35, 0.6);
  room.add(ceiling);

  addBox(b, M.woodDark, 0, 0, -2.86, 9, 0.16, 0.12);
  addBox(b, M.woodDark, -2.94, 0, 0.6, 0.12, 0.16, 9);

  // ---- window on the left wall ----
  const glassMat = track(
    new THREE.MeshBasicMaterial({ map: gardenGlass(), color: new THREE.Color(1.18, 1.12, 1.02) }),
  ) as THREE.MeshBasicMaterial;
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(1.78, 1.86), glassMat);
  pane.rotation.y = Math.PI / 2;
  pane.position.set(-2.955, 1.72, 0.1);
  room.add(pane);

  // frame + mullions + sill
  addBox(b, M.wood, -2.92, 0.72, 0.1, 0.2, 0.08, 2.06);
  addBox(b, M.wood, -2.92, 2.62, 0.1, 0.2, 0.12, 2.06);
  addBox(b, M.wood, -2.92, 0.72, -0.94, 0.2, 2.02, 0.1);
  addBox(b, M.wood, -2.92, 0.72, 1.14, 0.2, 2.02, 0.1);
  addBox(b, M.wood, -2.9, 0.74, 0.1, 0.1, 1.94, 0.05);
  addBox(b, M.wood, -2.9, 1.7, 0.1, 0.1, 0.05, 1.94);
  addBox(b, M.wood, -2.84, 0.66, 0.1, 0.34, 0.07, 2.2);

  // the shaft: one soft plane from the window across the room, plus a pool on the floor
  const beamMat = track(
    new THREE.MeshBasicMaterial({
      map: beamTex(), transparent: true, opacity: 0.55, depthWrite: false,
      blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    }),
  ) as THREE.MeshBasicMaterial;
  const beam = new THREE.Mesh(new THREE.PlaneGeometry(3.5, 1.5), beamMat);
  beam.position.set(-1.05, 1.25, -1.05);
  beam.rotation.z = -0.48;
  beam.renderOrder = 2;
  room.add(beam);

  const poolMat = track(
    new THREE.MeshBasicMaterial({
      map: glowTex(), transparent: true, opacity: 0.4, depthWrite: false,
      blending: THREE.AdditiveBlending, fog: false,
    }),
  ) as THREE.MeshBasicMaterial;
  const pool = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.2), poolMat);
  pool.rotation.x = -Math.PI / 2;
  pool.rotation.z = -0.35;
  pool.position.set(0.05, 0.015, -0.35);
  room.add(pool);

  // ---- desk against the back wall, on the right ----
  addBox(b, M.wood, 1.45, 0.75, -2.35, 1.62, 0.06, 0.64);
  for (const [dx, dz] of [[-0.7, -0.24], [0.7, -0.24], [-0.7, 0.24], [0.7, 0.24]] as [number, number][]) {
    addBox(b, M.woodDark, 1.45 + dx, 0, -2.35 + dz, 0.07, 0.75, 0.07);
  }
  addBox(b, M.wood, 1.45, 0.2, -2.62, 1.4, 0.42, 0.05);
  addBox(b, M.paper, 1.06, 0.81, -2.33, 0.3, 0.012, 0.22);
  addBox(b, M.paper, 1.14, 0.822, -2.31, 0.26, 0.012, 0.2);
  bookStack(b, [M.bookA, M.bookB, M.bookC], 1.82, 0.81, -2.38, 0.9);
  addBox(b, M.woodDark, 1.36, 0.822, -2.2, 0.16, 0.012, 0.016);

  // desk lamp, the one practical: brass stem, dark shade, warm glow card
  addCyl(b, M.brass, 2.12, 0.81, -2.55, 0.09, 0.03, 20);
  addCyl(b, M.brass, 2.12, 0.84, -2.55, 0.014, 0.34, 10);
  addCyl(b, M.woodDark, 2.12, 1.16, -2.55, 0.13, 0.11, 22);
  const lampGlowMat = track(
    new THREE.MeshBasicMaterial({
      map: glowTex(), transparent: true, opacity: 0.5, depthWrite: false,
      blending: THREE.AdditiveBlending, fog: false,
    }),
  ) as THREE.MeshBasicMaterial;
  const lampGlow = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.8), lampGlowMat);
  lampGlow.position.set(2.12, 1.1, -2.48);
  room.add(lampGlow);

  // ---- chair, pushed back from the desk (kept out of the mug sightline) ----
  addBox(b, M.wood, 1.95, 0.45, -1.38, 0.46, 0.05, 0.44);
  for (const [dx, dz] of [[-0.19, -0.18], [0.19, -0.18], [-0.19, 0.18], [0.19, 0.18]] as [number, number][]) {
    addBox(b, M.woodDark, 1.95 + dx, 0, -1.38 + dz, 0.045, 0.45, 0.045);
  }
  addBox(b, M.woodDark, 1.95, 0.5, -1.58, 0.46, 0.05, 0.04);
  addBox(b, M.wood, 1.95, 0.55, -1.59, 0.44, 0.42, 0.04);
  addBox(b, M.wood, 1.95, 0.84, -1.59, 0.42, 0.04, 0.05);

  // rug under the desk
  const rugMesh = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 1.7), M.rug);
  rugMesh.rotation.x = -Math.PI / 2;
  rugMesh.position.set(1.1, 0.008, -1.55);
  room.add(rugMesh);

  // ---- the mug caught mid-fall, with frozen droplets ----
  const mugGroup = new THREE.Group();
  mugGroup.position.set(0.70, 0.98, -1.72);
  mugGroup.rotation.set(0.12, 0.45, 1.72);
  const mugBody = new THREE.Mesh(new THREE.CylinderGeometry(0.076, 0.066, 0.115, 22, 1, true), M.mug);
  mugGroup.add(mugBody);
  const mugBase = new THREE.Mesh(new THREE.CircleGeometry(0.066, 22), M.mug);
  mugBase.rotation.x = Math.PI / 2;
  mugBase.position.y = -0.0565;
  mugGroup.add(mugBase);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.076, 0.008, 8, 22), M.mugRim);
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.057;
  mugGroup.add(rim);
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.074, 24), new THREE.MeshBasicMaterial({ color: "#2b1710", side: THREE.DoubleSide }));
  coffee.rotation.x = -Math.PI / 2;
  coffee.position.y = 0.022;
  mugGroup.add(coffee);
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.013, 8, 16, Math.PI * 1.4), M.mug);
  handle.rotation.set(0, Math.PI / 2, Math.PI * 0.25);
  handle.position.set(0.078, 0.0, 0.0);
  mugGroup.add(handle);
  room.add(mugGroup);

  const dropletMat = new THREE.MeshBasicMaterial({ color: "#5e3620" });
  const drop = new Batch();
  // the pour: a ribbon of coffee frozen as it leaves the tipped mug, thinning into detached drops
  const drips: [number, number, number, number][] = [];
  for (let i = 0; i < 15; i++) {
    const u = i / 14;
    drips.push([
      0.635 - 0.20 * u,
      0.965 - 0.05 * u - 0.095 * u * u,
      -1.73 + 0.01 * Math.sin(u * Math.PI),
      0.011 * (1 - 0.6 * u),
    ]);
  }
  drips.push([0.425, 0.806, -1.72, 0.008]);
  drips.push([0.402, 0.782, -1.71, 0.006]);
  drips.push([0.462, 0.884, -1.74, 0.005]);
  for (const [x, y, z, r] of drips) {
    const g = new THREE.SphereGeometry(r, 10, 8);
    g.translate(x, y, z);
    drop.add(g, dropletMat);
  }
  drop.build(room, false);

  // a small glint on the highest droplet so the shot has one spark of light
  const glint = new THREE.Mesh(new THREE.SphereGeometry(0.005, 6, 5), new THREE.MeshBasicMaterial({ color: "#fff3d8" }));
  glint.position.set(0.404, 0.784, -1.708);
  room.add(glint);

  // ---- wall clock, stopped ----
  const clockMat = track(new THREE.MeshBasicMaterial({ map: clockFace(), transparent: true, fog: false })) as THREE.MeshBasicMaterial;
  const clock = new THREE.Mesh(new THREE.CircleGeometry(0.29, 40), clockMat);
  clock.position.set(2.1, 2.33, -2.9);
  room.add(clock);
  const clockRim = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.016, 8, 40), M.brass);
  clockRim.position.copy(clock.position);
  room.add(clockRim);

  // ---- the light card on the back wall ----
  const cardMat = track(new THREE.MeshBasicMaterial({ map: lightCard(), fog: false })) as THREE.MeshBasicMaterial;
  const card = new THREE.Mesh(new THREE.PlaneGeometry(0.46, 0.66), cardMat);
  card.position.set(-0.62, 1.72, -2.9);
  room.add(card);
  for (const [x, y, w, h] of [[-0.62, 1.36, 0.54, 0.03], [-0.62, 2.08, 0.54, 0.03], [-0.88, 1.36, 0.03, 0.75], [-0.36, 1.36, 0.03, 0.75]] as [number, number, number, number][]) {
    addBox(b, M.woodDark, x, y, -2.905, w, h, 0.03);
  }

  // a soft painted wash of window light on the wall behind the mug: the shaft the wide shots imply
  const washMat = track(
    new THREE.MeshBasicMaterial({
      map: glowTex(), color: new THREE.Color("#ffd9a4"), transparent: true, opacity: 0.36,
      depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    }),
  ) as THREE.MeshBasicMaterial;
  const wash = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 2.5), washMat);
  wash.position.set(0.95, 1.25, -2.885);
  room.add(wash);

  // ---- suspended dust ----
  const dustGeom = new THREE.SphereGeometry(1, 6, 5);
  const dustMat = new THREE.MeshBasicMaterial({ color: "#ffdfae", transparent: true, opacity: 0.9, fog: false });
  const dust = new THREE.InstancedMesh(dustGeom, dustMat, 130);
  const m4 = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const s3 = new THREE.Vector3();
  const p3 = new THREE.Vector3();
  for (let i = 0; i < 130; i++) {
    const u = (i * 0.6180339887) % 1;
    const v = (i * 0.3819660113) % 1;
    const rr = 0.0016 + ((i * 37) % 11) * 0.0006;
    p3.set(-2.7 + 3.9 * u + (v - 0.5) * 0.5, Math.max(0.18, 2.3 - 2.05 * u + (v - 0.5) * 0.6), -2.55 + 1.1 * v);
    s3.setScalar(rr);
    m4.compose(p3, q, s3);
    dust.setMatrixAt(i, m4);
  }
  dust.instanceMatrix.needsUpdate = true;
  room.add(dust);

  // a brighter drift of motes around the frozen mug, so the close-ups have air in them
  const moteMat = new THREE.MeshBasicMaterial({ color: "#fff0cc", transparent: true, opacity: 1, fog: false });
  const motes = new THREE.InstancedMesh(dustGeom, moteMat, 26);
  for (let i = 0; i < 26; i++) {
    const u = (i * 0.7548776662) % 1;
    const v = (i * 0.5698402910) % 1;
    const w = (i * 0.3183098862) % 1;
    p3.set(-0.20 + 0.95 * u, 0.42 + 1.05 * v, -1.98 + 0.5 * w);
    s3.setScalar(0.0014 + ((i * 13) % 8) * 0.0004);
    m4.compose(p3, q, s3);
    motes.setMatrixAt(i, m4);
  }
  motes.instanceMatrix.needsUpdate = true;
  room.add(motes);

  // ---- the spark (phase 1 only) ----
  const sparkGroup = new THREE.Group();
  sparkGroup.position.set(0.12, 1.34, -0.92);
  const sparkGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.34, 0.34),
    new THREE.MeshBasicMaterial({ map: glowTex(), transparent: true, opacity: 0.72, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }),
  );
  sparkGroup.add(sparkGlow);
  const sparkHead = new THREE.Mesh(new THREE.SphereGeometry(0.012, 12, 10), new THREE.MeshBasicMaterial({ color: "#fff6e2", fog: false }));
  sparkHead.layers.set(NOINK);
  sparkGroup.add(sparkHead);
  sparkGroup.visible = false;
  root.add(sparkGroup);

  // ---- the photon streak (phase 2 only) ----
  const photonGroup = new THREE.Group();
  photonGroup.position.set(0.0, 1.34, -0.92);
  const trail = new THREE.Mesh(
    new THREE.PlaneGeometry(0.50, 0.10),
    new THREE.MeshBasicMaterial({ map: trailTex(), transparent: true, opacity: 1, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }),
  );
  trail.position.x = -0.25;
  photonGroup.add(trail);
  const photonGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.44, 0.44),
    new THREE.MeshBasicMaterial({ map: glowTex(), transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }),
  );
  photonGroup.add(photonGlow);
  const photonHead = new THREE.Mesh(new THREE.SphereGeometry(0.018, 12, 10), new THREE.MeshBasicMaterial({ color: "#fffdf2", fog: false }));
  photonHead.layers.set(NOINK);
  photonGroup.add(photonHead);
  photonGroup.visible = false;
  root.add(photonGroup);

  b.build(room, true);

  let state = -1;
  return {
    root,
    update: (t, phase = 0) => {
      const p = phase ?? 0;
      if (p !== state) {
        state = p;
        const dark = p === 1 || p === 3;
        const k = dark ? 0.09 : 1;
        for (const d of dims) d.mat.color.copy(d.base).multiplyScalar(k);
        glassMat.color.setRGB(1.18 * (dark ? 0.12 : 1), 1.12 * (dark ? 0.12 : 1), 1.02 * (dark ? 0.12 : 1));
        beamMat.opacity = dark ? 0.015 : 0.55;
        poolMat.opacity = dark ? 0.015 : 0.4;
        lampGlowMat.opacity = dark ? 0 : 0.5;
        washMat.opacity = dark ? 0 : 0.36;
        dustMat.opacity = dark ? 0.12 : 0.9;
        moteMat.opacity = dark ? 0.12 : 1;
        // the light card is unlit, so the room dimmer alone leaves it readable: kill it in the blackout
        cardMat.color.setScalar(dark ? 0.003 : 1);
        sparkGroup.visible = p === 3;
        photonGroup.visible = p === 2;
      }
      if (p === 2) {
        // one photon still travelling, and slowing: the only moving thing in a frozen room
        const u = Math.min(t / 2.6, 1);
        const e = 1 - (1 - u) ** 3;
        photonGroup.position.x = 0.36 - 0.10 * e;
        beamMat.opacity = 0.55 - 0.15 * e;
      }
    },
  };
};
