# Smart-Crop Backend

**PotatoGuard** - An AWS Serverless Backend for Potato Leaf Disease Detection

## 📋 Overview

Smart-Crop Backend is a serverless AWS Lambda-based application that provides three key functions:

1. **Detect** - Analyzes leaf photos to detect potato diseases using a CNN model deployed on SageMaker
2. **History** - Retrieves all past detection records for a farmer
3. **Report** - Retrieves a specific detection record by ID

## 🏗️ Architecture

```
API Gateway
    ↓
├─ POST /detect → Lambda (Detect) → SageMaker + S3 + DynamoDB
├─ GET /history/{farmerId} → Lambda (History) → DynamoDB
└─ GET /report/{detectionId} → Lambda (Report) → DynamoDB
```

### Key Components

- **AWS Lambda** - Serverless compute (3 functions)
- **API Gateway** - REST API with CORS enabled
- **SageMaker** - Hosted CNN model for disease classification
- **DynamoDB** - NoSQL database for detection records
- **S3** - Object storage for leaf images

## 📦 Project Structure

```
backend/
├── detect/
│   ├── handler.py          # Disease detection Lambda function
│   └── __init__.py
├── history/
│   ├── handler.py          # Farmer detection history Lambda function
│   └── __init__.py
├── report/
│   ├── handler.py          # Single detection report Lambda function
│   └── __init__.py
├── template.yaml           # SAM template (IaC)
├── requirements.txt        # Python dependencies
├── test_detect.json        # Sample detect request
├── test_history.json       # Sample history request
├── test_report.json        # Sample report request
└── README_backend.md       # Deployment guide
```

## ⚙️ Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured (`aws configure`)
- AWS SAM CLI installed
- Python 3.9+
- Git

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### 2. Run Local Tests

```bash
python test_local.py
```

Expected output:
```
============================================================
PotatoGuard Local Testing Suite
============================================================

[TEST 1] Testing Detect Handler... ✓ PASSED
[TEST 2] Testing History Handler... ✓ PASSED
[TEST 3] Testing Report Handler... ✓ PASSED
[TEST 4] Testing Error Handling... ✓ PASSED

============================================================
TEST SUITE COMPLETE ✓
============================================================
```

### 3. Build and Deploy

```bash
cd backend

# Build
sam build

# Deploy (first time with prompts)
sam deploy --guided

# Deploy (subsequent updates)
sam deploy
```

When prompted for deployment parameters:
- **Stack Name**: `potatoguard-backend`
- **Region**: `us-east-1` (or your preferred region)
- **SageMaker Endpoint**: `potatoguard-endpoint`
- **DynamoDB Table**: `potatoguard-detections`
- **S3 Bucket**: `potatoguard-images-<account-id>`

## 📡 API Endpoints

### 1. Detect (POST /detect)

**Request:**
```json
{
  "image_base64": "iVBORw0KGgo...",
  "farmer_id": "farmer001"
}
```

**Response:**
```json
{
  "disease": "Late Blight",
  "confidence": 0.92,
  "treatment": "Apply fungicide immediately. Remove infected leaves.",
  "detectionId": "550e8400-e29b-41d4-a716-446655440000",
  "farmerId": "farmer001",
  "timestamp": "2026-05-03T10:30:00Z",
  "imageUrl": "https://potatoguard-images.s3.us-east-1.amazonaws.com/farmer001/550e8400-e29b-41d4-a716-446655440000.jpg"
}
```

### 2. History (GET /history/{farmerId})

**Request:**
```
GET /history/farmer001
```

**Response:**
```json
{
  "farmerId": "farmer001",
  "count": 5,
  "detections": [
    {
      "detectionId": "550e8400-e29b-41d4-a716-446655440000",
      "disease": "Late Blight",
      "confidence": 0.92,
      "timestamp": "2026-05-03T10:30:00Z"
    }
  ]
}
```

### 3. Report (GET /report/{detectionId})

