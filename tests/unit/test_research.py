"""Unit tests for the research pipeline."""

from unittest.mock import MagicMock, patch


def test_search_trends_success():
    from avc.pipeline.research import search_trends

    mock_results = [
        {"title": "Trending Topic", "body": "Something viral is happening"},
    ]
    with patch("avc.pipeline.research.DDGS") as mock_ddgs:
        instance = MagicMock()
        instance.text.return_value = mock_results
        mock_ddgs.return_value = instance
        result = search_trends("viral trends")
        assert "Trending Topic" in result


def test_search_trends_no_results():
    from avc.pipeline.research import search_trends

    with patch("avc.pipeline.research.DDGS") as mock_ddgs:
        instance = MagicMock()
        instance.text.return_value = []
        mock_ddgs.return_value = instance
        result = search_trends("nonexistent")
        assert "No results" in result
