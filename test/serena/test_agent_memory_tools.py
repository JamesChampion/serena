"""Tests for agent memory tools."""

from pathlib import Path
from unittest.mock import patch

import pytest

from serena.tools.agent_memory_tools import (
    AGENT_NAME_PATTERN,
    AgentMemoriesManager,
    get_agent_memories_manager,
)


class TestAgentNameValidation:
    """Test agent name validation."""

    def test_valid_agent_names(self):
        """Valid agent names should pass validation."""
        valid_names = [
            "bullish-trader",
            "creator",
            "my-agent-123",
            "Agent1",
            "test",
            "a",
            "123",
        ]
        for name in valid_names:
            assert AGENT_NAME_PATTERN.match(name), f"'{name}' should be valid"

    def test_invalid_agent_names(self):
        """Invalid agent names should fail validation."""
        invalid_names = [
            "../etc/passwd",
            "agent/subdir",
            "agent\\name",
            "agent name",
            "agent.name",
            "agent:name",
            "",
            "agent@name",
        ]
        for name in invalid_names:
            assert not AGENT_NAME_PATTERN.match(name), f"'{name}' should be invalid"


class TestAgentMemoriesManager:
    """Test AgentMemoriesManager class."""

    @pytest.fixture
    def temp_home(self, tmp_path: Path):
        """Create a temporary home directory for testing."""
        with patch.object(Path, "home", return_value=tmp_path):
            yield tmp_path

    @pytest.fixture
    def manager(self, temp_home: Path) -> AgentMemoriesManager:
        """Create a manager with temporary home directory."""
        return AgentMemoriesManager()

    def test_get_agent_memory_dir(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test getting agent memory directory path."""
        result = manager.get_agent_memory_dir("test-agent")
        expected = temp_home / ".claude" / "agents" / "memories" / "test-agent"
        assert result == expected

    def test_get_agent_memory_dir_validates_name(self, manager: AgentMemoriesManager):
        """Test that invalid agent names raise ValueError."""
        with pytest.raises(ValueError, match="Invalid agent name"):
            manager.get_agent_memory_dir("../evil")

    def test_get_memory_file_path(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test getting memory file path."""
        result = manager.get_memory_file_path("test-agent", "Context")
        expected = temp_home / ".claude" / "agents" / "memories" / "test-agent" / "Context.md"
        assert result == expected

    def test_get_memory_file_path_strips_md_extension(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test that .md extension is stripped from memory name."""
        result = manager.get_memory_file_path("test-agent", "Context.md")
        expected = temp_home / ".claude" / "agents" / "memories" / "test-agent" / "Context.md"
        assert result == expected

    def test_save_memory_creates_directory(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test that save_memory creates the directory structure."""
        result = manager.save_memory("new-agent", "Context", "#!dsl/v1\n@test:{}")
        assert "written" in result.lower()

        memory_path = temp_home / ".claude" / "agents" / "memories" / "new-agent" / "Context.md"
        assert memory_path.exists()
        assert memory_path.read_text() == "#!dsl/v1\n@test:{}"

    def test_save_memory_overwrites_existing(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test that save_memory overwrites existing content."""
        manager.save_memory("test-agent", "Context", "original content")
        manager.save_memory("test-agent", "Context", "new content")

        memory_path = temp_home / ".claude" / "agents" / "memories" / "test-agent" / "Context.md"
        assert memory_path.read_text() == "new content"

    def test_load_memory_returns_content(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test loading existing memory."""
        manager.save_memory("test-agent", "Skills", "skill content")
        result = manager.load_memory("test-agent", "Skills")
        assert result == "skill content"

    def test_load_memory_not_found(self, manager: AgentMemoriesManager):
        """Test loading non-existent memory returns helpful message."""
        result = manager.load_memory("nonexistent-agent", "Missing")
        assert "not found" in result.lower()
        assert "write_agent_memory" in result

    def test_list_memories_returns_names(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test listing memories for an agent."""
        manager.save_memory("test-agent", "Context", "content1")
        manager.save_memory("test-agent", "Skills", "content2")
        manager.save_memory("test-agent", "Config", "content3")

        result = manager.list_memories("test-agent")
        assert set(result) == {"Context", "Skills", "Config"}

    def test_list_memories_empty_for_new_agent(self, manager: AgentMemoriesManager):
        """Test listing memories for agent with no memories."""
        result = manager.list_memories("nonexistent-agent")
        assert result == []

    def test_list_agents_returns_agent_names(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test listing all agents with memories."""
        manager.save_memory("agent1", "Context", "content")
        manager.save_memory("agent2", "Context", "content")
        manager.save_memory("agent3", "Context", "content")

        result = manager.list_agents()
        assert set(result) == {"agent1", "agent2", "agent3"}

    def test_list_agents_empty_when_no_memories(self, manager: AgentMemoriesManager):
        """Test listing agents when no memories exist."""
        result = manager.list_agents()
        assert result == []

    def test_delete_memory_removes_file(self, manager: AgentMemoriesManager, temp_home: Path):
        """Test deleting a memory."""
        manager.save_memory("test-agent", "ToDelete", "content")
        memory_path = temp_home / ".claude" / "agents" / "memories" / "test-agent" / "ToDelete.md"
        assert memory_path.exists()

        result = manager.delete_memory("test-agent", "ToDelete")
        assert "deleted" in result.lower()
        assert not memory_path.exists()

    def test_delete_memory_not_found(self, manager: AgentMemoriesManager):
        """Test deleting non-existent memory."""
        result = manager.delete_memory("test-agent", "NonExistent")
        assert "not found" in result.lower()


class TestGetAgentMemoriesManager:
    """Test singleton pattern for AgentMemoriesManager."""

    def test_returns_same_instance(self):
        """Test that get_agent_memories_manager returns a singleton."""
        # Reset the singleton for this test
        from serena.tools.agent_memory_tools import _AgentMemoriesManagerHolder

        _AgentMemoriesManagerHolder.instance = None

        manager1 = get_agent_memories_manager()
        manager2 = get_agent_memories_manager()
        assert manager1 is manager2
