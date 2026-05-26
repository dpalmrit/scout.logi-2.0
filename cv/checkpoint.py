# cv/checkpoint.py
"""Spot-instance checkpoint: serialise pipeline state to S3 every N frames."""
import json
import boto3
from datetime import datetime, timezone


def save(
    job_id: str,
    frame_idx: int,
    pts_offset: float,
    state: dict,
    bucket: str,
    s3_client=None,
) -> None:
    """Serialise pipeline state and upload to S3."""
    if s3_client is None:
        s3_client = boto3.client('s3')
    payload = {
        'frame_idx': frame_idx,
        'pts_offset': pts_offset,
        'checkpoint_ts': datetime.now(timezone.utc).isoformat(),
        **state,
    }
    s3_client.put_object(
        Bucket=bucket,
        Key=f'jobs/{job_id}/checkpoint.json',
        Body=json.dumps(payload),
        ContentType='application/json',
    )


def load(job_id: str, bucket: str, s3_client=None) -> dict | None:
    """Download and deserialise checkpoint. Returns None if not found."""
    if s3_client is None:
        s3_client = boto3.client('s3')
    try:
        resp = s3_client.get_object(Bucket=bucket, Key=f'jobs/{job_id}/checkpoint.json')
        return json.loads(resp['Body'].read())
    except Exception:
        return None


def should_checkpoint(frame_idx: int, interval: int) -> bool:
    """True when frame_idx is a non-zero multiple of interval."""
    return frame_idx > 0 and frame_idx % interval == 0
