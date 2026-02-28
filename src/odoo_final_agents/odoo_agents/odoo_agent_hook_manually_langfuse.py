from agents import AgentHooks, RunHooks
from agents import RunContextWrapper
from agents import AgentHooks, RunHooks
from typing import Any, Dict, List
from typing import Optional
from datetime import datetime

from opentelemetry import context as otel_context
from opentelemetry import trace as otel_trace


import yaml

def render_frontmatter(profile: dict) -> str:
    payload = {"profile": profile}
    y = yaml.safe_dump(payload, sort_keys=False).strip()
    return f"---\n{y}\n---"

def _get_attr(obj, key:str, default=""):
    """get attribute from dict or dataclass object"""

    if isinstance(obj, dict):
        return obj.get(key, default)
    
    return getattr(obj, key, "")

def render_global_memories_md(global_notes: list[dict], k: int = 10) -> str:
    if not global_notes:
        return "- (none)"
    notes_sorted = sorted(global_notes, key=lambda n: _get_attr(n, "last_update_date", ""), reverse=True)
    top = notes_sorted[:k]
    return "\n".join([f"- {_get_attr(n, 'text', '')}" for n in top])

def render_session_memories_md(session_notes: list[dict], k: int = 10) -> str:
    if not session_notes:
        return "- (none)"
    # keep most recent notes; if you have reliable dates you can sort
    notes_sorted = sorted(session_notes, key=lambda n: _get_attr(n, "last_update_date", ""), reverse=True)
    top = notes_sorted[:k]
    return "\n".join([f"- {_get_attr(n, 'text', '')}" for n in top])

def render_odoo_inventory_md(odoo_inventory: dict, k: int = 10) -> str:
    if not odoo_inventory:
        return "- (none)"
    notes_sorted = sorted(odoo_inventory, key=lambda n: _get_attr(n, "last_update_date", ""), reverse=True)
    top = notes_sorted[:k]
    return "\n".join([f"- {_get_attr(n, 'text', '')}" for n in top])


