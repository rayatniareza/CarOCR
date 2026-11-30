# OpenCode setup

This starter uses the current project-local conventions documented by OpenCode:
- Agents: `.opencode/agents/<agent-id>.md`
- Skills: `.opencode/skills/<skill-id>/SKILL.md`
- Project instructions: `AGENTS.md`
- Project configuration: `opencode.json`

## Use

1. Extract the archive and open the project root in OpenCode.
2. Start a **new session** so project instructions/configuration are loaded.
3. Select `ocr-lead` as the primary agent if it is not selected automatically.
4. Run the prompt in `tasks/001-discovery-and-architecture.md`.

## Agent permissions

The lead has broad workspace editing permission because OpenCode permission matching is project/tool dependent; project instructions constrain Task 001 to `docs/**` and `tasks/**`. Specialist agents are configured as read-only and should return findings to the lead. Treat this as a workflow guardrail, not a substitute for reviewing proposed changes or operating with least privilege.

If your OpenCode version does not recognize the `permission` frontmatter shape used by the installed release, check `https://opencode.ai/docs/agents/` and adjust to the version's supported `permissions` syntax. Do not assume the agents have been successfully loaded until they appear in the agent picker/subagent catalog.
