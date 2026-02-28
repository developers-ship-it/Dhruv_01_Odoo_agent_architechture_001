"""
Odoo Inventory Agent Orchestration System

Author: Dhruv Panchal.
"""
import asyncio
import os 
import sys 
# print(sys.path)
# sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
from pydantic import BaseModel, Field

from agents import (
    Agent, 
    Runner,
    RunConfig,
    RunContextWrapper,
    ModelSettings,
    function_tool,
    handoff,
    tool
)

## Odoo MCP Server Manager
from odoo_final_agents.odoo_mcps.odoo_mcp_server import OdooMCPServerManager

## importin the hooks
from odoo_final_agents.odoo_agents.odoo_agent_hook_manually_langfuse import AuditRunHooks


### loading the models 
from odoo_final_agents.odoo_models.odoo_custom_models import OdooContext, QueryCategory, QueryClassification, InventorySummaryOutput

### loading the agents
from odoo_final_agents.odoo_agents.create_agents import create_stock_query_agent, create_product_search_agent, create_warehouse_info_agent, create_transfer_operations_agent, create_analytics_agent, create_odoo_orchestrator_agent, create_planner_agent, create_utility_agent, create_general_agent, create_query_classifier_agent, create_main_orchestrator_agent

### loading the logger
from odoo_final_agents.odoo_logger.odoo_logger_log import get_logger, get_default_logger
logger = get_default_logger()


## load save memory function 
from odoo_final_agents.odoo_memory.save_memory_notes import save_memory_notes

## load consolidate memory function 
from odoo_final_agents.odoo_memory.consolidate_memory import consolidate_session_memory_global_memory

## add context and session
from odoo_final_agents.odoo_memory.odoo_context_management import OdooSession, OdooMemoryEntry, OdooMemoryState, UserState

session = OdooSession(
    session_id= "DhruvPanchal001",
    state=UserState,
    max_history_size=10,
)

## loading the .env file
from dotenv import load_dotenv
load_dotenv()

import nest_asyncio
nest_asyncio.apply()

# Initialize OpenInference instrumentation
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
OpenAIAgentsInstrumentor().instrument()

from opentelemetry import trace as otel_trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SpanProcessor, Span
from contextvars import ContextVar

# Initialize Langfuse client
# from langfuse import get_client, observe, propagate_attributes
# langfuse = get_client()

from odoo_final_agents.odoo_langfuse.setup_langfuse import initialize_langfuse, observe, propagate_attributes
langfuse = initialize_langfuse()

# print(langfuse)
if langfuse.auth_check():
    print("Checked once again: Langfuse client is authenticated!")
else:
    print("Authentication failed. Check credentials.")



## helper Function 
def add_plan_to_query(plan: str, query: str) -> str:
    """Combine planner output with original query"""
    return f"## Execution Plan:\n{plan}\n\n## User Query:\n{query}".strip()