**Request:**
```
GET /report/550e8400-e29b-41d4-a716-446655440000
```

**Response:**
```json
{
  "detectionId": "550e8400-e29b-41d4-a716-446655440000",
  "farmerId": "farmer001",
  "disease": "Late Blight",
  "confidence": 0.92,
  "treatment": "Apply fungicide immediately. Remove infected leaves.",
  "imageUrl": "https://potatoguard-images.s3.us-east-1.amazonaws.com/farmer001/550e8400-e29b-41d4-a716-446655440000.jpg",
  "timestamp": "2026-05-03T10:30:00Z"
}
```

## 🧪 Testing

### Local Testing with Mocked AWS Services

```bash
python test_local.py
```

This runs comprehensive tests without requiring AWS credentials:
- Detect handler image processing and model invocation
- History handler queries with pagination
- Report handler single record retrieval
- Error handling (400, 404, 500 responses)

### Manual Testing with SAM Local

```bash
# Terminal 1: Start API locally
sam local start-api

# Terminal 2: Test endpoints
curl -X POST http://localhost:3000/detect \
  -H "Content-Type: application/json" \
  -d @backend/test_detect.json
```

## 📊 Disease Classification

The model supports 4 classes:

| Class | Disease | Treatment |
|-------|---------|-----------|
| 0 | Healthy | Keep monitoring weekly |
| 1 | Late Blight | Apply fungicide immediately. Remove infected leaves. |
| 2 | Early Blight | Apply copper-based fungicide. Improve air circulation. |
| 3 | Bacterial Wilt | Remove infected plants. Don't replant in same soil for 2 seasons. |

## 🔒 Security

- **IAM Policies**: Least privilege access for each Lambda function
- **S3**: Public access blocked, versioning enabled
- **DynamoDB**: PAY_PER_REQUEST billing (no provisioned capacity)
- **API Gateway**: CORS enabled for frontend integration
- **Secrets**: All sensitive data via environment variables

## 🐛 Troubleshooting

### Issue: "Unable to invoke endpoint"

**Solution:** Verify SageMaker endpoint is deployed:
```bash
aws sagemaker describe-endpoint \
  --endpoint-name potatoguard-endpoint \
  --region us-east-1
```

### Issue: "DynamoDB table not found"

**Solution:** Ensure DynamoDB table exists and region is correct:
```bash
aws dynamodb describe-table \
  --table-name potatoguard-detections \
  --region us-east-1
```

### Issue: "S3 bucket access denied"

**Solution:** Verify IAM policy includes S3 bucket permissions and bucket exists:
```bash
aws s3 ls | grep potatoguard-images
```

## 📝 Environment Variables

Each Lambda function uses these environment variables:

- `SAGEMAKER_ENDPOINT` - SageMaker endpoint name
- `DYNAMODB_TABLE` - DynamoDB table name
- `S3_BUCKET` - S3 bucket name
- `AWS_REGION_NAME` - AWS region

All are configured in `template.yaml` and set during deployment.

## 🔄 CI/CD Integration

To automate deployments with GitHub Actions:

```yaml
# .github/workflows/deploy.yml
name: Deploy to AWS

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: aws-actions/configure-aws-credentials@v1
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      - run: sam build && sam deploy --no-confirm-changeset
```

## 💡 Future Enhancements

- [ ] Add fungicide recommendation engine
- [ ] Implement weather-based risk prediction
- [ ] Add multi-image analysis for accuracy improvement
- [ ] WebSocket support for real-time notifications
- [ ] Farmer profile management
- [ ] Mobile app integration

## 📄 License

MIT License - Feel free to use and modify

## 👨‍💻 Author

Smart-Crop Development Team

## 🤝 Contributing

Contributions welcome! Please submit a pull request with:
- Clear commit messages
- Tests for new features
- Updated documentation

---

**Status:** ✅ Ready for Production

Last Updated: May 3, 2026
