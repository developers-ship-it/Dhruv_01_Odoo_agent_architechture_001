from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from pydantic import BaseModel, Field


class QueryCategory(str, Enum):
    """Categories for routing queries to appropriate agents"""
    STOCK_QUERY = "stock_query"
    PRODUCT_SEARCH = "product_search"
    WAREHOUSE_INFO = "warehouse_info"
    TRANSFER_OPERATIONS = "transfer"
    ANALYTICS = "analytics"
    GENERAL = "general"

@dataclass
class OdooContext:
    """
    Context object passed to all agents and tools.
    Contains session info, user preferences, and shared state.
    """
    session_id: str = field(default_factory=lambda: datetime.now().strftime("%Y%m%d_%H%M%S"))
    user_id: Optional[str] = None
    preferred_warehouse_id: Optional[int] = None
    conversation_history: List[Dict[str, Any]] = field(default_factory=list)
    last_query_category: Optional[QueryCategory] = None
    cached_results: Dict[str, Any] = field(default_factory=dict)
    
    def add_to_history(self, role: str, content: str):
        """Add a message to conversation history"""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_recent_context(self, n: int = 5) -> str:
        """Get recent conversation context as string"""
        recent = self.conversation_history[-n:] if len(self.conversation_history) > n else self.conversation_history
        return "\n".join([f"{msg['role']}: {msg['content']}" for msg in recent])


class QueryClassification(BaseModel):
    """Structured output for query classification"""
    category: QueryCategory = Field(description="The category this query belongs to")
    confidence: float = Field(ge=0, le=1, description="Confidence score 0-1")
    reasoning: str = Field(description="Brief explanation of classification")
    requires_multiple_agents: bool = Field(default=False, description="Whether query needs multiple agents")
    suggested_agents: List[str] = Field(default_factory=list, description="List of agents that should handle this")


class InventorySummaryOutput(BaseModel):
    """Structured output for inventory summaries"""
    total_products: int = Field(description="Total number of products")
    total_stock_value: Optional[float] = Field(default=None, description="Total inventory value")
    warehouses_count: int = Field(description="Number of active warehouses")
    low_stock_alerts: int = Field(default=0, description="Products below reorder point")
    pending_transfers: int = Field(default=0, description="Pending stock transfers")
    summary_text: str = Field(description="Human-readable summary")
