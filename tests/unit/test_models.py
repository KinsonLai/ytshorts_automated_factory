"""Unit tests for data models."""

from avc.models.enrichment import EnrichmentConfig
from avc.models.video_spec import VideoSpec, VideoSpecCreate


def test_enrichment_defaults():
    e = EnrichmentConfig()
    assert not e.countdown_enabled
    assert not e.has_quiz


def test_enrichment_quiz():
    e = EnrichmentConfig(quiz_question="What?", quiz_answer="42")
    assert e.has_quiz


def test_video_spec_create():
    s = VideoSpecCreate(
        title="Test Title #shorts",
        script="This is a test script for the video.",
        description="Test description #test",
        hook_text="Wait for it",
        image_query="test image",
    )
    assert s.title == "Test Title #shorts"
    assert s.enrichment == EnrichmentConfig()


def test_video_spec_with_id():
    s = VideoSpec(
        id="spec_123",
        title="Test #shorts",
        script="Test script content here.",
        description="Desc",
        hook_text="Hook",
        image_query="query",
    )
    assert s.id == "spec_123"
    assert s.created_at is not None