class AuditAgentsHooks(AgentHooks):
    def __init__(self, logger, langfuse_client=None) -> None:
        super().__init__()
        self.logger = logger
        self.langfuse_client = langfuse_client
        self._spans : Dict[str,Any] = {}
        self._tokens : Dict[str,Any] = {}

    async def on_start(self, context, agent):
        if self.logger:
            self.logger.info(f"{agent.name} Has been Start working")

        try:
            if self.langfuse_client:
                span = self.langfuse_client.start_span(
                    name = f"{agent.name}",
                    input = {"agent_name": agent.name},
                    metadata={
                        "agent_name": agent.name,
                        "started_at": datetime.now().isoformat()
                    }
                )
                
                if hasattr(span, "_span") and span._span:
                    print(f"lets see insid`e the span: {span._span}")
                    
                    otel_span = span._span
                    print(f"lets see inside the otel span: {otel_span}")


                    new_context = otel_trace.set_span_in_context(otel_span)

                    token = otel_context.attach(new_context)

                    self._tokens[agent.name] = token
                
                self._spans[agent.name] = span

        except Exception as error:
            self.logger.error(f"Could not start Langfuse span: {error}")
        
        try:
            context.context.system_formatter = render_frontmatter(context.context.profile)
            context.context.global_memory_md = render_global_memories_md((context.context.global_memory or {}).get("notes", []))
            context.context.session_memory_md = render_session_memories_md((context.context.session_memory or {}).get("notes", []))
            context.context.odoo_inventory_md = render_odoo_inventory_md((context.context.odoo_inventory or {}).get("notes", []))

        except Exception as error:
            self.logger.error(f"Could not able to format the context: {error}")


    async def on_end(self, context, agent, output):
        self.logger.info(f"{agent.name} Has been End working")
        self.logger.info(f"{agent.name} final agents output: {output}")
        
        token = self._tokens.pop(agent.name, None)
        if token:
            otel_context.detach(token)


        span = self._spans.pop(agent.name, None)

        if span:
            try:
                span.update(
                    output=str(output)[:1000] if output else None,
                    metadata={
                        "completed_at": datetime.now().isoformat(),
                        "output_length": len(str(output)) if output else 0
                    }
                )
                span.end()

            except Exception as e:
                self.logger.error(f"Could not end Langfuse span: {e}")

    async def on_handoff(self, context, agent, source):
        self.logger.info(f"{agent.name} Has been Handoff to {source.name}")

        try:
            self.langfuse_client.create_event(
                name=f"handoff:{agent.name}→{target.name}",
                input={
                    "from_agent": agent.name,
                    "to_agent": target.name
                },
                metadata={"timestamp": datetime.now().isoformat()}
            )
        except Exception as error:
            self.logger.error(f"Could not handoff Langfuse span: {error}")

    async def on_tool_start(self, context, agent, tool):
        self.logger.info(f"The {agent.name} using this tool {tool.name}")

        try:
            self.langfuse_client.update_current_span(
                name=f"{agent.name}'s tool:{tool.name}",
                input=f"tool {tool.name} has been start working",
                metadata={
                    "tool_started": tool.name,
                    "tool_description": getattr(tool, 'description', '')[:200],
                    "caller_agent": agent.name,
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as error:
            self.logger.error(f"Could not update Langfuse observation on tool start: {error}")

    async def on_tool_end(self, context, agent, tool, output):
        self.logger.info(f"The {agent.name} stop using this tool {tool.name}")
        # self.logger.info(f"The {agent.name} tool final output {output}")
        try:
            self.langfuse_client.update_current_span(
                name=f"{agent.name}'s tool:{tool.name}",
                input=f"tool {tool.name} has been end working",
                output=f"tool {tool.name} has been end working; output: {output[:1000]}",
                metadata={
                    "tool_completed": tool.name,
                    "result_preview": str(output)[:500] if output else None,
                    "result_length": len(str(output)) if output else 0
                }
            )
        except Exception as error:
            self.logger.error(f"Could not update Langfuse observation on tool end: {error}")

    async def on_llm_start(self, context, agent, system_prompt, input_items):
        self.logger.info(f"{agent.name} 's LLM start working ")
        # self.logger.info(f"{agent.name} 's LLM system prompt: {system_prompt}")
        self.logger.info(f"{agent.name} 's LLM input items: {input_items}")
        try:
            if self.langfuse_client:
                self.langfuse_client.update_current_span(
                    name=f"{agent.name}",
                    input=f"agent {agent.name} llm has been start working",
                    metadata={
                        "model": getattr(agent, 'model', 'gpt-4o'),
                        "temperature": getattr(agent.model_settings, 'temperature', None) if agent.model_settings else None,
                        "started_at": datetime.now().isoformat()
                    }
                )
        except Exception as error:
            self.logger.error(f"Could not update Langfuse observation on llm start: {error}")

    async def on_llm_end(self, context, agent, response):
        self.logger.info(f"{agent.name} 's LLM end working ")
        # self.logger.info(f"{agent.name} 's LLM final output: {response} ")
        try:
            if self.langfuse_client:
                self.langfuse_client.update_current_span(
                    name=f"{agent.name}",
                    input=f"agent {agent.name} llm has been end working",
                    output=f"agent {agent.name} llm has been end working; output: {response}",
                    metadata={
                        "model": getattr(agent, 'model', 'gpt-4o'),
                        "temperature": getattr(agent.model_settings, 'temperature', None) if agent.model_settings else None,
                        "ended_at": datetime.now().isoformat()
                    }
                )
        except Exception as error:
            self.logger.error(f"Could not update Langfuse observation on llm end: {error}")


## lets create agent runned hook
class AuditRunHooks(RunHooks):
    def __init__(self, logger) -> None:
        super().__init__()
        self.logger = logger
        
    async def on_llm_start(self, context, agent, system_prompt, input_items):
        self.logger.info(f"calling from Run hook: {agent.name} 's LLM start working ")
        # self.logger.info(f"calling from Run hook: {agent.name} 's input prompt: {input_items} ")
        

    async def on_llm_end(self, context, agent, response):
        self.logger.info(f"calling from Run hook: {agent.name} 's LLM end working ")
        # self.logger.info(f"calling from Run hook: {agent.name} 's LLM Final response: {response} ")
        

    async def on_agent_start(self, context, agent):
        self.logger.info(f"calling from Run hook: {agent.name} Has been Start working")

    async def on_agent_end(self, context, agent, output):
        self.logger.info(f"calling from Run hook: {agent.name} Has been End working")
        self.logger.info(f"calling from Run hook: {agent.name} final agent output: {output}")
        

    async def on_handoff(self, context, from_agent, to_agent):
        self.logger.info(f"calling from Run hook: {from_agent.name} Has been Handoff to {to_agent.name}")
        # print(f"on handoff: {context}")

    async def on_tool_start(self, context, agent, tool):
        self.logger.info(f"calling from Run hook: {agent.name} using this tool {tool.name}")

    async def on_tool_end(self, context, agent, tool, output):
        self.logger.info(f"calling from Run hook: {agent.name} Has been stop using this tool {tool.name}")
        # self.logger.info(f"calling from Run hook: {agent.name} Final tool output {output}")