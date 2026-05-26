"""
sl2.0 — Modal deploy wrapper for the CV pipeline.
Delegates all processing logic to cv.main.run().

DEPLOY:
    modal deploy modal_pipeline/pipeline.py

TRIGGER (POST):
    curl -X POST <modal-web-endpoint-url> \
         -H "Content-Type: application/json" \
         -d '{"job_id":"abc123","video_s3_key":"jobs/abc123/video.mp4","results_bucket":"my-bucket"}'

SECRETS (configure in Modal dashboard):
    modal secret create aws-credentials \
        AWS_ACCESS_KEY_ID=<key> \
        AWS_SECRET_ACCESS_KEY=<secret> \
        AWS_DEFAULT_REGION=us-east-1
"""
import sys
import os
import yaml
import modal

# ---------------------------------------------------------------------------
# App + image
# ---------------------------------------------------------------------------

app = modal.App("pitchscout-lab")

cv_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("libgl1", "libglib2.0-0", "ffmpeg")
    .pip_install_from_requirements("/root/modal_pipeline/requirements.txt")
    .copy_local_dir("cv", "/root/cv")
    .copy_local_file("modal_pipeline/requirements.txt", "/root/modal_pipeline/requirements.txt")
)

trigger_image = modal.Image.debian_slim().pip_install("fastapi[standard]>=0.100", "boto3>=1.34")

# ---------------------------------------------------------------------------
# GPU worker
# ---------------------------------------------------------------------------

@app.function(
    image=cv_image,
    gpu="T4",
    timeout=3600,
    secrets=[modal.Secret.from_name("aws-credentials")],
)
def run_pipeline(job_id: str, video_s3_key: str, results_bucket: str) -> dict:
    """Run the full cv pipeline for one job."""
    sys.path.insert(0, "/root")
    import cv.main as cv_main

    cfg_path = os.path.join("/root", "cv", "config.yaml")
    with open(cfg_path) as f:
        cfg = yaml.safe_load(f)

    try:
        cv_main.run(job_id, video_s3_key, results_bucket, cfg)
        return {"status": "done", "job_id": job_id}
    except Exception as exc:
        import boto3
        import json
        s3 = boto3.client("s3")
        key = f"jobs/{job_id}/meta.json"
        try:
            meta = json.loads(s3.get_object(Bucket=results_bucket, Key=key)["Body"].read())
        except Exception:
            meta = {}
        meta.update({"status": "error", "error": str(exc)})
        s3.put_object(Bucket=results_bucket, Key=key,
                      Body=json.dumps(meta), ContentType="application/json")
        raise

# ---------------------------------------------------------------------------
# HTTP trigger
# ---------------------------------------------------------------------------

@app.function(image=trigger_image, secrets=[modal.Secret.from_name("aws-credentials")])
@modal.web_endpoint(method="POST")
def trigger(body: dict) -> dict:
    """Receive job request and spawn GPU worker."""
    job_id = body["job_id"]
    video_s3_key = body["video_s3_key"]
    results_bucket = body["results_bucket"]

    run_pipeline.spawn(job_id, video_s3_key, results_bucket)
    return {"status": "queued", "job_id": job_id}
