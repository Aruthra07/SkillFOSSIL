"use client";

import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { BrassButton } from "@/components/heritage/Primitives";

interface Annotation {
  id: string;
  label: string;
  position: [number, number, number];
  note: string;
}

export const MonumentViewer3D: React.FC<{
  preset?: string;
  annotations?: Annotation[];
  siteName: string;
}> = ({ preset = "vimana_sanctum", annotations = [], siteName }) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [selectedAnnotation, setSelectedAnnotation] = useState<Annotation | null>(annotations[0] || null);
  const [wireframe, setWireframe] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);
  const [webglError, setWebglError] = useState<string | null>(null);
  const zoomRef = useRef(7.5);
  const angleRef = useRef({ theta: 0.6, phi: 0.95 });

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setWebglError("WebGL 3D context is unavailable in this browser; architectural annotations remain readable below.");
      return;
    }

    const width = container.clientWidth || 640;
    const height = 360;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#211811");

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    const ambient = new THREE.AmbientLight(0xf4e8ce, 0.75);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight(0xb28a45, 1.3);
    keyLight.position.set(6, 10, 5);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0xa65f43, 0.45);
    fillLight.position.set(-6, 4, -4);
    scene.add(fillLight);

    const monumentGroup = new THREE.Group();
    const stoneMat = new THREE.MeshStandardMaterial({
      color: 0xc2a878,
      roughness: 0.78,
      metalness: 0.1,
      wireframe,
    });
    const bronzeMat = new THREE.MeshStandardMaterial({
      color: 0xb28a45,
      roughness: 0.4,
      metalness: 0.55,
      wireframe,
    });

    // Plinth & Courtyard base
    const base = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.5, 4.4), stoneMat);
    base.position.y = -1.2;
    monumentGroup.add(base);

    if (preset === "vimana_sanctum") {
      // Stepped pyramidal Dravidian Vimana schematic
      const tiers = [3.0, 2.45, 1.95, 1.5, 1.1, 0.75];
      tiers.forEach((size, idx) => {
        const tier = new THREE.Mesh(new THREE.BoxGeometry(size, 0.42, size), stoneMat);
        tier.position.y = -0.75 + idx * 0.44;
        monumentGroup.add(tier);
      });
      const sikhara = new THREE.Mesh(new THREE.ConeGeometry(0.68, 0.75, 8), bronzeMat);
      sikhara.position.y = 2.05;
      monumentGroup.add(sikhara);

      const mandapa = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.9, 1.9), stoneMat);
      mandapa.position.set(0, -0.5, 2.1);
      monumentGroup.add(mandapa);
    } else {
      // Pillared courtyard mandapa schematic
      const hall = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.1, 2.2), stoneMat);
      hall.position.y = -0.4;
      monumentGroup.add(hall);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(1.2, 1.2, 4), bronzeMat);
      roof.rotation.y = Math.PI / 4;
      roof.position.y = 0.75;
      monumentGroup.add(roof);
    }

    // Annotation markers
    annotations.forEach((ann) => {
      const marker = new THREE.Mesh(
        new THREE.SphereGeometry(0.13, 16, 16),
        new THREE.MeshStandardMaterial({ color: 0x713c37, emissive: 0x3b1815 })
      );
      marker.position.set(ann.position[0], ann.position[1], ann.position[2]);
      monumentGroup.add(marker);
    });

    scene.add(monumentGroup);

    let dragging = false;
    let prev = { x: 0, y: 0 };

    const onDown = (e: PointerEvent) => {
      dragging = true;
      prev = { x: e.clientX, y: e.clientY };
    };
    const onMove = (e: PointerEvent) => {
      if (!dragging) return;
      const dx = e.clientX - prev.x;
      const dy = e.clientY - prev.y;
      prev = { x: e.clientX, y: e.clientY };
      angleRef.current.theta -= dx * 0.008;
      angleRef.current.phi = Math.max(0.35, Math.min(1.45, angleRef.current.phi - dy * 0.008));
    };
    const onUp = () => {
      dragging = false;
    };

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);

    let frameId = 0;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      if (autoRotate && !dragging) {
        angleRef.current.theta += 0.004;
      }
      const r = zoomRef.current;
      const { theta, phi } = angleRef.current;
      camera.position.set(
        r * Math.sin(phi) * Math.sin(theta),
        r * Math.cos(phi) + 0.5,
        r * Math.sin(phi) * Math.cos(theta)
      );
      camera.lookAt(0, 0.2, 0);
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      dom.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      renderer.dispose();
    };
  }, [preset, annotations, wireframe, autoRotate]);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-heading text-xs uppercase tracking-[0.16em] text-[#392419]">
          3D Architectural Study Model: {siteName}
        </span>
        <div className="flex flex-wrap gap-2">
          <BrassButton variant="secondary" className="px-3 py-1 text-[11px]" onClick={() => setAutoRotate((a) => !a)}>
            {autoRotate ? "Pause Rotation" : "Resume Rotation"}
          </BrassButton>
          <BrassButton variant="secondary" className="px-3 py-1 text-[11px]" onClick={() => setWireframe((w) => !w)}>
            {wireframe ? "Solid Stone" : "Wireframe Study"}
          </BrassButton>
          <BrassButton variant="secondary" className="px-3 py-1 text-[11px]" onClick={() => { zoomRef.current = Math.max(4.5, zoomRef.current - 1); }}>
            Zoom In
          </BrassButton>
          <BrassButton variant="secondary" className="px-3 py-1 text-[11px]" onClick={() => { zoomRef.current = Math.min(12, zoomRef.current + 1); }}>
            Zoom Out
          </BrassButton>
        </div>
      </div>

      {webglError ? (
        <div className="border border-[#80603A] bg-[#F4E8CE] p-6 text-sm text-[#392419]">{webglError}</div>
      ) : (
        <div ref={mountRef} className="w-full overflow-hidden border border-[#B28A45] bg-[#211811] cursor-grab active:cursor-grabbing" />
      )}

      {annotations.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
          {annotations.map((ann) => (
            <button
              key={ann.id}
              onClick={() => setSelectedAnnotation(ann)}
              className={`border p-3 text-left transition-colors ${
                selectedAnnotation?.id === ann.id
                  ? "border-[#713C37] bg-[#F4E8CE]"
                  : "border-[#80603A]/50 bg-[#E8D3AA]/50 hover:bg-[#F4E8CE]"
              }`}
            >
              <div className="font-heading text-xs font-bold text-[#713C37]">{ann.label}</div>
              <div className="font-body text-xs text-[#211811] mt-1">{ann.note}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
