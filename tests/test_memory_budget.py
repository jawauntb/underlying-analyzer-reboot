from app._perf import TTLCache, ttl_cached


def test_oversize_payload_not_retained():
    cache = TTLCache(60, max_bytes=1024)
    cache.set("large", "x" * 4096)
    assert cache.get("large") is None
    assert cache._bytes == 0


def test_total_bytes_bounded_and_replacement_accounted():
    cache = TTLCache(60, max_bytes=2048)
    for i in range(50):
        cache.set(i, bytes(500))
        assert cache._bytes <= cache.max_bytes
    cache.set(49, bytes(200))
    assert cache.get(49) == bytes(200)
    assert cache._bytes == sum(e.size_bytes for e in cache._store.values())
    cache.clear()
    assert cache._bytes == 0


def test_unrelated_expired_keys_are_evicted(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("app._perf.time.monotonic", lambda: clock[0])
    cache = TTLCache(10)
    cache.set("old", "payload")
    clock[0] += 11
    cache.set("new", "payload")
    assert "old" not in cache._store
    assert cache.get("new") == "payload"


def test_per_entry_ttl(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("app._perf.time.monotonic", lambda: clock[0])
    cache = TTLCache(60)
    cache.set("short", "payload", ttl_seconds=1)
    clock[0] += 2
    assert cache.get("short") is None


def test_unhashable_arguments_bypass_memoization():
    @ttl_cached(60)
    def identity(value):
        return value

    assert identity([1, 2]) == [1, 2]
