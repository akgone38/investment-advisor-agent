# This is the core code. It utilizes the LangGraph state machine approach used to route between the LLM and the specific tools based on the user's question.
import os
import sqlite3
from dotenv import load_dotenv

# LangChain Core and Tools
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.messages import HumanMessage

# LangGraph state machine components
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode

# Hugging Face integration
from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace


def load_environment():
    """
    Function: load_environment
    Purpose: Loads environment variables so the Hugging Face client can pick up the API token.
    """
    load_dotenv()


# ==========================================
# TOOL DEFINITIONS
# ==========================================

@tool
def execute_sql_query(query: str) -> str:
    """
    Tool: execute_sql_query
    Purpose: Queries the local SQL database for historical stock prices.
    Input: A valid SQL query string targeting the 'stock_prices' table. 
           Schema: company_name (TEXT) (e.g., 'Apple Inc.', 'Microsoft Corp.', 'Tesla Inc.'), closing_price (REAL), date (TEXT YYYY-MM-DD).
           Note: Data is for the year 2024. Use LIKE for company names if unsure.
    Returns: A stringified list of database row tuples.
    """
    try:
        connection = sqlite3.connect('stocks.db')
        cursor = connection.cursor()
        cursor.execute(query)
        results = cursor.fetchall()
        connection.close()
        return str(results)
    except Exception as e:
        return f"Database execution error: {e}"


@tool
def calculate_investment_math(expression: str) -> str:
    """
    Tool: calculate_investment_math
    Purpose: Performs mathematical calculations for investment analysis, such as percentage growth, averages, or portfolio value.
    Input: A valid mathematical expression as a string (e.g., '(410.30 - 405.10) / 405.10 * 100').
    Returns: The numerical result as a string.
    """
    try:
        # Using a controlled eval for mathematical string parsing
        result = eval(expression, {"__builtins__": None}, {})
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"

# Instantiate the Search Engine Tool (DuckDuckGo requires no API keys)
web_search_tool = DuckDuckGoSearchRun(
    name="web_search", 
    description="Search the live web for current news, market sentiment, or recent events regarding a company."
)

# Bundle tools for the agent
available_tools = [execute_sql_query, calculate_investment_math, web_search_tool]


# ==========================================
# AGENT GRAPH CONSTRUCTION
# ==========================================

def initialize_bound_llm():
    """
    Function: initialize_bound_llm
    Purpose: Connects to a highly capable Hugging Face instruct model and binds the defined tools to its schema so it knows what APIs it can call.
    Returns: A tool-bound ChatHuggingFace object.
    """
    # Qwen2.5 is exceptionally good at routing tools and writing SQL on the free tier
    endpoint = HuggingFaceEndpoint(
        repo_id="Qwen/Qwen2.5-7B-Instruct",
        task="text-generation",
        temperature=0.1,
        max_new_tokens=512
    )
    llm = ChatHuggingFace(llm=endpoint)
    return llm.bind_tools(available_tools)


def agent_decision_node(state: MessagesState):
    """
    Function: agent_decision_node
    Purpose: The reasoning engine of the graph. Evaluates conversation history and decides whether to output a final answer or call a tool.
    """
    response = bound_llm.invoke(state["messages"])
    return {"messages": [response]}


def routing_condition(state: MessagesState):
    """
    Function: routing_condition
    Purpose: Inspects the LLM's latest output. If it requested a tool (SQL, Math, Search), routes to the ToolNode. Otherwise, ends execution.
    """
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return END


def compile_investment_agent():
    """
    Function: compile_investment_agent
    Purpose: Wires the LLM, the Tools, and the conditional routing logic into a cyclic LangGraph state machine.
    Returns: A compiled, executable graph.
    """
    global bound_llm 
    bound_llm = initialize_bound_llm()
    
    workflow = StateGraph(MessagesState)
    
    # Add the core processing nodes
    workflow.add_node("agent", agent_decision_node)
    workflow.add_node("tools", ToolNode(available_tools))
    
    # Define the flow edges
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", routing_condition, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent") # Force loop back to LLM after tool runs
    
    return workflow.compile()


# ==========================================
# BENCHMARKING AND EXECUTION
# ==========================================

def run_benchmark_test(graph, query: str):
    """
    Function: run_benchmark_test
    Purpose: Submits a complex investor query to the compiled graph and streams the execution steps to the console for observation.
    """
    print(f"\n{'='*60}")
    print(f"INVESTOR QUERY: {query}")
    print(f"{'='*60}\n")
    
    events = graph.stream(
        {"messages": [HumanMessage(content=query)]},
        stream_mode="values"
    )
    
    for event in events:
        latest_message = event["messages"][-1]
        latest_message.pretty_print()


def main():
    """
    Function: main
    Purpose: Orchestrates the application logic.
    """
    load_environment()
    
    print("Compiling Investment Advisor Agent...")
    investment_agent_graph = compile_investment_agent()
    
    # Benchmark 1: Testing SQL execution and Math calculation
    query_1 = "Get the closing prices for Microsoft on May 1st and May 15th from the database. Then calculate the percentage growth between those two dates."
    
    # Benchmark 2: Testing live search 
    query_2 = "Search the web for the latest news regarding Tesla's self-driving software. Summarize the sentiment for an investor."
    
    # Execute benchmarks
    run_benchmark_test(investment_agent_graph, query_1)
    run_benchmark_test(investment_agent_graph, query_2)

if __name__ == "__main__":
    main()