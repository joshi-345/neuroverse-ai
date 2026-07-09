import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Sphere, Box } from '@react-three/drei';
import * as THREE from 'three';

interface BrainModel3DProps {
  tumorPreset: string;
  tumorCoords: { x: number, y: number, radius: number } | null;
}

const BrainMesh = ({ tumorPreset, tumorCoords }: { tumorPreset: string, tumorCoords: { x: number, y: number, radius: number } | null }) => {
  const groupRef = useRef<THREE.Group>(null);
  
  // A simple procedural brain shape (two hemispheres)
  return (
    <group ref={groupRef}>
      {/* Left Hemisphere */}
      <mesh position={[-0.8, 0, 0]} scale={[0.8, 1, 1.2]}>
        <sphereGeometry args={[1, 32, 32]} />
        <meshStandardMaterial color="#475569" transparent opacity={0.6} roughness={0.7} />
      </mesh>
      
      {/* Right Hemisphere */}
      <mesh position={[0.8, 0, 0]} scale={[0.8, 1, 1.2]}>
        <sphereGeometry args={[1, 32, 32]} />
        <meshStandardMaterial color="#475569" transparent opacity={0.6} roughness={0.7} />
      </mesh>
      
      {/* Tumor Representation */}
      {tumorPreset !== 'none' && tumorCoords && (
        <mesh 
          // We map 2D coordinates (0-280) to 3D space approximately (-1.5 to 1.5)
          // X: 0->280 maps to roughly -1.5 -> 1.5
          // Y: 0->280 maps to roughly 1.5 -> -1.5
          position={[
            (tumorCoords.x / 280) * 3 - 1.5,
            1.5 - (tumorCoords.y / 280) * 3,
            0.5 // Z offset
          ]}
        >
          <sphereGeometry args={[(tumorCoords.radius / 280) * 3, 16, 16]} />
          <meshStandardMaterial color="#e11d48" emissive="#be123c" emissiveIntensity={0.5} wireframe />
        </mesh>
      )}
    </group>
  );
};

export default function BrainModel3D({ tumorPreset, tumorCoords }: BrainModel3DProps) {
  return (
    <div className="w-full h-full bg-slate-900 rounded-lg border border-slate-800 flex items-center justify-center overflow-hidden">
      <Canvas camera={{ position: [0, 0, 4], fov: 50 }}>
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} intensity={1} />
        <spotLight position={[-10, 10, 10]} angle={0.15} penumbra={1} intensity={0.5} />
        
        <BrainMesh tumorPreset={tumorPreset} tumorCoords={tumorCoords} />
        
        <OrbitControls enableZoom={true} autoRotate={true} autoRotateSpeed={0.5} />
      </Canvas>
    </div>
  );
}
