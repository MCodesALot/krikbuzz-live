from unittest.mock import Mock

from app.services.websocket_manager import ConnectionManager


def test_register_connection():
    manager = ConnectionManager()

    connection = manager.register(Mock(), "demo")

    assert manager.connection_count("demo") == 1
    assert connection.last_seq == 0


def test_multiple_connections():
    manager = ConnectionManager()

    for _ in range(50):
        manager.register(Mock(), "demo")

    assert manager.connection_count("demo") == 50


def test_broadcast_to_all_clients():
    manager = ConnectionManager()

    clients = [
        manager.register(Mock(), "demo")
        for _ in range(50)
    ]

    message = {"type": "ball", "seq": 1}

    manager.broadcast("demo", message)

    for client in clients:
        assert client.queue.get_nowait() == message


def test_match_isolation():
    manager = ConnectionManager()

    first = manager.register(Mock(), "demo")
    second = manager.register(Mock(), "other")

    message = {"type": "ball", "seq": 1}

    manager.broadcast("demo", message)

    assert first.queue.get_nowait() == message
    assert second.queue.empty()


def test_message_ordering():
    manager = ConnectionManager()

    client = manager.register(Mock(), "demo")

    for seq in range(1, 11):
        manager.broadcast(
            "demo",
            {"type": "ball", "seq": seq},
        )

    sequences = [
        client.queue.get_nowait()["seq"]
        for _ in range(10)
    ]

    assert sequences == list(range(1, 11))


def test_disconnect():
    manager = ConnectionManager()

    client = manager.register(Mock(), "demo")

    manager.disconnect(client)

    assert manager.connection_count("demo") == 0
    assert "demo" not in manager.connections


def test_reconnect_sequence():
    manager = ConnectionManager()

    client = manager.register(
        Mock(),
        "demo",
        since=100,
    )

    assert client.last_seq == 100


def test_slow_client_isolation():
    manager = ConnectionManager()

    slow = manager.register(Mock(), "demo")
    fast = manager.register(Mock(), "demo")

    for seq in range(1, 258):
        message = {"type": "ball", "seq": seq}

        manager.broadcast("demo", message)

        assert fast.queue.get_nowait() == message

    assert slow.overflowed is True
    assert slow.queue.qsize() == 256
    assert fast.overflowed is False