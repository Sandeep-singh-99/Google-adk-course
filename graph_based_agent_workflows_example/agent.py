from google.adk.agents.llm_agent import Agent
from pydantic import BaseModel
from google.adk import Workflow, Event

city_generator_agent = Agent(
    name="city_generator_agent",
    model="gemini-3.5-flash",
    instruction="""Return the name of a random city. Return only the name, nothing else."""
)

class CityTime(BaseModel):
    time_info: str # time information
    city: str # city name

def lookup_time_function(node_input: str):
    return CityTime(time_info=f"The current time in {node_input} is 3:00 PM.", city=node_input)

city_report_agent = Agent(
    name="city_report_agent",
    model="gemini-flash-latest",
    input_schema=CityTime,
    instruction="""You receive a CityTime with time_info and city fields.
    Output a single line stating that it is that time in that city right
    now.""",
)

def completed_message_function(node_input: str):
    return Event(
        message=f"{node_input}\n WORKFLOW COMPLETED."
    )


root_agent = Agent(
    model='gemini-3.5-flash',
    name='root_agent',
    description='A helpful assistant for user questions.',
    instruction='Answer user questions to the best of your knowledge',
    edges=[
        ("START", city_generator_agent, lookup_time_function, city_report_agent, completed_message_function)
    ]
)
