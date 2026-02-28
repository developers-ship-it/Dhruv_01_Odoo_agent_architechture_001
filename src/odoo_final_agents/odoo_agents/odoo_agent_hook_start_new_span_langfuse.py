from agents import AgentHooks, RunHooks
from agents import RunContextWrapper
from agents import AgentHooks, RunHooks
from typing import Any
from typing import Optional
from datetime import datetime


class AduitAgentsHooks(AgentHooks):
    def __init__(self, logger, langfuse_client=None) -> None:
        super().__init__()
        self.logger = logger
        self.langfuse_client = langfuse_client
        self._spans : Dict[str,Any] = {}

    async def on_start(self, context, agent):
        if self.logger:
            self.logger.info(f"{agent.name} Has been Start working")

        try:
            if self.langfuse_client:
                ## here we are creating the new span for the agent
                ## which is not recommended.
                span = self.langfuse_client.start_span(
                    name=f"{agent.name}",
                input={"agent_name": agent.name},
                metadata={
                    "model": getattr(agent, 'model', 'gpt-4o'),
                    "temperature": getattr(agent.model_settings, 'temperature', None) if agent.model_settings else None,
                    "started_at": datetime.now().isoformat()
                }
            )
            self._spans[agent.name] = span 

        except Exception as error:
            self.logger.error(f"Could not start Langfuse span: {error}")

    async def on_end(self, context, agent, output):
        self.logger.info(f"{agent.name} Has been End working")
        self.logger.info(f"{agent.name} final agents output: {output}")
        
        span = self._spans.pop(agent.name, None)

        if span:
            try:
                span.update(
                    output=str(output)[:1000] if output else None,  # Truncate long outputs
                    metadata={
                        "completed_at": datetime.now().isoformat(),
                        "output_length": len(str(output)) if output else 0
                    }
                )
                span.end()
                # print("Span ended successfully")

            except Exception as e:
                self.logger.error(f"Could not end Langfuse span: {e}")

    async def on_handoff(self, context, agent, source):
        self.logger.info(f"{agent.name} Has been Handoff to {source.name}")

        try:
            self.langfuse_client.start_span(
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
                    output=f"agent {agent.name} llm has been end working; output: {response[:1000]}",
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