from unittest.mock import MagicMock


class TestSpikeDetector:
    def _setup_mock_db(self, counts):
        mock_db = MagicMock()
        q = mock_db.query.return_value
        f = MagicMock()
        f.count.side_effect = counts
        f.filter.return_value = f
        q.filter.return_value = f
        return mock_db

    def test_detect_spike_normal(self):
        from app.services.spike_detector import detect_spike

        mock_db = self._setup_mock_db([5, 30])

        result = detect_spike(mock_db, event_type="security")
        assert "recent" in result
        assert "baseline" in result
        assert "spike_score" in result
        assert "is_spike" in result
        assert result["recent"] == 5
        assert result["baseline"] > 0

    def test_detect_spike_no_filter(self):
        from app.services.spike_detector import detect_spike

        mock_db = self._setup_mock_db([10, 60])

        result = detect_spike(mock_db)
        assert result["recent"] == 10

    def test_detect_spike_baseline_zero(self):
        from app.services.spike_detector import detect_spike

        mock_db = self._setup_mock_db([100, 0])

        result = detect_spike(mock_db, event_type="security", location="Lima")
        assert result["recent"] == 100
        assert result["baseline"] == 1  # codigo retorna 1 cuando count=0

    def test_detect_spike_high(self):
        from app.services.spike_detector import detect_spike

        mock_db = self._setup_mock_db([500, 60])

        result = detect_spike(mock_db, event_type="security", location="Lima")
        assert result["is_spike"] is True