# Orchestration Runner
class OdooAgentOrchestrator:
    """
    Main orchestration class that manages the entire agent system.
    Handles initialization, query processing, and cleanup.
    """
    
    def __init__(self):
        self.mcp_manager = OdooMCPServerManager()
        self.odoo_context = OdooContext()
        self.main_orchestrator: Optional[Agent[OdooContext]] = None
        self._initialized = False
    
    # @observe(name="Initialize")
    async def initialize(self):
        """Initialize all components"""
        print("\n" + "="*60)
        print("Initializing Odoo Agent Orchestration System")
        print("="*60 + "\n")
        
        # Connect MCP servers
        await self.mcp_manager.connect_all()
        
        inventory_mcp = self.mcp_manager.get_inventory_server()
        general_mcp = self.mcp_manager.get_general_server()
        
        # Create specialized agents
        print("Creating specialized agents...")
        self.utility_agent = create_utility_agent(logger, langfuse)
        self.general_agent = create_general_agent(logger, langfuse)
        self.planner_agent = create_planner_agent(logger, langfuse)
        self.query_classifier_agent = create_query_classifier_agent(logger, langfuse)
        
        self.stock_agent = create_stock_query_agent(inventory_mcp, logger, langfuse)
        self.product_agent = create_product_search_agent(inventory_mcp, logger, langfuse)
        self.warehouse_agent = create_warehouse_info_agent(inventory_mcp, logger, langfuse)
        self.transfer_agent = create_transfer_operations_agent(inventory_mcp, logger, langfuse)
        self.analytics_agent = create_analytics_agent(inventory_mcp, logger, langfuse)

        self.odoo_orchestrator_agent = create_odoo_orchestrator_agent(self.stock_agent, self.product_agent, self.warehouse_agent, self.transfer_agent, self.analytics_agent, self.query_classifier_agent, general_mcp, logger, langfuse)

        self.main_orchestrator = create_main_orchestrator_agent(self.odoo_orchestrator_agent, self.utility_agent, self.general_agent, save_memory_notes, logger, langfuse)    
        
        self._initialized = True
        print("\nSystem initialized and ready!")
        print("-"*60 + "\n")


    @observe(name="ProcessQuery")
    async def process_query(self, query: str) -> str:
        """
        Process a user query through the orchestration system.
        """
        if not self._initialized:
            raise RuntimeError("Orchestrator not initialized. Call initialize() first.")
        
        # Add to context history
        self.odoo_context.add_to_history("user", query)

        # print(f"started at: {datetime.now().isoformat()}")

        langfuse.update_current_trace(
            name= f"OdooAgent_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}",
            input= query,
            user_id="DhruvTest1",
            session_id="DhruvTest1_session_1",
            tags=["OdooInventoryAgent"],
            metadata = {
                "source": "OdooInventoryOrchestration",
                "conversation_turn": len(self.odoo_context.conversation_history),
                "started_at": datetime.now().isoformat()
            }
        )
        
        try:

            with langfuse.start_as_current_span(
                name="PlanningPhase",
                input= query,
                # user_id="DhruvTest_001",
                # session_id="DhruvTest_session_001",
                # tags=["PlannerAgent"],
                metadata = {
                    "source": "Planner Agent",
                    "conversation_turn": len(self.odoo_context.conversation_history),
                    "started_at": datetime.now().isoformat()
                }
            ) as planning_phase_span:

                plan_result  = await Runner.run(self.planner_agent, 
                                        query,
                                        session=session,
                                        context=UserState,
                                        hooks=AuditRunHooks(logger=logger),
                                        run_config=RunConfig(
                                            tracing_disabled=False

                                        )
                                    )

                plan = plan_result.final_output

                print(f"Initials of plans: {plan[:100]}")

                planning_phase_span.update(
                    output=plan,
                    metadata={
                        "success": True,
                        "response_length": len(plan) if plan else 0,
                        "ended_at": datetime.now().isoformat()
                    }
                )

            with propagate_attributes(
                user_id="DhruvTest1",
                session_id="DhruvTest1_session_1",
            ):

                final_query = add_plan_to_query(plan, query)

                result = await Runner.run(
                    self.main_orchestrator,
                    final_query,
                    session= session,
                    context=UserState,
                    hooks=AuditRunHooks(logger=logger),
                    run_config=RunConfig(
                        tracing_disabled=False
                    )
                )

            
            response = result.final_output
            self.odoo_context.add_to_history("assistant", response)

            langfuse.update_current_trace(
                output=response,
                metadata={
                    "success": True,
                    "response_length": len(response) if response else 0,
                    "ended_at": datetime.now().isoformat()
                }
            )

            return response
            
        except Exception as e:
            error_msg = f"Error processing query: {str(e)}"
            self.odoo_context.add_to_history("system", error_msg)
            return f"{error_msg}"
    


    # @observe(name="ProcessQueryStreaming")
    # async def process_query_streaming(self, query: str):
    #     """
    #     Process a query with streaming output.
    #     Yields chunks as they become available.
    #     """
    #     if not self._initialized:
    #         raise RuntimeError("Orchestrator not initialized. Call initialize() first.")
        
    #     self.context.add_to_history("user", query)
        
    #     try:
        
    #         result = Runner.run_streamed(
    #             self.main_orchestrator_agent,
    #             query,
    #             context=self.context,
    #             run_config=RunConfig(tracing_disabled=False)
    #         )
            
    #         full_response = ""
    #         async for event in result.stream_events():
    #             if hasattr(event, 'data') and hasattr(event.data, 'text'):
    #                 chunk = event.data.text
    #                 full_response += chunk
    #                 yield chunk
            
    #         self.context.add_to_history("assistant", full_response)
                
    #     except Exception as e:
    #         error_msg = f"Error: {str(e)}"
    #         self.context.add_to_history("system", error_msg)
    #         yield f"\n {error_msg}"
    

    # @observe(name="Cleanup")
    async def cleanup(self):
        """Cleanup all resources"""
        langfuse.flush()
        print("\nCleaning up resources...")
        await self.mcp_manager.disconnect_all()
        self._initialized = False
        print("Cleanup complete\n")



async def main():
    """Main entry point"""

    orchestrator = OdooAgentOrchestrator()
    try:
        await orchestrator.initialize()
        
        while True:
            print("-"*50)
            print("current user memory informaiton: ")
            print(f"user profile: {UserState.profile}")
            print(f"global memory: {UserState.global_memory}")
            print(f"session memory: {UserState.session_memory}")
            print(f"odoo inventory: {UserState.odoo_inventory}")
            print("-"*50)
            

            query = input("Enter Your Query >>>> ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['exit', 'quit']:
                print("\n Goodbye!")
                output = await consolidate_session_memory_global_memory(UserState)
                print(output)

                print("\n\n")
                print("*-"*50)
                print("\n")
                print("Final Memories - ")
                print(f"user profile: {UserState.profile}")
                print(f"global memory: {UserState.global_memory}")
                print(f"session memory: {UserState.session_memory}")
                print(f"odoo inventory: {UserState.odoo_inventory}")
                print("\n")
                print("*-"*50)
                break

            if query.lower() == 'clear':
                orchestrator.odoo_context.conversation_history.clear()
                print("Conversation history cleared.\n")
                continue

            print("\n Processing...")
            response = await orchestrator.process_query(query)
            print(f"\nAssistant: {response}\n")
            print("-"*60 + "\n")

    except Exception as error:
        print(f"Got error: {error}")
    finally:
        # Always cleanup MCP connections to prevent asyncio shutdown errors
        await orchestrator.cleanup()
        langfuse.flush()
        langfuse.shutdown()


if __name__ == "__main__":
    print("Here we are running the agent:")
    asyncio.run(main())