"""
Registers the MCP in LiteLLM
"""

import os

import requests

from dotenv import load_dotenv


load_dotenv()


MCP_NAME = "doi2text"
MCP_DESCRIPTION = "MCP server to extract the paper PDF text from a given DOI"
MCP_ENDPOINT = "https://mcp-doi2text.ifca-deployments.cloud.ai4eosc.eu/mcp"

LITELLM_KEY = os.environ["LITELLM_KEY"]
MCP_AUTH = os.environ["MCP_AUTH"]

BASE_URL = "https://vllm.cloud.ai4eosc.eu"

payload = {
    "server_name": MCP_NAME,
    "description": MCP_DESCRIPTION,
    "url": MCP_ENDPOINT,
    "transport": "http",
    "allow_all_keys": False,  # not needed since we include it in the "public" access group
    "auth_type": "none",
    "static_headers": {
        "Authorization": f"Basic {MCP_AUTH}"
    }
}
headers = {
    "Authorization": f"Bearer {LITELLM_KEY}",
    "Content-Type": "application/json",
}

response = requests.post(
    f"{BASE_URL}/v1/mcp/server",
    json=payload,
    headers=headers,
)

print(f"Status code: {response.status_code}")
resp_data = response.json()
# print(json.dumps(resp_data, indent=2))

# Health check
server_id = resp_data.get("server_id") if isinstance(resp_data, dict) else None
health_params = {"server_ids": [server_id]} if server_id else None

health_resp = requests.get(
    f"{BASE_URL}/v1/mcp/server/health",
    headers=headers,
    params=health_params,
)

print(f"\nHealth check status code: {health_resp.status_code}")
status = health_resp.json()[0]['status']
indicator = "🟢" if status == 'healthy' else "🔴"
print(f"\nHealth check status: {indicator} {status}")

# Add MCP server to 'public' access group
ag_resp = requests.get(
    f"{BASE_URL}/v1/access_group",
    headers=headers,
)
ag_resp.raise_for_status()
public_group = next(
    (ag for ag in ag_resp.json() if ag.get("access_group_name") == "public"),
    None,
)
if public_group and server_id:
    current_servers = public_group.get("access_mcp_server_ids") or []
    if server_id not in current_servers:
        update_payload = {
            "access_group_name": public_group.get("access_group_name"),
            "description": public_group.get("description"),
            "access_model_names": public_group.get("access_model_names") or [],
            "access_mcp_server_ids": current_servers + [server_id],
            "access_agent_ids": public_group.get("access_agent_ids") or [],
            "assigned_team_ids": public_group.get("assigned_team_ids") or [],
            "assigned_key_ids": public_group.get("assigned_key_ids") or [],
        }
        ag_id = public_group.get("access_group_id")
        update_resp = requests.put(
            f"{BASE_URL}/v1/access_group/{ag_id}",
            headers=headers,
            json=update_payload,
        )
        update_resp.raise_for_status()
        print(f"\nAdded {MCP_NAME} to 'public' access group")
elif not public_group:
    raise Exception("\n⚠️ 'public' access group not found")
else:
    raise Exception("\n⚠️ server_id not available; skipped access group update")