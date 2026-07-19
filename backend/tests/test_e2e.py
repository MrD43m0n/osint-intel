import requests
import time
import json
import os

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
API_KEY = os.environ.get("API_KEY", None)

HEADERS = {}
if API_KEY:
    HEADERS["X-API-Key"] = API_KEY


def test_sync_pipeline():
    print("\n=== TEST 1: Sync Pipeline (POST /raw-items/ingest-demo) ===")
    resp = requests.post(f"{BASE}/raw-items/ingest-demo", headers=HEADERS)
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Raw items: {data.get('raw_items_created', 'N/A')}")
    print(f"  Events processed: {data.get('events_processed', 'N/A')}")
    assert resp.status_code == 200
    assert data.get("raw_items_created", 0) > 0
    assert data.get("events_processed", 0) > 0
    print("  PASS")


def test_streaming_pipeline():
    print("\n=== TEST 2: Streaming Pipeline (POST /raw-items/ingest-stream) ===")
    resp = requests.post(f"{BASE}/raw-items/ingest-stream", headers=HEADERS)
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Items sent: {data.get('items_sent', 'N/A')}")
    print(f"  Pipeline: {data.get('pipeline', 'N/A')}")
    assert resp.status_code == 200
    if data.get("status") == "kafka_unavailable":
        print("  SKIP (Kafka not available)")
    else:
        assert data.get("items_sent", 0) > 0
    print("  PASS")


def test_realtime_alerts():
    print("\n=== TEST 3: Realtime Alerts (GET /raw-items/alerts/realtime) ===")
    time.sleep(3)
    resp = requests.get(f"{BASE}/raw-items/alerts/realtime", headers=HEADERS)
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Alerts: {data.get('count', 0)}")
    if data.get("alerts"):
        alert = data["alerts"][0]
        print(f"  Sample: severity={alert.get('severity')}, score={alert.get('risk_score')}")
    assert resp.status_code == 200
    print("  PASS")


def test_health():
    print("\n=== TEST 4: Health Check (GET /health) ===")
    resp = requests.get(f"{BASE}/health")
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Health: {data}")
    assert resp.status_code == 200
    assert data["status"] == "ok"
    print("  PASS")


def test_nlp():
    print("\n=== TEST 5: NLP Analysis (POST /nlp/analyze) ===")
    resp = requests.post(f"{BASE}/nlp/analyze", headers=HEADERS, json={
        "text": "Protesta en Lima por alza de precios. Violencia reportada en el centro."
    })
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Event type: {data.get('event_type')}")
    print(f"  Language: {data.get('language')}")
    print(f"  Entities: {list(data.get('entities', {}).keys())}")
    assert resp.status_code == 200
    assert data.get("event_type") in ["security", "social_event", "general"]
    print("  PASS")


def test_unauthorized():
    print("\n=== TEST 6: Unauthorized Access (no API key) ===")
    if not API_KEY:
        print("  SKIP (no API key configured)")
        return
    resp = requests.post(f"{BASE}/raw-items/ingest-demo")
    assert resp.status_code == 401
    print(f"  Status: {resp.status_code} (correctly rejected)")
    print("  PASS")


def test_auth_check():
    print("\n=== TEST 7: Auth Check (GET /auth/check) ===")
    resp = requests.get(f"{BASE}/auth/check", headers=HEADERS)
    data = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Auth: {data}")
    assert resp.status_code == 200
    assert data.get("authenticated") is True
    print("  PASS")


if __name__ == "__main__":
    print("OSINT INTEL - End-to-End Tests")
    print("=" * 50)

    try:
        test_health()
        test_auth_check()
        test_nlp()
        test_sync_pipeline()
        test_unauthorized()
        test_streaming_pipeline()
        test_realtime_alerts()

        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\nTEST FAILED: {e}")
