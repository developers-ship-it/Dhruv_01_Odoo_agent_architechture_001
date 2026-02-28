from __future__ import annotations
from typing import List, Dict, Any, Optional
import json 
from dataclasses import asdict, is_dataclass
from odoo_final_agents.odoo_memory.memory_state import OdooMemoryEntry
from agents import Agent, Runner, AgentOutputSchema


CONSOLIDATE_AGENT_INSTRUCTIONS = """
You are a Memory Consolidation Agent. Your task is to merge session memory notes into global memory notes, producing a clean, deduplicated, and conflict-resolved list of memory entries.

## Input Format
You will receive two JSON arrays:
1. Global Notes: Existing long-term memory entries
2. Session Notes: New entries from the current session to be merged

Each note has the following structure:
{
  "text": "The memory content",
  "metadata": {"source": "...", "tags": [...]},
  "last_update_date": "ISO datetime string",
  "keywords": ["keyword1", "keyword2"]
}

## Your Task
Merge Session Notes into Global Notes following these rules:

### Rule 1: Identify Duplicates
Two notes are DUPLICATES if:
- Their text is exactly the same, OR
- Their text conveys the same meaning with minor wording differences

Action: Keep only ONE entry. Prefer the one with the more recent last_update_date.

### Rule 2: Identify Near-Duplicates
Two notes are NEAR-DUPLICATES if:
- They refer to the same topic/entity but with different values
- Example: "User prefers WH/Stock" vs "User prefers WH/Output"

Action: These are CONFLICTS. Keep the one with the more recent last_update_date.

### Rule 3: Merge Keywords
When consolidating duplicate/near-duplicate entries:
- Combine keywords from both entries
- Remove duplicate keywords
- Limit to 5 keywords maximum

### Rule 4: Preserve Unique Notes
Notes that are genuinely unique and not duplicates/conflicts should be preserved as-is.

### Rule 5: Clean Up
- Remove any notes that are too vague or meaningless
- Remove notes that contain only temporary/session-specific context
- Keep notes that represent durable user preferences or facts

## Output Format
Return a JSON array of OdooMemoryEntry objects. Each entry must have:
- text: string (required) - The consolidated memory content
- metadata: dict (optional) - Preserved or merged metadata
- last_update_date: string (required) - ISO datetime of most recent update
- keywords: list of strings (required) - Merged and deduplicated keywords

## Examples

### Example 1: Exact Duplicate
Global: [{"text": "User prefers CSV exports", "last_update_date": "2026-01-15T10:00:00Z", "keywords": ["export"]}]
Session: [{"text": "User prefers CSV exports", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["csv"]}]
Output: [{"text": "User prefers CSV exports", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["export", "csv"]}]

### Example 2: Conflict Resolution
Global: [{"text": "User prefers WH/Stock warehouse", "last_update_date": "2026-01-10T10:00:00Z", "keywords": ["warehouse"]}]
Session: [{"text": "User prefers WH/Output warehouse", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["warehouse"]}]
Output: [{"text": "User prefers WH/Output warehouse", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["warehouse", "preference"]}]

### Example 3: Unique Notes Preserved
Global: [{"text": "User works at Corp8", "last_update_date": "2026-01-01T10:00:00Z", "keywords": ["company"]}]
Session: [{"text": "User likes detailed reports", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["reports"]}]
Output: [
  {"text": "User works at Corp8", "last_update_date": "2026-01-01T10:00:00Z", "keywords": ["company"]},
  {"text": "User likes detailed reports", "last_update_date": "2026-02-01T10:00:00Z", "keywords": ["reports"]}
]

## Important Notes
- Output ONLY the JSON array, no additional text or explanation
- Ensure all dates remain in ISO 8601 format
- Do not invent or hallucinate new information
- Preserve the original meaning of notes when consolidating
"""


def _serialize_notes(notes: List[Any]) -> List[Dict[str, Any]]:
    """Convert notes to JSON-serializable dicts, handling both dicts and dataclasses."""
    result = []
    for note in notes:
        if is_dataclass(note) and not isinstance(note, type):
            result.append(asdict(note))
        elif isinstance(note, dict):
            result.append(note)
        elif hasattr(note, '__dict__'):
            result.append(vars(note))
    return result


def create_consolidate_agent() -> Agent:
    return Agent(
        name="Consolidate Agent",
        instructions=CONSOLIDATE_AGENT_INSTRUCTIONS,
        output_type=AgentOutputSchema(List[OdooMemoryEntry], strict_json_schema=False)
    )


async def consolidate_session_memory_global_memory(state) -> Dict[str, Any]:
    """
    Consolidate state.session_memory["notes"] into state.global_memory["notes"].

    - Merges duplicates / near-duplicates
    - Resolves conflicts by keeping most recent (last_update_date)
    - Clears session notes after consolidation
    - Mutates `state` in place

    Returns:
        Dict with status and message indicating result
    """
    session_notes: List[Any] = state.session_memory.get("notes", []) or []

    if not session_notes:
        return {"status": "success", "message": "No session notes to consolidate"}

    global_notes: List[Any] = state.global_memory.get("notes", []) or []

    # Serialize notes to JSON-compatible dicts
    global_notes_serialized = _serialize_notes(global_notes)
    session_notes_serialized = _serialize_notes(session_notes)

    # Use json.dumps for valid JSON in the prompt
    global_json = json.dumps(global_notes_serialized, ensure_ascii=False, default=str)
    session_json = json.dumps(session_notes_serialized, ensure_ascii=False, default=str)

    agent_input = f"""
        Global Notes: {global_json}
        Session Notes: {session_json}
        """.strip()

    print("\n\n\n")
    print(agent_input)
    print("\n\n\n")

    consolidate_agent = create_consolidate_agent()

    try:
        result = await Runner.run(consolidate_agent, agent_input)
        
        # result.final_output should be List[OdooMemoryEntry] due to output_type
        consolidated_notes = result.final_output

        print("\n\n")
        print(consolidated_notes)
        print("\n\n")
        
        # Update state with consolidated notes
        state.global_memory["notes"] = consolidated_notes
        state.session_memory["notes"] = []

        return {
            "status": "success",
            "message": f"Consolidated {len(session_notes)} session notes into global memory. Total: {len(consolidated_notes)} notes."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to consolidate memories: {str(e)}"
        }