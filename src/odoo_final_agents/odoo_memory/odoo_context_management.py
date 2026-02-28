from __future__ import annotations 
import asyncio
from collections import deque
from typing import List, Any, Dict, Optional, Annotated, Dict, cast, Deque
from datetime import datetime
from agents.memory.session import SessionABC
from agents.items import TResponseInputItem
from odoo_final_agents.odoo_memory.memory_state import OdooMemoryState, OdooMemoryEntry, UserState

ROLE_USER = "user"
ROLE_ASSISTANT = "assistant"
ROLE_SYSTEM = "system"



def is_user_role(item: TResponseInputItem) -> bool:
    """Check if the item is from the user."""
    
    if isinstance(item, dict):
        role = item.get("role")

        if role is not None:
            return role == ROLE_USER
        
        if item.get("type") == "message":
            return item.get("role") == ROLE_USER


    # For non-dict objects, use getattr fallback
    return getattr(item, "role", None) == ROLE_USER

class OdooSession(SessionABC):
    def __init__(self, session_id: str, state: OdooMemoryState, max_history_size: int = 5) -> None:
        super().__init__()
        self.session_id = session_id
        self.state = state or OdooMemoryState()
        self.max_history_size = max(1,max_history_size)
        self._items: Deque[TResponseInputItem] = deque() #Chronological log
        self._lock = asyncio.Lock()

    async def get_items(self, limit: int | None = None) -> list[TResponseInputItem]:
        """Retrieve the conversation history for this session.

        Args:
            limit: Maximum number of items to retrieve. If None, retrieves all items.
                   When specified, returns the latest N items in chronological order.

        Returns:
            List of input items representing the conversation history
        """
        async with self._lock:
            if limit is None:
                return list(self._items)

            if limit <= 0:
                return []

            trimmed = self._trim_to_limit(list(self._items), limit)

            return trimmed

    async def add_items(self, items: list[TResponseInputItem]) -> None:
        """Add new items to the conversation history.

        Args:
            items: List of input items to add to the history
        """
        if not items:
            return 

        async with self._lock:
            self._items.extend(items)

            original_len = len(self._items)

            trimmed = self._trim_to_limit(list(self._items), self.max_history_size)
            
            if len(trimmed) < original_len:
                self._items.clear()
                self._items.extend(trimmed)


    async def pop_item(self) -> TResponseInputItem | None:
        """Remove and return the most recent item from the session.

        Returns:
            The most recent item if it exists, None if the session is empty
        """
        async with self._lock:
            return self._items.pop() if self._items else None

    async def clear_session(self) -> None:
        """Clear all items for this session."""
        async with self._lock:
            self._items.clear()
    
    def _trim_to_limit(self, items: list[TResponseInputItem], limit: int) -> list[TResponseInputItem]:
        """Trim the list of items to the specified limit."""
        
        if not items:
            return []
        
        if len(items) <= limit:
            return items
        
        count = 0
        start_idx = 0

        for i, item in reversed(list(enumerate(items))):
            if is_user_role(item):
                count += 1

                if count == self.max_history_size:
                    start_idx = i
                    break
                
                if count == limit:
                    start_idx = i
                    break
        
        return items[start_idx:]

    async def get_raw_items(self) -> list[TResponseInputItem]:
        """Retrieve the raw conversation history for this session."""
        async with self._lock:
            return list(self._items)

    
    async def set_max_turns(self, max_turns: int) -> None:
        """Set the maximum number of turns to keep in the session history."""
        async with self._lock:
            self.max_history_size = max(1,max_turns)
            trimmed = self._trim_to_limit(list(self._items), self.max_history_size)
            if len(trimmed) < len(self._items):
                self._items.clear()
                self._items.extend(trimmed)