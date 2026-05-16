#!plan/v1
## Claude Agent Memory MCP Server (Rust)

@meta:{
  $repo:~/repos/claude-agent-memory
  $type:standalone Rust MCP server
  $purpose:manage agent memories at ~/.claude/agents/memories/{agent_name}/
}

@rationale:{
  $why_separate_repo:{
    - Agent memories are Claude Code concept, not Serena-specific
    - Standalone MCP server usable by anyone
    - Clean Rust project without Python mixing
    - Publishable to crates.io
  }
  $why_rust:{
    - User preference (RUST > Python)
    - Single binary distribution
    - Performance + safety
    - No Python runtime dependency
  }
}

@structure:{
  claude-agent-memory/
    Cargo.toml
    src/
      main.rs           # MCP server entry, stdio transport
      lib.rs            # Library exports
      manager.rs        # AgentMemoriesManager
      tools.rs          # Tool implementations
      error.rs          # Error types
    tests/
      integration.rs    # Integration tests
    README.md
    LICENSE
    .github/
      workflows/
        ci.yml          # Build, test, clippy, fmt
        release.yml     # Binary releases
}

@dependencies:{
  rmcp = "0.1"           # Official Rust MCP SDK
  rmcp-macros = "0.1"    # Tool macros
  tokio = { version = "1", features = ["full"] }
  serde = { version = "1", features = ["derive"] }
  serde_json = "1"
  regex = "1"
  dirs = "5"             # Cross-platform home directory
  anyhow = "1"           # Error handling
  thiserror = "1"        # Custom errors
  tracing = "0.1"        # Logging
  tracing-subscriber = "0.3"
}

@tools:{
  write_agent_memory:{
    $params:(agent_name:str, memory_file_name:str, content:str)
    $returns:confirmation string
    $note:creates dir structure if needed
  }
  read_agent_memory:{
    $params:(agent_name:str, memory_file_name:str)
    $returns:content or "not found" message
  }
  list_agent_memories:{
    $params:(agent_name:str)
    $returns:JSON array of memory names
  }
  list_agents:{
    $params:()
    $returns:JSON array of agent names
  }
  delete_agent_memory:{
    $params:(agent_name:str, memory_file_name:str)
    $returns:confirmation or "not found" message
  }
  edit_agent_memory:{
    $params:(agent_name:str, memory_file_name:str, needle:str, repl:str, mode:Literal["literal","regex"])
    $returns:replacement count message
  }
}

@security:{
  path_traversal:{
    $validation:agent_name must match ^[a-zA-Z0-9-]+$
    $impl:validate before any path construction
  }
  permissions:{
    $approach:graceful error handling for permission issues
  }
}

@implementation_phases:{
  phase1:{
    $name:Project scaffolding
    $tasks:[
      "cargo init claude-agent-memory",
      "Add dependencies to Cargo.toml",
      "Create module structure",
      "Setup error types"
    ]
  }
  phase2:{
    $name:AgentMemoriesManager
    $tasks:[
      "Implement manager struct",
      "Path validation",
      "CRUD operations",
      "Unit tests"
    ]
  }
  phase3:{
    $name:MCP tools
    $tasks:[
      "Implement 6 tools using rmcp macros",
      "Wire up to manager",
      "Tool descriptions for LLM"
    ]
  }
  phase4:{
    $name:MCP server
    $tasks:[
      "Main entry point",
      "Stdio transport setup",
      "Tracing/logging"
    ]
  }
  phase5:{
    $name:Testing + CI
    $tasks:[
      "Integration tests",
      "GitHub Actions workflow",
      "README documentation"
    ]
  }
}

@decisions:{
  max_answer_chars:YES - implement with config, default 32768, env override AGENT_MEMORY_MAX_CHARS
  mcp_resources:YES - expose memories as browsable agent-memory://{agent}/{memory}
  mcp_prompts:DEFER to v2 unless user wants now
  release_strategy:GitHub releases (multi-platform) + crates.io
}

---
## Opus 4.5 Review Summary

@approved:{
  - rmcp as dependency (lock version 0.11.x)
  - Project structure (with enhancements below)
  - Security approach (enhanced with memory_name validation)
}

@changes_from_review:{
  error_handling:{
    $before:anyhow + thiserror
    $after:thiserror ONLY - typed errors for MCP protocol responses
  }
  structure:{
    $before:single tools.rs
    $after:split into tools/mod.rs, write.rs, read.rs, list.rs, delete.rs, edit.rs
  }
  security:{
    $added:[
      "memory_name validation (^[a-zA-Z0-9_-]+$)",
      "reserved name rejection (., .., CON, PRN, etc.)",
      "path length limits"
    ]
  }
  features:{
    $added:"MCP resources for browsability"
  }
}

@enhanced_structure:{
  claude-agent-memory/
    Cargo.toml
    Cargo.lock              # Commit for reproducible builds
    src/
      main.rs               # Entry point, server init
      lib.rs                # Public API
      manager.rs            # AgentMemoriesManager
      tools/
        mod.rs
        write.rs
        read.rs
        list.rs
        delete.rs
        edit.rs
      error.rs              # Typed errors (thiserror)
      validation.rs         # Agent/memory name validation
      config.rs             # Config handling
    tests/
      integration/
      unit/
    .github/workflows/
      ci.yml
      release.yml
    README.md
    LICENSE
}

@updated_dependencies:{
  rmcp = { version = "0.11", features = ["server", "transport-io", "macros"] }
  tokio = { version = "1", features = ["rt-multi-thread", "macros", "fs", "io-std"] }
  serde = { version = "1", features = ["derive"] }
  serde_json = "1"
  schemars = "0.8"         # Match rmcp's version
  regex = "1"
  dirs = "5"
  thiserror = "2"          # NO anyhow
  once_cell = "1"          # Lazy static patterns
  tracing = "0.1"
  tracing-subscriber = "0.3"
  tempfile = "3"           # For testing
}

@risks_identified:{
  1:"RMCP API stability - pin version, monitor changes"
  2:"Regex ReDoS in edit tool - consider timeout/complexity limits"
  3:"Concurrent access - consider advisory file locks"
  4:"Atomic writes - use write-to-temp-then-rename pattern"
}

@testing_strategy:{
  - tempfile crate for isolated tests
  - roundtrip tests (write/read)
  - path traversal attack tests
  - regex backreference tests
}

