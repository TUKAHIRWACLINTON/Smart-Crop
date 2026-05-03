import json
import boto3
import os
from decimal import Decimal

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb', region_name=os.environ.get('AWS_REGION_NAME', 'us-east-1'))

# Environment variables
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'potatoguard-detections')
AWS_REGION_NAME = os.environ.get('AWS_REGION_NAME', 'us-east-1')


def decimal_default(obj):
    """
    Helper function to convert DynamoDB Decimal type to float for JSON serialization.
    """
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError


def lambda_handler(event, context):
    """
    Lambda handler for retrieving a single detection report by detectionId.
    Gets item from DynamoDB using primary key.
    
    Expected event: GET /report/{detectionId}
    Path parameter: detectionId
    """
    
    try:
        # Extract detectionId from path parameters
        detection_id = event.get('pathParameters', {}).get('detectionId')
        
        if not detection_id:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'detectionId path parameter is required'})
            }
        
        # Get item from DynamoDB
        table = dynamodb.Table(DYNAMODB_TABLE)
        
        response = table.get_item(
            Key={'detectionId': detection_id}
        )
        
        # Check if item exists
        if 'Item' not in response:
            return {
                'statusCode': 404,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': f'Detection record not found: {detection_id}'})
            }
        
        # Convert item (handling Decimal types)
        item = json.loads(json.dumps(response['Item'], default=decimal_default))
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(item)
        }
    
    except Exception as e:
        print(f"Error in report handler: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Internal server error: {str(e)}'})
        }
