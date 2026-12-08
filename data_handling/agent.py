from google.adk.agents.llm_agent import Agent
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field
from google.adk import Event, Workflow

MODEL = "gemini-3.5-flash"

class TicketInput(BaseModel):
    ticket_id: str
    message: str

class TicketClassification(BaseModel):
    ticket_id: str

    category: Literal[
        "technical_issue",
        "billing_issue",
        "account_issue",
    ]

    priority: Literal[
        "low",
        "medium",
        "high",
    ]

    message: str
    summary: str

async def prepare_ticket(node_input: str):
    ticket_id = str(uuid4())[:8]

    yield Event(
        message="Analyzing your support request..."
    )

    ticket = TicketInput(
        ticket_id=ticket_id,
        message=node_input
    )

    yield Event(
        state={
            "ticket_id": ticket_id,
            "ticket_status": "processing",
            "original_message": node_input
        },
        output=ticket
    )

classifier_agent = Agent(
    name="classifier_agent",
    model=MODEL,

    input_schema=TicketInput,
    output_schema=TicketClassification,

    instruction="""
    You are a customer support classifier.

    Classify each customer ticket.

    Categories:
    - technical: software bugs, login issues,
      crashes and technical problems.
    - billing: payments, refunds and subscriptions.
    - general: all other questions.

    Priority:
    - low
    - medium
    - high

    Preserve the original ticket_id and message.

    Generate a short summary of the issue.

    Return the required structured output.
    """,

    mode="single_turn"
)


async def route_ticket(
    node_input: TicketClassification
):

    category = node_input.category

    yield Event(
        message=f"Connecting you to {category} support..."
    )

    yield Event(
        route=category,

        output=node_input,

        state={
            "ticket_category": category,
            "ticket_priority": node_input.priority,
            "ticket_status": "assigned"
        }
    )


# =====================================
# 5. TECHNICAL SUPPORT AGENT
# =====================================

technical_agent = Agent(
    name="technical_agent",
    model=MODEL,

    input_schema=TicketClassification,

    instruction="""
    You are a technical support engineer.

    Analyze the customer's issue and provide
    clear troubleshooting instructions.

    Include the ticket ID in your response.

    Do not claim that a problem has been fixed
    unless it has actually been verified.
    """,

    mode="single_turn"
)


# =====================================
# 6. BILLING SUPPORT AGENT
# =====================================

billing_agent = Agent(
    name="billing_agent",
    model=MODEL,

    input_schema=TicketClassification,

    instruction="""
    You are a billing support specialist.

    Help customers understand payments,
    subscriptions and refund procedures.

    Include the ticket ID in your response.

    Do not claim to issue refunds or modify
    payments because you have no payment tools.
    """,

    mode="single_turn"
)


# =====================================
# 7. GENERAL SUPPORT AGENT
# =====================================

general_agent = Agent(
    name="general_agent",
    model=MODEL,

    input_schema=TicketClassification,

    instruction="""
    You are a general customer support assistant.

    Answer customer questions politely and clearly.

    Include the ticket ID in your response.
    """,

    mode="single_turn"
)


# root_agent = Agent(
#     model='gemini-3.5-flash',
#     name='root_agent',
#     description='A helpful assistant for user questions.',
#     instruction='Answer user questions to the best of your knowledge',
# )


root_agent = Workflow(
    name="root_agent",

    edges=[
        (
            "START",
            prepare_ticket,
            classifier_agent,
            route_ticket
        ),

        (
            route_ticket,
            {
                "technical": technical_agent,
                "billing": billing_agent,
                "general": general_agent
            }
        )
    ]
)