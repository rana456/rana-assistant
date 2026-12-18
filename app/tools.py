from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Tool:
    """A function the model can call, described with a JSON schema."""

    name: str
    description: str
    parameters: dict
    fn: Callable[..., Any]

    def spec(self) -> dict:
        return {
            "toolSpec": {
                "name": self.name,
                "description": self.description,
                "inputSchema": {"json": self.parameters},
            }
        }
