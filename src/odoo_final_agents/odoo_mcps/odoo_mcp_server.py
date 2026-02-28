import asyncio
import os 
import sys 
# sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# print(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# print(sys.path)
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
from pydantic import BaseModel, Field
from agents.mcp import MCPServer, MCPServerManager, MCPServerSse, MCPServerSseParams, MCPServerStdio


class OdooMCPServerManager:
    def __init__(self, inventory_server: Optional[MCPServerSse] = None, general_server: Optional[MCPServerSse] = None):

        self.inventory_server: Optional[MCPServerSse] = inventory_server
        self.general_server: Optional[MCPServerSse] = general_server
        
        self.total_connected = 0
        self._inventory_connected = False
        self._general_connected = False

    def get_inventory_server(self) -> MCPServerSse:
        """
        Get inventory server
        """

        if self.inventory_server is None:
            try :

                self.inventory_server = MCPServerSse(
                    name = "OdooInventoryMCPServer",
                    params={
                        "url" : os.getenv("ODOO_INVENTORY_MCP_URL","http://localhost:8001/sse"),
                        "timeout" : float(os.getenv("ODOO_INVENTORY_MCP_TIMEOUT",60.0)),
                        "sse_read_timeout" : float(os.getenv("ODOO_INVENTORY_MCP_TIMEOUT",60.0))
                    }
                )
            except Exception as e:
                print(f"Error connecting to Odoo inventory MCP server: {e}")
                return False

        return self.inventory_server


    def get_general_server(self) -> MCPServerSse:
        """Get or create the Odoo General MCP server"""
        if self.general_server is None:
            try :
                self.general_server = MCPServerSse(
                    name="OdooGeneralMcpServer",
                    params={
                        "url": os.getenv("ODOO_GENERAL_MCP_URL", "http://127.0.0.1:8000/sse"),
                        "timeout": float(os.getenv("ODOO_GENERAL_MCP_TIMEOUT", "60.0")),
                        "sse_read_timeout": float(os.getenv("ODOO_GENERAL_MCP_TIMEOUT", "60.0"))
                    },
                    cache_tools_list=True
                )
            except Exception as e:
                print(f"Error connecting to Odoo general MCP server: {e}")
                return False

        return self.general_server
 
    async def connect_inventory(self):
        """
        Connect to inventory server
        """
        if self.inventory_server is None:
            try :
                self.inventory_server = self.get_inventory_server()
            except Exception as e:
                print(f"Error connecting to Odoo inventory MCP server: {e}")
                return False

        try :
            await self.inventory_server.connect()
            self._inventory_connected = True
            self.total_connected += 1
            return True 

        except Exception as e:
            print(f"Error connecting to Odoo inventory MCP server: {e}")
            return False


    async def connect_general(self):
        """
        Connect to general server
        """
        if self.general_server is None:
            try :
                self.general_server = self.get_general_server()
            except Exception as e:
                print(f"Error connecting to Odoo general MCP server: {e}")
                return False
        try :
            await self.general_server.connect()
            self._general_connected = True
            self.total_connected += 1   
            return True 

        except Exception as e:
            print(f"Error connecting to Odoo general MCP server: {e}")
            return False

    async def connect_all(self):
        """
        Connect to all servers
        """
        if await self.connect_inventory() and await self.connect_general():
            return True     
        else:
            return False

    async def disconnect_inventory(self):
        """
        Disconnect from inventory server
        """
        if self.inventory_server is not None:
            try :
                await self.inventory_server.cleanup()
                self.inventory_server = None
                self._inventory_connected = False
                self.total_connected -= 1
                return True 

            except Exception as e:
                print(f"Error disconnecting from Odoo inventory MCP server: {e}")
                return False

    async def disconnect_general(self):
        """
        Disconnect from general server
        """
        if self.general_server is not None:
            try :
                await self.general_server.cleanup()
                self.general_server = None
                self._general_connected = False
                self.total_connected -= 1
                return True 
            except Exception as e:
                print(f"Error disconnecting from Odoo general MCP server: {e}")
                return False

    async def disconnect_all(self):
        """
        Disconnect from all servers
        """
        try :
            if await self.disconnect_inventory() and await self.disconnect_general():
                self.total_connected = 0
                return True 
            else:
                return False
        except Exception as e:
            print(f"Error disconnecting from Odoo MCP servers: {e}")
            return False

    @property
    def is_inventory_connected(self) -> bool:
        """
        Check if inventory server is connected
        """
        return self._inventory_connected

    @property
    def is_general_connected(self) -> bool:
        """
        Check if general server is connected
        """
        return self._general_connected

    @property
    def total_connected_mcp_servers(self) -> int:
        """
        Get total number of connected servers
        """
        return self.total_connected

if __name__ == "__main__":

    async def main():
        odoo_mcp_server_manager = OdooMCPServerManager()
        await odoo_mcp_server_manager.connect_all()
        print(odoo_mcp_server_manager.is_inventory_connected)
        print(odoo_mcp_server_manager.is_general_connected)
        print(odoo_mcp_server_manager.total_connected_mcp_servers)
        await odoo_mcp_server_manager.disconnect_all()
        print(odoo_mcp_server_manager.is_inventory_connected)
        print(odoo_mcp_server_manager.is_general_connected)
        print(odoo_mcp_server_manager.total_connected_mcp_servers)

    asyncio.run(main())