import cv2
import numpy as np
from scipy.interpolate import interp1d
import boto3
import os
from typing import List

class Image360Generator:
    def __init__(self, image_paths: List[str]):
        self.images = [cv2.imread(path) for path in image_paths]
        self.frames = []
    
    def _generate_spin_frames(self, frames_count: int = 72) -> List[np.ndarray]:
        """Interpola entre imágenes para crear frames de rotación suave"""
        if len(self.images) < 2:
            raise ValueError("Se requieren mínimo 2 imágenes")
        
        # Interpolación entre imágenes clave
        x = np.linspace(0, 1, num=len(self.images))
        y = np.arange(len(self.images))
        f = interp1d(x, y, kind='linear', fill_value="extrapolate")
        
        for i in np.linspace(0, 1, frames_count):
            idx = float(f(i)) % len(self.images)
            low, high = int(np.floor(idx)), int(np.ceil(idx))
            alpha = idx - low
            
            # Mezcla entre frames adyacentes
            frame = cv2.addWeighted(
                self.images[low], 1 - alpha,
                self.images[high % len(self.images)], alpha,
                0
            )
            self.frames.append(frame)
        return self.frames
    
    def create_360_video(self, output_path: str, fps: int = 24):
        """Genera video MP4 rotatorio automático"""
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        h, w = self.frames[0].shape[:2]
        out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
        
        for frame in self.frames + self.frames[::-1]:  # Ida y vuelta
            out.write(frame)
        out.release()
    
    def create_interactive_gltf(self, output_path: str):
        """Genera GLB con Three.js para control manual (simplificado)"""
        # Implementación real requeriría Three.js/Blender API
        # Esto es un placeholder conceptual
        with open('templates/spin_template.html', 'r') as f:
            html = f.read()
        
        # Guardar como GLTF/HTML personalizado
        with open(output_path.replace('.glb', '.html'), 'w') as f:
            f.write(html.replace('IMAGES_PLACEHOLDER', str(self.image_paths)))
        
        # En producción, usar Blender/Python para exportar GLB real
        os.system(f"blender --background --python export_glb.py {output_path}")

    @staticmethod
    def upload_to_s3(file_path: str, bucket: str, s3_key: str):
        s3 = boto3.client('s3')
        s3.upload_file(file_path, bucket, s3_key)