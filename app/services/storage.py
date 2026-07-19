import boto3

from app.core.config import settings


class ObjectStorage:
    def __init__(self):
        self.bucket = settings.S3_BUCKET_NAME
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
        )

    def upload(self, file, key, content_type=None):
        self.client.upload_fileobj(
            file,
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type} if content_type else None,
        )
        return key

    def delete(self, key):
        self.client.delete_object(
            Bucket=self.bucket,
            Key=key,
        )

    def exists(self, key):
        try:
            self.client.head_object(
                Bucket=self.bucket,
                Key=key,
            )
            return True
        except Exception:
            return False

