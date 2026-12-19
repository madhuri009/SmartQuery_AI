
import boto3
from dotenv import load_dotenv
import os

load_dotenv(override=False)

region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION", "ap-south-2")
profile = os.getenv("AWS_PROFILE") or None
session = boto3.Session(profile_name=profile, region_name=region)

# Verify AWS identity
credentials = session.get_credentials()
print(
    "AWS credential provider:",
    credentials.method if credentials else "no credentials found",
)
sts = session.client("sts")

identity = sts.get_caller_identity()

print("AWS connection successful!")
print("Account ID:", identity["Account"])
print("IAM User ARN:", identity["Arn"])

# Verify S3 bucket
s3 = session.client("s3")

bucket = os.getenv("S3_BUCKET")

s3.head_bucket(Bucket=bucket)

print("S3 bucket connection successful!")

# Verify Athena
athena = session.client("athena")

response = athena.list_databases(
    CatalogName="AwsDataCatalog"
)

print("Athena connection successful!")

for database in response["DatabaseList"]:
    print("Database:", database["Name"])
