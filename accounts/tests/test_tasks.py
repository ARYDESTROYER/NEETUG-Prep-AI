from accounts.tasks import purge_expired_guests


def test_guest_retention_task_forwards_explicit_bounds_to_the_purge_service(monkeypatch):
    calls = []

    def fake_purge(*, grace_days, batch_size):
        calls.append((grace_days, batch_size))
        return {"learners_deleted": 3, "sessions_deleted": 4}

    monkeypatch.setattr("accounts.tasks.purge_expired_guest_learners", fake_purge)

    result = purge_expired_guests(grace_days=14, batch_size=25)

    assert result == {"learners_deleted": 3, "sessions_deleted": 4}
    assert calls == [(14, 25)]
