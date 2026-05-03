import json
import base64
import boto3
import uuid
from datetime import datetime
import numpy as np
from PIL import Image
from io import BytesIO
import os

# Initialize AWS clients
s3_client = boto3.client('s3', region_name=os.environ.get('AWS_REGION_NAME', 'us-east-1'))
dynamodb = boto3.resource('dynamodb', region_name=os.environ.get('AWS_REGION_NAME', 'us-east-1'))
sagemaker_runtime = boto3.client('sagemaker-runtime', region_name=os.environ.get('AWS_REGION_NAME', 'us-east-1'))

# Environment variables
SAGEMAKER_ENDPOINT = os.environ.get('SAGEMAKER_ENDPOINT', 'potatoguard-endpoint')
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'potatoguard-detections')
S3_BUCKET = os.environ.get('S3_BUCKET', 'potatoguard-images')
AWS_REGION_NAME = os.environ.get('AWS_REGION_NAME', 'us-east-1')

# Disease class mapping
DISEASE_MAP = {
    0: "Healthy",
    1: "Late Blight",
    2: "Early Blight",
    3: "Bacterial Wilt"
}

# Treatment advice for each disease
TREATMENT_MAP = {
    "Healthy": "Your plant is healthy! Keep monitoring weekly.",
    "Late Blight": "Apply fungicide (Mancozeb or Chlorothalonil) immediately. Remove infected leaves.",
    "Early Blight": "Apply copper-based fungicide. Improve air circulation between plants.",
    "Bacterial Wilt": "Remove and destroy infected plants. Do not replant in same soil for 2 seasons."
}


def lambda_handler(event, context):
    """
    Main Lambda handler for disease detection.
    Receives base64 image and farmer ID, calls SageMaker model, saves results to DynamoDB.
    
    Expected event body: { "image_base64": "...", "farmer_id": "farmer001" }
    """
    
    try:
        # Step 1: Parse and validate request body
        body = json.loads(event.get('body', '{}'))
        image_base64 = body.get('image_base64')
        farmer_id = body.get('farmer_id')
        
        if not image_base64 or not farmer_id:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Missing required fields: image_base64 and farmer_id'
                })
            }
        
        # Step 2: Decode base64 image to bytes
        try:
            image_bytes = base64.b64decode(image_base64)
        except Exception as e:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': f'Invalid base64 image: {str(e)}'})
            }
        
        # Step 3: Generate unique filename using uuid
        detection_id = str(uuid.uuid4())
        filename = f"{farmer_id}/{detection_id}.jpg"
        
        # Step 4: Upload image to S3
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=filename,
            Body=image_bytes,
            ContentType='image/jpeg'
        )
        
        # Step 5: Pre-process image for CNN
        # Resize to 224x224, normalize to 0-1, expand dimensions
        image = Image.open(BytesIO(image_bytes)).convert('RGB')
        image = image.resize((224, 224))
        image_array = np.array(image) / 255.0
        image_array = np.expand_dims(image_array, axis=0)
        
        # Convert to bytes for SageMaker
        image_bytes_for_model = image_array.astype(np.float32).tobytes()
        
        # Step 6: Invoke SageMaker endpoint
        response = sagemaker_runtime.invoke_endpoint(
            EndpointName=SAGEMAKER_ENDPOINT,
            ContentType='application/octet-stream',
            Body=image_bytes_for_model
        )
        
        # Step 7: Parse SageMaker response
        response_body = response['Body'].read().decode('utf-8')
        try:
            model_response = json.loads(response_body)
        except:
            model_response = {'predictions': [[0, 0, 0, 0]]}
        
        predictions = np.array(model_response.get('predictions', [[0, 0, 0, 0]])[0])
        predicted_class = int(np.argmax(predictions))
        confidence = float(np.max(predictions))
        
        # Step 8: Map class to disease name and get treatment
        disease = DISEASE_MAP.get(predicted_class, "Unknown")
        treatment = TREATMENT_MAP.get(disease, "Consult an agricultural expert.")
        
        # Step 9: Generate S3 image URL
        image_url = f"https://{S3_BUCKET}.s3.{AWS_REGION_NAME}.amazonaws.com/{filename}"
        
        # Step 10: Save record to DynamoDB
        table = dynamodb.Table(DYNAMODB_TABLE)
        timestamp = datetime.utcnow().isoformat() + 'Z'
        
        table.put_item(
            Item={
                'detectionId': detection_id,
                'farmerId': farmer_id,
                'imageUrl': image_url,
                'imageS3Key': filename,
                'disease': disease,
                'confidence': confidence,
                'treatment': treatment,
                'timestamp': timestamp
            }
        )
        
        # Step 11: Return response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'disease': disease,
                'confidence': confidence,
                'treatment': treatment,
                'imageUrl': image_url,
                'detectionId': detection_id,
                'farmerId': farmer_id,
                'timestamp': timestamp
            })
        }
    
    except Exception as e:
        print(f"Error in detect handler: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Internal server error: {str(e)}'})
        }
