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
    Lambda handler for retrieving farmer's detection history.
    Queries DynamoDB using farmerId-index Global Secondary Index.
    Returns records sorted by timestamp (newest first).
    
    Expected event: GET /history/{farmerId}
    Path parameter: farmerId
    """
    
    try:
        # Extract farmerId from path parameters
        farmer_id = event.get('pathParameters', {}).get('farmerId')
        
        if not farmer_id:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'farmerId path parameter is required'})
            }
        
        # Query DynamoDB using farmerId-index
        table = dynamodb.Table(DYNAMODB_TABLE)
        
        response = table.query(
            IndexName='farmerId-index',
            KeyConditionExpression='farmerId = :farmer_id',
            ExpressionAttributeValues={
                ':farmer_id': farmer_id
            },
            ScanIndexForward=False  # Sort by timestamp descending (newest first)
        )
        
        # Convert items (handling Decimal types)
        items = response.get('Items', [])
        items_json = json.loads(json.dumps(items, default=decimal_default))
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'farmerId': farmer_id,
                'detections': items_json,
                'count': len(items_json)
            })
        }
    
    except Exception as e:
        print(f"Error in history handler: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Internal server error: {str(e)}'})
        }
