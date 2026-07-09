import asyncio
import sys
import os
import pytest
import grpc

# Ensure the repo root is on PYTHONPATH so imports work
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, repo_root)
# Ensure the ui_bridge folder (where the generated protobuf modules live) is on PYTHONPATH
ui_bridge_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ui_bridge_path)

from ai_assistant.ui_bridge import rpc_server, thinkwell_pb2, thinkwell_pb2_grpc

@pytest.fixture(scope='module')
def event_loop():
    """Create an instance of the default event loop for each test module."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope='module')
async def server(event_loop):
    """Start the RPC server on a random free port and return the address."""
    server = grpc.aio.server()
    servicer = rpc_server.ThinkWellUIServicer()
    thinkwell_pb2_grpc.add_ThinkWellUIServicer_to_server(servicer, server)
    port = server.add_insecure_port('localhost:0')  # 0 => pick a free port
    await server.start()
    yield f'localhost:{port}'
    await server.stop(0)

@pytest.mark.asyncio
async def test_send_message(server):
    async with grpc.aio.insecure_channel(server) as channel:
        client = thinkwell_pb2_grpc.ThinkWellUIStub(channel)
        request = thinkwell_pb2.SendMessageRequest(content='Hello from test')
        response = await client.SendMessage(request)
        assert response.history
        assert any(m.role in ('assistant', 'user') for m in response.history)

@pytest.mark.asyncio
async def test_get_chat_history(server):
    async with grpc.aio.insecure_channel(server) as channel:
        client = thinkwell_pb2_grpc.ThinkWellUIStub(channel)
        resp = await client.GetChatHistory(thinkwell_pb2.GetChatHistoryRequest())
        assert isinstance(resp, thinkwell_pb2.GetChatHistoryResponse)
