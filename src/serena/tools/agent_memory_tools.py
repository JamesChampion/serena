"""
Agent-specific memory tools for Claude Code agents.

These tools allow agents to persist memories at ~/.claude/agents/memories/{agent_name}/
independent of any Serena project context.
"""

import re
from pathlib import Path
from typing import Literal

from serena.constants import SERENA_FILE_ENCODING
from serena.tools import Tool, ToolMarkerDoesNotRequireActiveProject

# Validation pattern for agent names: alphanumeric and hyphens only
AGENT_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9-]+$")


class AgentMemoriesManager:
    """
    Manages agent-specific memories stored at ~/.claude/agents/memories/{agent_name}/.
    """

    def __init__(self) -> None:
        self._base_path = Path.home() / ".claude" / "agents" / "memories"
        self._encoding = SERENA_FILE_ENCODING

    @staticmethod
    def _validate_agent_name(agent_name: str) -> None:
        """Validate agent name to prevent path traversal attacks."""
        if not AGENT_NAME_PATTERN.match(agent_name):
            raise ValueError(f"Invalid agent name '{agent_name}'. " "Agent names must contain only alphanumeric characters and hyphens.")

    def get_agent_memory_dir(self, agent_name: str) -> Path:
        """Get the memory directory for a specific agent."""
        self._validate_agent_name(agent_name)
        return self._base_path / agent_name

    def get_memory_file_path(self, agent_name: str, name: str) -> Path:
        """Get the full path to a memory file for a specific agent."""
        # Strip all .md from the name (models sometimes include it, sometimes not)
        name = name.replace(".md", "")
        filename = f"{name}.md"
        return self.get_agent_memory_dir(agent_name) / filename

    def load_memory(self, agent_name: str, name: str) -> str:
        """Load a memory file for a specific agent."""
        memory_file_path = self.get_memory_file_path(agent_name, name)
        if not memory_file_path.exists():
            return (
                f"Memory file '{name}' not found for agent '{agent_name}'. "
                "Consider creating it with the `write_agent_memory` tool if you need it."
            )
        with open(memory_file_path, encoding=self._encoding) as f:
            return f.read()

    def save_memory(self, agent_name: str, name: str, content: str) -> str:
        """Save a memory file for a specific agent, creating directory if needed."""
        agent_dir = self.get_agent_memory_dir(agent_name)
        agent_dir.mkdir(parents=True, exist_ok=True)
        memory_file_path = self.get_memory_file_path(agent_name, name)
        with open(memory_file_path, "w", encoding=self._encoding) as f:
            f.write(content)
        return f"Memory '{name}' written for agent '{agent_name}'."

    def list_memories(self, agent_name: str) -> list[str]:
        """List all memories for a specific agent."""
        agent_dir = self.get_agent_memory_dir(agent_name)
        if not agent_dir.exists():
            return []
        return [f.name.replace(".md", "") for f in agent_dir.iterdir() if f.is_file()]

    def list_agents(self) -> list[str]:
        """List all agents that have memories stored."""
        if not self._base_path.exists():
            return []
        return [d.name for d in self._base_path.iterdir() if d.is_dir()]

    def delete_memory(self, agent_name: str, name: str) -> str:
        """Delete a memory file for a specific agent."""
        memory_file_path = self.get_memory_file_path(agent_name, name)
        if not memory_file_path.exists():
            return f"Memory file '{name}' not found for agent '{agent_name}'."
        memory_file_path.unlink()
        return f"Memory '{name}' deleted for agent '{agent_name}'."


# Singleton holder class to avoid global statement
class _AgentMemoriesManagerHolder:
    instance: AgentMemoriesManager | None = None


def get_agent_memories_manager() -> AgentMemoriesManager:
    """Get the singleton AgentMemoriesManager instance."""
    if _AgentMemoriesManagerHolder.instance is None:
        _AgentMemoriesManagerHolder.instance = AgentMemoriesManager()
    return _AgentMemoriesManagerHolder.instance


class WriteAgentMemoryTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Writes a named memory for a Claude Code agent to ~/.claude/agents/memories/{agent_name}/.
    """

    def apply(self, agent_name: str, memory_file_name: str, content: str, max_answer_chars: int = -1) -> str:
        """
        Write a memory for a Claude Code agent. The memory will be stored at
        ~/.claude/agents/memories/{agent_name}/{memory_file_name}.md.

        :param agent_name: The agent identifier (e.g., "bullish-trader"). Must be alphanumeric with hyphens only.
        :param memory_file_name: The name of the memory file (e.g., "Context", "Skills", "Config").
        :param content: The content to write (recommended: #!dsl/v1 format for token efficiency).
        :param max_answer_chars: Maximum allowed content length (-1 uses default from config).
        """
        if max_answer_chars == -1:
            max_answer_chars = self.agent.serena_config.default_max_tool_answer_chars
        if len(content) > max_answer_chars:
            raise ValueError(
                f"Content for {memory_file_name} is too long. Max length is {max_answer_chars} characters. "
                "Please make the content shorter."
            )

        manager = get_agent_memories_manager()
        return manager.save_memory(agent_name, memory_file_name, content)


class ReadAgentMemoryTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Reads a memory for a Claude Code agent from ~/.claude/agents/memories/{agent_name}/.
    """

    def apply(self, agent_name: str, memory_file_name: str) -> str:
        """
        Read a memory file for a Claude Code agent.

        :param agent_name: The agent identifier (e.g., "bullish-trader").
        :param memory_file_name: The name of the memory file (e.g., "Context").
        """
        manager = get_agent_memories_manager()
        return manager.load_memory(agent_name, memory_file_name)


class ListAgentMemoriesTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Lists all memories for a specific Claude Code agent.
    """

    def apply(self, agent_name: str) -> str:
        """
        List all memory files for a Claude Code agent.

        :param agent_name: The agent identifier (e.g., "bullish-trader").
        :return: JSON array of memory names (without .md extension).
        """
        manager = get_agent_memories_manager()
        return self._to_json(manager.list_memories(agent_name))


class ListAgentsTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Lists all Claude Code agents that have stored memories.
    """

    def apply(self) -> str:
        """
        List all agent names that have memories stored at ~/.claude/agents/memories/.

        :return: JSON array of agent names.
        """
        manager = get_agent_memories_manager()
        return self._to_json(manager.list_agents())


class DeleteAgentMemoryTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Deletes a memory for a Claude Code agent.
    """

    def apply(self, agent_name: str, memory_file_name: str) -> str:
        """
        Delete a memory file for a Claude Code agent. Should only be used when explicitly requested.

        :param agent_name: The agent identifier (e.g., "bullish-trader").
        :param memory_file_name: The name of the memory file to delete.
        """
        manager = get_agent_memories_manager()
        return manager.delete_memory(agent_name, memory_file_name)


class EditAgentMemoryTool(Tool, ToolMarkerDoesNotRequireActiveProject):
    """
    Edits a memory for a Claude Code agent using literal or regex replacement.
    """

    def apply(
        self,
        agent_name: str,
        memory_file_name: str,
        needle: str,
        repl: str,
        mode: Literal["literal", "regex"],
    ) -> str:
        r"""
        Replaces content in a Claude Code agent's memory file.

        :param agent_name: The agent identifier (e.g., "bullish-trader").
        :param memory_file_name: The name of the memory file to edit.
        :param needle: The string or regex pattern to search for.
            If `mode` is "literal", this string will be matched exactly.
            If `mode` is "regex", this string will be treated as a regular expression
            (syntax of Python's `re` module, with flags DOTALL and MULTILINE enabled).
        :param repl: The replacement string (verbatim).
        :param mode: Either "literal" or "regex", specifying how the `needle` parameter is interpreted.
        """
        manager = get_agent_memories_manager()
        memory_path = manager.get_memory_file_path(agent_name, memory_file_name)

        if not memory_path.exists():
            return f"Memory file '{memory_file_name}' not found for agent '{agent_name}'."

        with open(memory_path, encoding=SERENA_FILE_ENCODING) as f:
            content = f.read()

        if mode == "literal":
            regex = re.escape(needle)
        elif mode == "regex":
            regex = needle
        else:
            raise ValueError(f"Invalid mode: '{mode}', expected 'literal' or 'regex'.")

        # Escape backslashes in replacement
        repl_escaped = repl.replace("\\", "\\\\")
        # Convert $!1, $!2, etc. to \1, \2, etc. for backreferences
        repl_escaped = re.sub(r"\$!(\d+)", r"\\1", repl_escaped)

        updated_content, n = re.subn(regex, repl_escaped, content, flags=re.DOTALL | re.MULTILINE)

        if n == 0:
            return f"No matches found for the given pattern in memory '{memory_file_name}' for agent '{agent_name}'."

        with open(memory_path, "w", encoding=SERENA_FILE_ENCODING) as f:
            f.write(updated_content)

        return f"Replaced {n} occurrence(s) in memory '{memory_file_name}' for agent '{agent_name}'."
