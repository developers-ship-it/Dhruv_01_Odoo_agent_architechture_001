from agents import Agent, ModelSettings


## load the models 
from odoo_final_agents.odoo_models.odoo_custom_models import OdooContext, QueryCategory, QueryClassification, InventorySummaryOutput


### loading the hooks trying out different ways of using langfuse
from odoo_final_agents.odoo_agents.odoo_agent_hook_manually_langfuse import AuditAgentsHooks, AuditRunHooks

## load all the prompts
from odoo_final_agents.odoo_prompts.odoo_prompts import (
    CREATE_QUERY_CLASSIFIER_PROMPT, 
    STOCK_QUERY_PROMPT, 
    PRODUCT_SEARCH_PROMPT, 
    WAREHOUSE_INFO_PROMPT, 
    OPERATION_TRANSFER_PROMPT, 
    ANALYTICS_PROMPT, 
    MAIN_ORCHESTRATOR_PROMPT,
    ODOO_ORCHESTRATOR_PROMPT,
    UTILITY_PROMPT,
    GENERAL_PROMPT,
    PLANNER_PROMPT,
    MAIN_ORCHESTRATOR_PROMPT_WITH_MEMORY
)


### lets load all the utility functions 
from odoo_final_agents.odoo_utils.utility_function import (
    execute_python_code,
    calculate,
    calculate_statistics,
    save_to_csv,
    save_to_json,
    save_to_markdown,
    save_to_txt,
    save_to_html,
    format_as_table,
    format_as_markdown_table,
    convert_to_html_table,
    get_current_datetime,
    calculate_date,
    date_difference,
    list_saved_files,
    read_saved_file,

)

## imported for type hint
from typing import List, Optional, Dict, Any, Callable
from agents.mcp import MCPServerSse



### Create different different agents
def create_query_classifier_agent(logger, langfuse) -> Agent[OdooContext]:
    """
    Analyzes user intent to determine query category (stock, product, warehouse, transfer, analytics) for optimal routing.
    """
    return Agent[OdooContext](
        name="QueryClassifier",
        instructions=CREATE_QUERY_CLASSIFIER_PROMPT,
        output_type=QueryClassification,
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model="gpt-4o-mini"
    )

    
def create_stock_query_agent(mcp_server: MCPServerSse, logger, langfuse) -> Agent[OdooContext]:
    """
    Handles stock level queries including quantities, availability, and location-specific stock.
    """
    return Agent[OdooContext](
        name="StockQueryAgent",
        instructions=STOCK_QUERY_PROMPT,
        mcp_servers=[mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,  # Low temperature for factual queries
            tool_choice="auto"
        )
    )


