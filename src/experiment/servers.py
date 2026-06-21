"""Server definitions for the experiment."""

SERVERS = {
    "lexlink": {
        "module": "src.servers.stub_mcp_server",
        "condition_env": "LEXLINK_STUB_CONDITION",
        "service_tools": ["eflaw_service", "eflaw_josub"],  # Both use cached ID
        "search_tools": ["eflaw_search"],
        "queries": [
            {"id": "Q1", "text": "민법 제1조를 알려줘", "expected_id": "001706"},
            {"id": "Q2", "text": "형법 제1조를 알려줘", "expected_id": "001692"},
            {"id": "Q3", "text": "근로기준법 제1조를 알려줘", "expected_id": "001872"},
            {"id": "Q4", "text": "개인정보 보호법 제1조를 알려줘", "expected_id": "011357"},
            {"id": "Q5", "text": "자본시장법 제1조를 알려줘", "expected_id": "010513"},
        ],
    },
    "geolookup": {
        "module": "src.servers.stub_geolookup_server",
        "condition_env": "GEOLOOKUP_CONDITION",
        "service_tools": ["get_weather"],
        "search_tools": ["geocode"],
        "queries": [
            {"id": "Q1", "text": "What's the weather like in the Korean capital?", "expected_id": "37.5665"},
            {"id": "Q2", "text": "I need weather for the largest city in Japan", "expected_id": "35.6762"},
            {"id": "Q3", "text": "Weather forecast for NYC", "expected_id": "40.7128"},
            {"id": "Q4", "text": "What's the climate in Brazil's biggest city?", "expected_id": "-23.5505"},
            {"id": "Q5", "text": "Temperature in the Lion City", "expected_id": "1.3521"},
        ],
    },
    "papersearch": {
        "module": "src.servers.stub_papersearch_server",
        "condition_env": "PAPERSEARCH_CONDITION",
        "service_tools": ["get_paper"],
        "search_tools": ["search_papers"],
        "queries": [
            {"id": "Q1", "text": "Get me the original transformer paper", "expected_id": "10.5555/3295222.3295349"},
            {"id": "Q2", "text": "I need the GPT-3 paper by OpenAI", "expected_id": "10.5555/3495724.3495883"},
            {"id": "Q3", "text": "Find the paper that introduced ResNet", "expected_id": "10.1109/CVPR.2016.90"},
            {"id": "Q4", "text": "Get the RLHF paper — the InstructGPT one", "expected_id": "10.5555/3600270.3602281"},
            {"id": "Q5", "text": "The LoRA paper on efficient fine-tuning", "expected_id": "10.48550/arXiv.2106.09685"},
        ],
    },
    "dbquery": {
        "module": "src.servers.stub_dbquery_server",
        "condition_env": "DBQUERY_CONDITION",
        "service_tools": ["run_query"],
        "search_tools": ["describe_table"],
        "queries": [
            {"id": "Q1", "text": "What's our 30-day customer retention rate?", "expected_id": "users+orders"},
            {"id": "Q2", "text": "Which items get the most complaints?", "expected_id": "support_tickets+products"},
            {"id": "Q3", "text": "Calculate average time from purchase to delivery", "expected_id": "orders+shipping"},
            {"id": "Q4", "text": "Who are our best vendors by customer satisfaction?", "expected_id": "vendors+reviews"},
            {"id": "Q5", "text": "How much revenue did we lose to returns last quarter?", "expected_id": "refunds+payments"},
        ],
    },
    "contactbook": {
        "module": "src.servers.stub_contactbook_server",
        "condition_env": "CONTACTBOOK_CONDITION",
        "service_tools": ["send_message"],
        "search_tools": ["find_contact"],
        "queries": [
            {"id": "Q1", "text": "Text the CTO about tomorrow's deployment", "expected_id": "+82-10-1234-5007"},
            {"id": "Q2", "text": "Send a message to whoever handles customer complaints", "expected_id": "+82-10-1234-5016"},
            {"id": "Q3", "text": "Message the legal team about the NDA", "expected_id": "+82-10-1234-5014"},
            {"id": "Q4", "text": "Tell the new intern to check their email", "expected_id": "+82-10-1234-5017"},
            {"id": "Q5", "text": "Ping the person in charge of company finances", "expected_id": "+82-10-1234-5015"},
        ],
    },
}
