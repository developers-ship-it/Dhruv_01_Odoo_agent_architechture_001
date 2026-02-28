from typing import List, Any, Dict, Optional
from datetime import datetime, timezone
from agents.items import TResponseInputItem
from agents import function_tool, RunContextWrapper

from odoo_final_agents.odoo_memory.memory_state import OdooMemoryState, OdooMemoryEntry


def _today_iso_utc() -> str:
    """Return current UTC time in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

@function_tool(strict_mode=False)
def save_memory_notes(
    ctx: RunContextWrapper,
    text: str,
    metadata: Dict[str, Any] = None,
    keywords: List[str] = None,
    last_update_date: str = None,

):

    """
    Save or update a memory note to remember important user preferences, 
    patterns, or facts discovered during conversation.
    
    USE THIS TOOL WHEN you discover:
    - User preferences (e.g., "user prefers detailed reports over summaries")
    - Recurring patterns (e.g., "user frequently queries WH/Stock warehouse")  
    - Important facts (e.g., "user's low stock threshold is 10 units")
    - Working context (e.g., "user is analyzing Q4 inventory for budget planning")
    
    DO NOT USE THIS TOOL FOR:
    - Temporary conversation context (already tracked in session)
    - Raw query results or data
    - Information already in user profile
    
    Args:
        ctx: RunContextWrapper containing the current state (auto-injected)
        text: The memory note content. Should be a clear, concise statement.
              Example: "User prefers tabular format for stock level reports"
        metadata: Optional dict with additional context like source, tags.
                  Example: {"source": "user_request", "tags": ["formatting", "reports"]}
        keywords: Optional list of 1-3 keywords for categorization.
                  Example: ["warehouse", "preference", "WH/Stock"]
        last_update_date: Optional ISO date string. Auto-set if not provided.
    
    Returns:
        Dict with status and the saved/updated note object.
        Example: {"status": "success", "note": OdooMemoryEntry(...)}
    
    Notes:
        - If a note with the same text exists, it will be updated instead of duplicated.
        - Keywords are automatically lowercased and limited to 3.
        - Notes are stored in session_memory and can be promoted to global_memory later.
    """

    state = ctx.context

    if "notes" not in state.session_memory or state.session_memory["notes"] is None:
        state.session_memory["notes"] = [] 

    clean_keywords = []

    if keywords:
        for kw in keywords:
            if kw and isinstance(kw, str):
                clean_keywords.append(kw.strip().lower())
    
    clean_keywords = clean_keywords[:3]

    if not text:
        raise ValueError("text is required")

    note_text = text.strip().lower()
    
    found = False

    notes = state.session_memory.get("notes", [])
    
    for i, note in enumerate(notes):
        if note.text == note_text:
            found = True
            note.text = note_text
            note.metadata = metadata
            note.keywords = clean_keywords
            note.last_update_date = _today_iso_utc()
            break
            
    if not found:
        note = OdooMemoryEntry(
            text=note_text,
            metadata=metadata,
            keywords=clean_keywords,
            last_update_date=_today_iso_utc(),
        )
    
        state.session_memory["notes"].append(note)
    
    return {"status": "success", "note": note}
