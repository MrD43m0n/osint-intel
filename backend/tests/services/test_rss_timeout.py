"""PR-36: cada feed RSS se descarga con timeout; un feed caído no detiene a los demás."""
from unittest.mock import MagicMock, patch

import requests

from app.services import ingestion_service as ing

RSS_OK = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>t</title>
<item><title>Noticia</title><link>https://ok.pe/1</link><description>d</description></item>
</channel></rss>"""


def test_each_feed_is_fetched_with_timeout():
    resp = MagicMock(content=RSS_OK)
    with patch.object(ing, "RSS_FEEDS_PERU", ["https://ok.pe/rss"]), \
         patch.object(ing.requests, "get", return_value=resp) as get:
        ing.fetch_rss_peru()
    assert get.call_args.kwargs["timeout"] == (5, 10)


def test_timeout_on_one_feed_does_not_stop_the_others():
    good = MagicMock(content=RSS_OK)

    def fake_get(url, timeout):
        if "caido" in url:
            raise requests.Timeout("colgado")
        return good

    with patch.object(ing, "RSS_FEEDS_PERU", ["https://caido.pe/rss", "https://ok.pe/rss"]), \
         patch.object(ing.requests, "get", side_effect=fake_get):
        items = ing.fetch_rss_peru()
    assert [i["title"] for i in items] == ["Noticia"]
