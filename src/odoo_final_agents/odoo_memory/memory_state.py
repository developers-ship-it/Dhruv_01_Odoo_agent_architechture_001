from dataclasses import dataclass, field
from typing import List, Any, Dict, Optional
from datetime import datetime

@dataclass
class OdooMemoryEntry:
    text: str
    metadata: Optional[Dict[str, Any]] = field(default_factory=dict)
    last_update_date: Optional[str] = None
    keywords: List[str] = field(default_factory=list)

@dataclass
class OdooMemoryState:
    profile:  Dict[str, Any] = field(default_factory=dict)
    
    global_memory: Dict[str, Any] = field(default_factory= lambda: {"notes":[]})

    session_memory: Dict[str, Any] = field(default_factory= lambda: {"notes":[]})

    def __post_init__(self):
        self.profile = self.profile or {}
        self.global_memory = self.global_memory or {"notes":[]}
        self.session_memory = self.session_memory or {"notes":[]}

    odoo_inventory: Dict[str, Any] = field(default_factory= lambda: {"notes":[]})

    system_formatter: str = ""
    global_memory_md: str = ""
    session_memory_md: str = ""
    odoo_inventory_md: str = ""

UserState = OdooMemoryState(
    profile={
        "name" : "Dhruv Panchal",
        "role" : "Software Engineer",
        "age" : 22,
        "home_city" : "Ahmedabad",
        "company" : "Corp8",
        "skills" : ["Python", "Odoo", "AI", "ML", "Data Science"],
        "experience" : "5 years",
        "education" : "Master of Technology",
        "interests" : ["AI", "ML", "Data Science", "Robotics", "Automation"],
        "goals" : ["Become a Machine Learning Engineer", "Become a Data Scientist", "Become a Robotics Engineer"],
        "preferences" : {
            "language" : "English",
            "timezone" : "Asia/Kolkata",
            "currency" : "INR",
            "units" : "metric",
            "theme" : "dark",
            "notifications" : "enabled",
            "privacy" : "private",
            "accessibility" : "enabled",
            "language" : "English",
            "timezone" : "Asia/Kolkata",
            "currency" : "INR",
            "units" : "metric",
            "theme" : "dark",
            "notifications" : "enabled",
            "privacy" : "private",
            "accessibility" : "enabled",
        }
    },

    global_memory={
        "notes":[OdooMemoryEntry(
                text="Dhruv is a software engineer working at Corp8",
                metadata = {
                    "source" : "user_input",
                    "timestamp" : "2026-02-04T00:00:00Z",
                    "tags" : ["user", "profile"]
                },
                last_update_date = "2026-02-04T00:00:00Z",
                keywords = ["Dhruv", "software engineer", "Corp8"]),

                OdooMemoryEntry(
                text = "you can access Dhruv company's odoo database",
                metadata = {
                    "source" : "user_input",
                    "timestamp" : "2026-02-04T00:00:00Z",
                    "tags" : ["user", "profile"]
                },
                last_update_date = "2026-02-04T00:00:00Z",
                keywords = ["odoo", "database"])
            ]   
        }
    )


if __name__ == "__main__":
    print(f"user profile: {UserState.profile}")
    print(f"global memory: {UserState.global_memory}")
    print(f"session memory: {UserState.session_memory}")
    print(f"odoo inventory: {UserState.odoo_inventory}")
    print(f"global memory md: {UserState.global_memory_md}")
    print(f"session memory md: {UserState.session_memory_md}")
    print(f"odoo inventory md: {UserState.odoo_inventory_md}")