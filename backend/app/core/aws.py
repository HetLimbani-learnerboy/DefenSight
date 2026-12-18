import boto3
from app.core.config import settings

def dynamodb_table(table_name: str):
    resource = boto3.resource("dynamodb", region_name=settings.aws_region)
    return resource.Table(table_name)

def s3_client():
    return boto3.client("s3", region_name=settings.aws_region)
