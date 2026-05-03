# PotatoGuard Backend Documentation

## Overview
This backend consists of three AWS Lambda functions that handle:
1. **Detect** - Receives leaf photos, calls the AI model, returns disease diagnosis
2. **History** - Retrieves all past detection records for a farmer
3. **Report** - Retrieves a single detection record by ID

## Architecture
- **API Gateway** - Routes HTTP requests to Lambda functions
- **Lambda Functions** - Process requests and interact with AWS services
- **SageMaker** - Hosts the trained CNN model for disease prediction
- **DynamoDB** - Stores all detection records with farmer ID indexing
- **S3** - Stores uploaded leaf photos

## Prerequisites
- AWS Account with permissions to create Lambda, API Gateway, DynamoDB, S3, and SageMaker
- AWS SAM CLI installed: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-reference.html#serverless-sam-cli
- Python 3.9+
- AWS credentials configured locally (`aws configure`)

## Installation

### 1. Install AWS SAM CLI
```bash
# On Windows with Chocolatey
choco install aws-sam-cli

# Or download from:
# https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install-windows.html
```

Verify installation:
```bash
sam --version
```

### 2. Install Python dependencies
```bash
pip install boto3 pillow numpy
```

### 3. Configure AWS credentials
```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter default region: us-east-1
# Enter default output format: json
```

## Deployment

### Step 1: Build the application
```bash
sam build
```

### Step 2: Deploy with guided prompts (first time only)
```bash
sam deploy --guided
```
When prompted:
- **Stack Name**: `potatoguard-backend`
- **Region**: `us-east-1`
- **Confirm changes before deploy**: `Y`
- **Allow SAM CLI IAM role creation**: `Y`
- **Save parameters**: `Y`
- **Parameters for SageMakerEndpoint**: `potatoguard-endpoint`
- **Parameters for DynamoDBTable**: `potatoguard-detections`
- **Parameters for S3BucketImages**: `potatoguard-images`

### Step 3: Deploy subsequent updates (after first deployment)
```bash
sam deploy
```

## Testing Locally

### Create a test event
Create `test_event.json`:
```json
{
  "body": "{\"image_base64\": \"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==\", \"farmer_id\": \"farmer001\"}"
}
```

### Run a function locally
```bash
# Test detect function
sam local invoke DetectFunction --event test_event.json

# Test history function
sam local invoke HistoryFunction --event test_event.json

# Test report function
sam local invoke ReportFunction --event test_event.json
```

### Run API Gateway locally
```bash
sam local start-api
```
Then test with curl or Postman on `http://localhost:3000`

## API Endpoints

### 1. Detect Disease
**Endpoint**: `POST /detect`

**Request Body**:
```json
{
  "image_base64": "base64-encoded-image-string",
  "farmer_id": "farmer001"
}
```

