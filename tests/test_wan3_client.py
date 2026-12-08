import pytest

from services.wan3_client import Wan3Client


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_submit_uses_documented_wavespeed_wan3_route(monkeypatch):
    client = Wan3Client(api_key="test-key")
    captured = {}

    def fake_post(url, json, timeout):
        captured.update(url=url, payload=json, timeout=timeout)
        return FakeResponse({"data": {"id": "prediction-123"}})

    monkeypatch.setattr(client.session, "post", fake_post)
    task_id = client.submit(
        "A cinematic test scene",
        duration=8,
        aspect_ratio="9:16",
        resolution="720p",
        enable_audio=False,
    )

    assert task_id == "prediction-123"
    assert captured["url"] == "https://api.wavespeed.ai/api/v3/alibaba/wan-3.0/text-to-video"
    assert captured["payload"]["duration"] == 8
    assert captured["payload"]["aspect_ratio"] == "9:16"
    assert captured["payload"]["resolution"] == "720p"
    assert captured["payload"]["generate_audio"] is False


@pytest.mark.parametrize("duration", [1, 31])
def test_submit_rejects_duration_outside_provider_limits(duration):
    client = Wan3Client(api_key="test-key")
    with pytest.raises(ValueError, match="between 2 and 30"):
        client.submit("test", duration=duration)


def test_submit_rejects_unsupported_resolution():
    client = Wan3Client(api_key="test-key")
    with pytest.raises(ValueError, match="resolution"):
        client.submit("test", resolution="4k")


def test_wait_returns_completed_output(monkeypatch):
    client = Wan3Client(api_key="test-key")
    monkeypatch.setattr(
        client.session,
        "get",
        lambda url, timeout: FakeResponse({"data": {"status": "completed", "outputs": ["https://cdn.example/video.mp4"]}}),
    )

    assert client.wait("prediction-123") == "https://cdn.example/video.mp4"


def test_wait_raises_for_terminal_failure(monkeypatch):
    client = Wan3Client(api_key="test-key")
    monkeypatch.setattr(
        client.session,
        "get",
        lambda url, timeout: FakeResponse({"data": {"status": "failed", "error": "provider error"}}),
    )

    with pytest.raises(RuntimeError, match="status=failed"):
        client.wait("prediction-123")

def test_submit_image_uses_documented_wan3_image_to_video_route(monkeypatch):
    client = Wan3Client(api_key="test-key")
    captured = {}

    def fake_post(url, json, timeout):
        captured.update(url=url, payload=json, timeout=timeout)
        return FakeResponse({"data": {"id": "image-prediction-456"}})

    monkeypatch.setattr(client.session, "post", fake_post)
    task_id = client.submit_image(
        "Animate gently; preserve the source image",
        image="https://cdn.example/source.png",
        duration=5,
        aspect_ratio="9:16",
        resolution="720p",
        enable_audio=False,
    )

    assert task_id == "image-prediction-456"
    assert captured["url"] == "https://api.wavespeed.ai/api/v3/alibaba/wan-3.0/image-to-video"
    assert captured["payload"]["image"] == "https://cdn.example/source.png"
    assert captured["payload"]["duration"] == 5
    assert captured["payload"]["aspect_ratio"] == "9:16"
    assert captured["payload"]["resolution"] == "720p"
    assert captured["payload"]["generate_audio"] is False
