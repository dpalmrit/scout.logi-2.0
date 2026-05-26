import json
import pytest
from io import BytesIO
from unittest.mock import MagicMock
from cv import checkpoint


def _mock_s3(data=None):
    """Return a mock boto3 S3 client."""
    mock = MagicMock()
    if data is not None:
        mock.get_object.return_value = {
            'Body': BytesIO(json.dumps(data).encode())
        }
    else:
        err_cls = type('NoSuchKey', (Exception,), {})
        mock.exceptions.NoSuchKey = err_cls
        mock.get_object.side_effect = err_cls('not found')
    return mock


def test_save_writes_correct_s3_key():
    s3 = MagicMock()
    state = {'tracks': {'1': [{'x': 10.0}]}, 'team_assignments': {'1': 'A'}}
    checkpoint.save('job123', 500, 20.0, state, 'my-bucket', s3_client=s3)
    call_kwargs = s3.put_object.call_args.kwargs
    assert call_kwargs['Key'] == 'jobs/job123/checkpoint.json'
    assert call_kwargs['Bucket'] == 'my-bucket'
    body = json.loads(call_kwargs['Body'])
    assert body['frame_idx'] == 500
    assert body['pts_offset'] == 20.0
    assert body['tracks'] == state['tracks']
    assert body['team_assignments'] == state['team_assignments']
    assert 'checkpoint_ts' in body


def test_load_returns_none_when_missing():
    s3 = _mock_s3(data=None)
    assert checkpoint.load('job999', 'bucket', s3_client=s3) is None


def test_load_returns_state_when_present():
    data = {'frame_idx': 1000, 'pts_offset': 40.0, 'tracks': {}, 'team_assignments': {}}
    s3 = _mock_s3(data=data)
    result = checkpoint.load('job123', 'bucket', s3_client=s3)
    assert result['frame_idx'] == 1000
    assert result['pts_offset'] == 40.0


def test_should_checkpoint_at_interval():
    assert checkpoint.should_checkpoint(500, 500) is True
    assert checkpoint.should_checkpoint(1000, 500) is True
    assert checkpoint.should_checkpoint(499, 500) is False
    assert checkpoint.should_checkpoint(0, 500) is False


def test_roundtrip():
    state = {
        'tracks': {'7': [{'img_x': 100.0, 'pts': 3.2}]},
        'team_assignments': {'7': 'B'},
        'ball_states': [{'x': 50.0, 'y': 30.0}],
    }
    saved_body = {}

    def capture_put(**kwargs):
        saved_body['data'] = json.loads(kwargs['Body'])

    s3_save = MagicMock()
    s3_save.put_object.side_effect = lambda **kw: capture_put(**kw)
    checkpoint.save('jobX', 250, 10.0, state, 'bkt', s3_client=s3_save)

    s3_load = MagicMock()
    s3_load.get_object.return_value = {'Body': BytesIO(json.dumps(saved_body['data']).encode())}
    result = checkpoint.load('jobX', 'bkt', s3_client=s3_load)

    assert result['tracks'] == state['tracks']
    assert result['team_assignments'] == state['team_assignments']
    assert result['frame_idx'] == 250
