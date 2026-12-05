from etics.application.dto import ChatMessage
from tests.fakes.fakes import FakeLLMClient


def test_fake_llm_replays_prepared_responses_and_records_messages() -> None:
    llm = FakeLLMClient([{"answer": 1}])
    messages = [ChatMessage("user", "bonjour")]

    result = llm.generate_structured(messages, {"type": "object"})

    assert result == {"answer": 1}
    assert llm.calls == [messages]
