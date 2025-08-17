import os
import json
import tempfile
from image_processor import Image360Generator

def lambda_handler(event, context):
    # 1. Descargar imágenes desde S3
    s3 = boto3.client('s3')
    bucket = event['bucket']
    temp_dir = tempfile.mkdtemp()
    image_paths = []
    
    for key in event['image_keys']:
        local_path = os.path.join(temp_dir, os.path.basename(key))
        s3.download_file(bucket, key, local_path)
        image_paths.append(local_path)
    
    # 2. Procesar
    generator = Image360Generator(image_paths)
    generator._generate_spin_frames()
    
    # 3. Generar outputs
    output_dir = tempfile.mkdtemp()
    video_path = os.path.join(output_dir, 'preview.mp4')
    gltf_path = os.path.join(output_dir, 'model.glb')
    
    generator.create_360_video(video_path)
    generator.create_interactive_gltf(gltf_path)  # Requiere setup adicional
    
    # 4. Subir resultados
    product_id = event['product_id']
    generator.upload_to_s3(video_path, bucket, f"360/{product_id}/preview.mp4")
    generator.upload_to_s3(gltf_path, bucket, f"360/{product_id}/model.glb")
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'product_id': product_id,
            'video_url': f"s3://{bucket}/360/{product_id}/preview.mp4",
            'gltf_url': f"s3://{bucket}/360/{product_id}/model.glb"
        })
    }