**Successful Response (200)**:
```json
{
  "disease": "Late Blight",
  "confidence": 0.95,
  "treatment": "Apply fungicide (Mancozeb or Chlorothalonil) immediately. Remove infected leaves.",
  "imageUrl": "https://potatoguard-images.s3.us-east-1.amazonaws.com/farmer001/uuid-here.jpg",
  "detectionId": "uuid-here",
  "farmerId": "farmer001",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Error Response (400)**:
```json
{
  "error": "Missing required fields: image_base64 and farmer_id"
}
```

### 2. Get Farmer History
**Endpoint**: `GET /history/{farmerId}`

**Successful Response (200)**:
```json
{
  "farmerId": "farmer001",
  "detections": [
    {
      "detectionId": "uuid-1",
      "disease": "Late Blight",
      "confidence": 0.95,
      "imageUrl": "https://...",
      "timestamp": "2024-01-15T10:30:00Z"
    },
    {
      "detectionId": "uuid-2",
      "disease": "Healthy",
      "confidence": 0.98,
      "imageUrl": "https://...",
      "timestamp": "2024-01-14T14:20:00Z"
    }
  ],
  "count": 2
}
```

### 3. Get Single Report
**Endpoint**: `GET /report/{detectionId}`

**Successful Response (200)**:
```json
{
  "detectionId": "uuid-here",
  "farmerId": "farmer001",
  "disease": "Early Blight",
  "confidence": 0.87,
  "treatment": "Apply copper-based fungicide. Improve air circulation between plants.",
  "imageUrl": "https://potatoguard-images.s3.us-east-1.amazonaws.com/farmer001/uuid-here.jpg",
  "imageS3Key": "farmer001/uuid-here.jpg",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Error Response (404)**:
```json
{
  "error": "Detection record not found: uuid-here"
}
```

## Testing with Postman

### 1. Create a Postman Collection
- Open Postman
- Create a new collection called "PotatoGuard"

### 2. Add POST /detect
- Method: **POST**
- URL: `{{api_url}}/detect`
- Headers: `Content-Type: application/json`
- Body (raw JSON):
```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "farmer_id": "farmer001"
}
```

### 3. Add GET /history/{farmerId}
- Method: **GET**
- URL: `{{api_url}}/history/farmer001`

### 4. Add GET /report/{detectionId}
- Method: **GET**
- URL: `{{api_url}}/report/your-detection-id-here`

### 5. Set environment variable
- Click "Environments"
- Create new environment
- Add variable: `api_url` = `https://your-api-gateway-url/prod`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SAGEMAKER_ENDPOINT` | `potatoguard-endpoint` | Name of SageMaker inference endpoint |
| `DYNAMODB_TABLE` | `potatoguard-detections` | DynamoDB table name |
| `S3_BUCKET` | `potatoguard-images` | S3 bucket for storing images |
| `AWS_REGION_NAME` | `us-east-1` | AWS region |

## Common Errors and Solutions

### Error: "ResourceNotFoundException" for DynamoDB
**Problem**: The DynamoDB table doesn't exist
**Solution**: 
1. Go to AWS Console > DynamoDB
2. Create table `potatoguard-detections` with:
   - Primary Key: `detectionId` (String)
   - Sort Key: `timestamp` (String)
   - Global Secondary Index: `farmerId-index` on `farmerId` field

### Error: "NoSuchBucket" for S3
**Problem**: The S3 bucket doesn't exist
**Solution**:
1. Go to AWS Console > S3
2. Create bucket `potatoguard-images`
3. Enable CORS for mobile app uploads

### Error: "ModelNotFound" for SageMaker endpoint
**Problem**: SageMaker endpoint is not deployed
**Solution**:
1. Train and deploy the model first (see `model/deploy.py`)
2. Verify endpoint is in "InService" status in AWS Console

### Error: "AccessDenied" when calling AWS APIs
**Problem**: IAM role lacks permissions
**Solution**:
1. Verify AWS credentials are configured: `aws configure`
2. Check IAM user has permissions for Lambda, DynamoDB, S3, SageMaker

## Monitoring and Logs

### View Lambda logs in CloudWatch
```bash
# View recent logs
aws logs tail /aws/lambda/PotatoGuard-Detect --follow

# View specific time range
aws logs filter-log-events \
  --log-group-name /aws/lambda/PotatoGuard-Detect \
  --start-time $(date -d '1 hour ago' +%s)000
```

### View metrics in CloudWatch Console
1. Go to AWS Console > CloudWatch
2. Click "Metrics" > "Lambda"
3. Select function and view: Duration, Errors, Invocations

## Cleanup

### Delete the entire stack
```bash
aws cloudformation delete-stack --stack-name potatoguard-backend
```

### Delete individual resources
- DynamoDB table: `aws dynamodb delete-table --table-name potatoguard-detections`
- S3 bucket: `aws s3 rb s3://potatoguard-images`

## References
- AWS Lambda: https://docs.aws.amazon.com/lambda/
- API Gateway: https://docs.aws.amazon.com/apigateway/
- DynamoDB: https://docs.aws.amazon.com/dynamodb/
- S3: https://docs.aws.amazon.com/s3/
- SageMaker: https://docs.aws.amazon.com/sagemaker/
