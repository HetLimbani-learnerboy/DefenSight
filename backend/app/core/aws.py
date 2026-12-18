import boto3
from app.core.config import settings

def s3_client():
    return boto3.client("s3", region_name=settings.aws_region)
