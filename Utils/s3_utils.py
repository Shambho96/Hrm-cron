import os
from typing import List
import boto3
from Utils.environment_config import Config
from Utils.logging_config import logger


def upload_files_to_s3(file_paths: List[str], prefix: str = "reports") -> List[str]:
    """Upload generated report files to S3 and return presigned download URLs."""
    if not Config.AWS_S3_BUCKET:
        logger.info("AWS_S3_BUCKET not set; skipping S3 upload.")
        return []

    s3 = boto3.client("s3", region_name=Config.AWS_S3_REGION)
    urls: List[str] = []

    for path in file_paths:
        if not os.path.exists(path):
            continue
        key = f"{prefix}/{os.path.basename(path)}"
        s3.upload_file(path, Config.AWS_S3_BUCKET, key)
        presigned = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": Config.AWS_S3_BUCKET, "Key": key},
            ExpiresIn=60 * 60 * 24 * 7,  # 7 days
        )
        urls.append(presigned)
        logger.info("Uploaded %s to s3://%s/%s", path, Config.AWS_S3_BUCKET, key)

    return urls
