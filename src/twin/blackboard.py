"""Typed coordination blackboard for all agent messages."""

from collections import defaultdict

from schemas.agents import BlackboardMessage


class CoordinationLayer:
    """Store and retrieve typed inter-agent messages by cycle and kind."""

    def __init__(self) -> None:
        """Initialize an empty in-memory coordination layer."""

        self._messages: dict[str, list[BlackboardMessage]] = defaultdict(list)

    def write(self, message: BlackboardMessage) -> None:
        """Persist one typed message in the shared blackboard."""

        self._messages[str(message.cycle_id)].append(message)

    def messages_for(self, cycle_id: str) -> list[BlackboardMessage]:
        """Return messages for a cycle in insertion order."""

        return list(self._messages.get(cycle_id, []))

    def read_kind(self, cycle_id: str, kind: str) -> list[BlackboardMessage]:
        """Return typed messages matching a kind in one cycle."""

        return [message for message in self.messages_for(cycle_id) if message.kind == kind]
