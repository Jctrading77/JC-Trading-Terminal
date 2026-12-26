import asyncio
import json

from app import order_flow_stream


class FakeWebSocket:
    def __init__(self, messages):
        self.messages = iter(messages)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.messages)
        except StopIteration:
            raise StopAsyncIteration


def test_consumer_persists_trade_messages_and_updates_status(monkeypatch):
    stored = []

    def fake_record_trade(trade):
        stored.append(trade)
        return True

    monkeypatch.setattr(order_flow_stream, "record_trade", fake_record_trade)
    order_flow_stream._STATUS.update({
        "received_trades": 0,
        "stored_trades": 0,
        "last_trade_time_ms": None,
    })
    payload = {
        "channel": "trades",
        "data": [{
            "coin": "BTC", "side": "B", "px": "50000",
            "sz": "0.01", "time": 1700000000000, "tid": 123,
        }],
    }

    asyncio.run(order_flow_stream._consume_messages(
        FakeWebSocket([json.dumps(payload)])
    ))

    assert len(stored) == 1
    assert order_flow_stream._STATUS["received_trades"] == 1
    assert order_flow_stream._STATUS["stored_trades"] == 1
    assert order_flow_stream._STATUS["last_trade_time_ms"] == 1700000000000


def test_consumer_ignores_non_trade_and_malformed_messages(monkeypatch):
    monkeypatch.setattr(order_flow_stream, "record_trade", lambda trade: True)
    order_flow_stream._STATUS.update({
        "received_trades": 0,
        "stored_trades": 0,
        "last_trade_time_ms": None,
    })
    messages = [
        "{not-json",
        json.dumps({"channel": "subscriptionResponse", "data": {}}),
        json.dumps({"channel": "trades", "data": "invalid"}),
    ]

    asyncio.run(order_flow_stream._consume_messages(FakeWebSocket(messages)))

    assert order_flow_stream._STATUS["received_trades"] == 0
    assert order_flow_stream._STATUS["stored_trades"] == 0