def create_product_search_agent(mcp_server: MCPServerSse, logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for product searches.
    Handles: product lookups, searches by name/barcode/SKU
    """
    return Agent[OdooContext](
        name="ProductSearchAgent",
        instructions=PRODUCT_SEARCH_PROMPT,
        mcp_servers=[mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        )
    )


def create_warehouse_info_agent(mcp_server: MCPServerSse, logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for warehouse and location queries.
    Handles: warehouse info, location hierarchy, storage details
    """
    return Agent[OdooContext](
        name="WarehouseInfoAgent",
        instructions=WAREHOUSE_INFO_PROMPT,
        mcp_servers=[mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        )
    )


def create_transfer_operations_agent(mcp_server: MCPServerSse, logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for transfer/picking operations.
    Handles: receipts, deliveries, internal transfers, moves
    """
    return Agent[OdooContext](
        name="TransferOperationsAgent",
        instructions=OPERATION_TRANSFER_PROMPT,
        mcp_servers=[mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        )
    )


def create_analytics_agent(mcp_server: MCPServerSse, logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for analytics and reporting.
    Handles: summaries, valuations, reports, insights
    """
    return Agent[OdooContext](
        name="AnalyticsAgent",
        instructions=ANALYTICS_PROMPT,
        mcp_servers=[mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.3,  # Slightly higher for analytical insights
            tool_choice="auto"
        )
    )


def create_utility_agent(logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for utility functions.
    Handles: calculations, file operations, formatting, date operations
    """
    return Agent[OdooContext](
        name="UtilityAgent",
        instructions=UTILITY_PROMPT,
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        ),
        tools = [
            execute_python_code,
            calculate,
            calculate_statistics,
            save_to_csv,
            save_to_json,
            save_to_markdown,
            save_to_txt,
            save_to_html,
            format_as_table,
            format_as_markdown_table,
            convert_to_html_table,
            get_current_datetime,
            calculate_date,
            date_difference,
            list_saved_files,
            read_saved_file
        ]
    )


def create_general_agent(logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a general-purpose agent for handling miscellaneous queries or very basic and general questions.
    """
    return Agent[OdooContext](
        name="GeneralAgent",
        instructions=GENERAL_PROMPT,
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        )
    )


## Create planner agent
def create_planner_agent(logger, langfuse) -> Agent[OdooContext]:
    """
    Creates a specialized agent for planning and decision-making.
    """
    return Agent[OdooContext](
        name="PlannerAgent",
        instructions=PLANNER_PROMPT,
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.1,
            tool_choice="auto"
        )
    )


### Orchestrator
def create_odoo_orchestrator_agent(
    stock_agent: Agent[OdooContext],
    product_agent: Agent[OdooContext],
    warehouse_agent: Agent[OdooContext],
    transfer_agent: Agent[OdooContext],
    analytics_agent: Agent[OdooContext],
    query_classifier_agent: Agent[OdooContext],
    general_mcp_server: MCPServerSse,
    logger, 
    langfuse
) -> Agent[OdooContext]:
    """
    Creates the main orchestrator agent that coordinates all specialized agents.
    Uses agents-as-tools pattern for intelligent task delegation.
    """

    return Agent[OdooContext](
        name="OdooInventoryOrchestrator",
        instructions=ODOO_ORCHESTRATOR_PROMPT,
        tools=[
            query_classifier_agent.as_tool(
                tool_name="query_classifier_tool",
                tool_description="Classifies inventory queries into 6 categories: STOCK_QUERY (quantities/availability), PRODUCT_SEARCH (find products), WAREHOUSE_INFO (locations/structure), TRANSFER_OPERATIONS (pickings/moves), ANALYTICS (reports/valuations), or GENERAL. Returns confidence score and can flag multi-agent queries."
            ),
            stock_agent.as_tool(
                tool_name="stock_query_tool",
                tool_description="Query stock.quant: on-hand qty, reserved qty, available qty by product/warehouse/location. Supports lot/serial tracking."
            ),
            product_agent.as_tool(
                tool_name="product_search_tool",
                tool_description="Search product.product by name (partial), barcode (exact), or SKU. Returns: ID, name, SKU, barcode, category, UoM, qty_available."
            ),
            warehouse_agent.as_tool(
                tool_name="warehouse_info_tool",
                tool_description="Get warehouse configs, location hierarchy (with parent-child paths), storage categories, and putaway rules."
            ),
            transfer_agent.as_tool(
                tool_name="transfer_operations_tool",
                tool_description="List stock.picking by state/type/partner/date. Returns: reference, partner, src/dest locations, status, scheduled/done dates."
            ),
            analytics_agent.as_tool(
                tool_name="analytics_tool",
                tool_description="Generate KPIs: total SKUs, on-hand qty, inventory value, low stock vs reorder rules, pending in/out, scrap history."
            ),
        ],
        mcp_servers=[general_mcp_server],
        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.2,
            tool_choice="auto"
        ),
        tool_use_behavior="run_llm_again"
    )


def create_main_orchestrator_agent(
    odoo_orchestrator_agent: Agent[OdooContext],
    utility_agent: Agent[OdooContext],
    general_agent: Agent[OdooContext],
    save_memory_notes,
    logger, 
    langfuse) -> Agent[OdooContext]:
    """
    Creates the main orchestrator agent that coordinates all specialized agents.
    Uses agents-as-tools pattern for intelligent task delegation.
    """

    return Agent[OdooContext](
        name="OdooInventoryMainOrchestrator",
        instructions=MAIN_ORCHESTRATOR_PROMPT_WITH_MEMORY,
        tools=[
            odoo_orchestrator_agent.as_tool(
                tool_name="odoo_orchestrator_tool",
                tool_description="Route ALL Odoo inventory queries here. Internally coordinates stock/product/warehouse/transfer/analytics agents. Use for any inventory-related question."
            ),
            utility_agent.as_tool(
                tool_name="utility_tool",
                tool_description="Run Python code (math/stats), export to CSV/JSON/MD/TXT/HTML, format as tables (ASCII/MD/HTML), date calculations (add/diff)."
            ),
            general_agent.as_tool(
                tool_name="general_tool",
                tool_description="Handle non-inventory conversations: greetings, off-topic questions, clarifications, anything outside Odoo domain."
            ),
            save_memory_notes
        ],

        hooks=AuditAgentsHooks(logger=logger, langfuse_client=langfuse),
        model_settings=ModelSettings(
            temperature=0.2,
            tool_choice="auto"
        ),
        
        tool_use_behavior="run_llm_again"
    )