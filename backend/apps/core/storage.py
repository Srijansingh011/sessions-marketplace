"""S3-compatible object storage: MinIO in Docker, or a hosted bucket."""

import json
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings

from .exceptions import ServiceUnavailable


class ObjectStorage:
    def __init__(self):
        conf = settings.STORAGE
        self.bucket = conf["bucket"]
        self.client = boto3.client(
            "s3",
            endpoint_url=conf["endpoint"],
            aws_access_key_id=conf["access_key"],
            aws_secret_access_key=conf["secret_key"],
            region_name=conf["region"],
            config=Config(
                s3={"addressing_style": "path"},
                # Not every S3-compatible service accepts the newer checksum headers.
                request_checksum_calculation="when_required",
                connect_timeout=3,
                read_timeout=10,
                retries={"max_attempts": 2},
            ),
        )

    def ensure_bucket(self):
        """Create the bucket and let anyone read (but not list) the images in it."""
        if settings.STORAGE["public_url"]:
            # A hosted bucket is made public in the provider's dashboard: only check it is there.
            self.client.head_bucket(Bucket=self.bucket)
            return
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{self.bucket}/*"],
                }
            ],
        }
        self.client.put_bucket_policy(Bucket=self.bucket, Policy=json.dumps(policy))

    def put(self, key, data, content_type):
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
                CacheControl="public, max-age=31536000, immutable",
            )
        except (BotoCoreError, ClientError) as exc:
            raise ServiceUnavailable("Image storage is unavailable. Please try again.") from exc

    def delete(self, key):
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
        except (BotoCoreError, ClientError):
            pass  # An orphaned image is harmless; never fail the request over it.


@lru_cache(maxsize=1)
def get_storage():
    return ObjectStorage()


def media_url(key):
    """In Docker, Nginx serves /media/ from the bucket, so images share the site's origin."""
    return f"{settings.STORAGE['public_url'] or '/media'}/{key}" if key else ""
