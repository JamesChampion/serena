#!plan/v1
## Agent Memory Tools for Serena

@meta:{
  $ticket:SERENA-AGENT-MEM
  $author:claude
  $date:2025-12-09
  $status:PROPOSED
}

@problem:{
  $current:serena.mem writes to project-scoped memories ({project}/.serena/memories/)
  $need:Claude Code agents need persistent memories at ~/.claude/agents/memories/{agent_name}/
  $gap:agents have @req.mem!!! instructions but no tool to write to agent-specific paths
  $result:agent memories not persisting across sessions
}

@solution:{
  $approach:add new agent-specific memory tools alongside existing project memory tools
  $pattern:mirror existing WriteMemoryTool/ReadMemoryTool API
  $path:~/.claude/agents/memories/{agent_name}/
  $files:Context.md,Skills.md,Config.md (standard)|custom memories allowed
}

@implementation:{

  phase1.tools:{
    $file:src/serena/tools/agent_memory_tools.py
    $classes:[
      WriteAgentMemoryTool,
      ReadAgentMemoryTool,
      ListAgentMemoriesTool,
      DeleteAgentMemoryTool,
      EditAgentMemoryTool
    ]
    $params:{
      agent_name:str=>agent identifier (e.g. "bullish-trader")
      memory_file_name:str=>memory file (e.g. "Context")
      content:str=>dsl/v1 formatted content
    }
  }

  phase2.manager:{
    $file:src/serena/tools/agent_memory_tools.py
    $class:AgentMemoriesManager
    $base_path:Path.home() / ".claude/agents/memories"
    $methods:[
      get_agent_memory_dir(agent_name)->Path,
      get_memory_file_path(agent_name,name)->Path,
      load_memory(agent_name,name)->str,
      save_memory(agent_name,name,content)->str,
      list_memories(agent_name)->list[str],
      list_agents()->list[str],
      delete_memory(agent_name,name)->str
    ]
  }

  phase3.registration:{
    $file:src/serena/mcp_server.py (or equivalent registration point)
    $tools:[
      write_agent_memory,
      read_agent_memory,
      list_agent_memories,
      list_agents,
      delete_agent_memory,
      edit_agent_memory
    ]
    $naming:mcp__serena__write_agent_memory, etc.
  }

  phase4.testing:{
    $file:test/tools/test_agent_memory_tools.py
    $cases:[
      test_write_creates_directory,
      test_write_saves_content,
      test_read_returns_content,
      test_read_missing_returns_helpful_message,
      test_list_memories_for_agent,
      test_list_all_agents,
      test_delete_removes_file,
      test_edit_replaces_content
    ]
  }
}

@api_design:{

  write_agent_memory:{
    $params:(agent_name:str, memory_file_name:str, content:str, max_answer_chars:int=-1)
    $returns:str confirmation
    $behavior:creates dir if not exists|overwrites if exists
    $example:write_agent_memory("bullish-trader", "Context", "#!dsl/v1\n@state:{...}")
  }

  read_agent_memory:{
    $params:(agent_name:str, memory_file_name:str)
    $returns:str content or "not found" message
    $example:read_agent_memory("bullish-trader", "Context")
  }

  list_agent_memories:{
    $params:(agent_name:str)
    $returns:str comma-separated list of memory names
    $example:list_agent_memories("bullish-trader") => "Context,Skills,Config"
  }

  list_agents:{
    $params:()
    $returns:str comma-separated list of agent names with memories
    $example:list_agents() => "bullish-trader,creator,maintainer"
  }

  delete_agent_memory:{
    $params:(agent_name:str, memory_file_name:str)
    $returns:str confirmation
  }

  edit_agent_memory:{
    $params:(agent_name:str, memory_file_name:str, needle:str, repl:str, mode:Literal["literal","regex"])
    $returns:str confirmation
  }
}

@file_structure:{
  ~/.claude/agents/memories/
    bullish-trader/
      Context.md
      Skills.md
      Config.md
    creator/
      Context.md
      Skills.md
      Config.md
    maintainer/
      Context.md
      ...
}

@agent_integration:{
  $current_dsl:@req.mem!!!:{$path:~/.claude/agents/memories/{name}/ on init=>R(*) on ret=>S(*)}
  $new_usage:{
    on init=>mcp__serena__list_agent_memories({name})->read each
    on ret=>mcp__serena__write_agent_memory({name},"Context",content)
  }
  $tool_access:add "serena.agent_mem" to agent tools list
}

@dependencies:{
  $python:pathlib (stdlib)
  $serena:Tool base class, ReplaceContentTool pattern
  $none_external:no new dependencies required
}

@risks:{
  path_traversal:{
    $risk:agent_name could contain ../
    $mitigation:validate agent_name is alphanumeric+hyphen only
  }
  permissions:{
    $risk:~/.claude may have restricted perms
    $mitigation:use Path.home() and handle PermissionError gracefully
  }
}

@acceptance_criteria:{
  1=>tools registered and callable via MCP
  2=>write creates directory structure automatically
  3=>read/write/list/delete all functional
  4=>existing project memories unaffected
  5=>tests pass
  6=>agent can persist and retrieve memories across sessions
}

@estimated_scope:{
  $new_files:1 (agent_memory_tools.py)
  $modified_files:1-2 (registration, possibly __init__.py)
  $test_files:1
  $loc:~150-200
}
