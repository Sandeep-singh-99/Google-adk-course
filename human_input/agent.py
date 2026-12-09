
from google.adk import Workflow
from google.adk.agents import Agent
from google.adk.events import RequestInput
from pydantic import BaseModel, Field


# ==========================================
# 1. Define structured output schemas
# ==========================================

class Activity(BaseModel):
    name: str
    description: str


class ActivitiesList(BaseModel):
    itinerary: list[Activity]


class UserFeedback(BaseModel):
    approved: bool
    rating: int = Field(ge=1, le=5)
    user_response: str


# ==========================================
# 2. Create itinerary generation agent
# ==========================================

itinerary_agent = Agent(
    name="itinerary_agent",
    model="gemini-flash-latest",
    description="Generates personalized travel itineraries.",
    instruction="""
    You are a professional travel planning assistant.

    Generate a personalized travel itinerary based on
    the user's destination, interests and requirements.

    Include a name and description for every activity.

    Follow the ActivitiesList output schema.
    """,
    output_schema=ActivitiesList
)


# ==========================================
# 3. Human input node
# ==========================================

async def get_user_feedback(node_input: ActivitiesList):
    """
    Pause the workflow and collect human feedback.
    """

    itinerary = "\n".join(
        f"{index}. {activity.name}: {activity.description}"
        for index, activity in enumerate(
            node_input.itinerary,
            start=1
        )
    )

    message = f"""
    Here is your recommended travel itinerary:

    {itinerary}

    Please review the itinerary and provide:

    1. Approval (true or false)
    2. Rating (1 to 5)
    3. Feedback or requested changes
    """

    # Pause workflow execution
    yield RequestInput(
        message=message,
        payload=node_input,
        response_schema=UserFeedback
    )


# ==========================================
# 4. Process human feedback
# ==========================================

def process_feedback(node_input):
    """
    Receive the human response and validate it.
    """

    try:
        if isinstance(node_input, str):
            feedback = UserFeedback.model_validate_json(
                node_input
            )
        else:
            feedback = UserFeedback.model_validate(
                node_input
            )

    except ValueError as error:
        return {
            "status": "error",
            "message": "Invalid feedback format.",
            "details": str(error)
        }

    # Human approved the itinerary
    if feedback.approved:
        return {
            "status": "approved",
            "message": "Your itinerary has been approved.",
            "rating": feedback.rating,
            "feedback": feedback.user_response
        }

    # Human rejected the itinerary
    return {
        "status": "revision_required",
        "message": "Your itinerary requires changes.",
        "rating": feedback.rating,
        "feedback": feedback.user_response
    }


# ==========================================
# 5. Create graph workflow
# ==========================================

root_agent = Workflow(
    name="root_agent",
    edges=[
        (
            "START",
            itinerary_agent,
            get_user_feedback,
            process_feedback
        )
    ]
)
