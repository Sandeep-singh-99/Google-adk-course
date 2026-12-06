from google.adk.agents.llm_agent import Agent
from pydantic import BaseModel
from google.adk import Workflow, Event

city_generator_agent = Agent(
    name="city_generator_agent",
    model="gemini-3.5-flash",
    instruction="""Return the name of a random city. Return only the name, nothing else.""",
)


class CityTime(BaseModel):
    time_info: str  # time information
    city: str  # city name


def lookup_time_function(node_input: str):
    return CityTime(
        time_info=f"The current time in {node_input} is 3:00 PM.", city=node_input
    )


city_report_agent = Agent(
    name="city_report_agent",
    model="gemini-flash-latest",
    input_schema=CityTime,
    instruction="""You receive a CityTime with time_info and city fields.
    Output a single line stating that it is that time in that city right
    now.""",
)


def completed_message_function(node_input: str):
    return Event(message=f"{node_input}\n WORKFLOW COMPLETED.")


process_message = Agent(
    name="process_message",
    model="gemini-3.5-flash",
    instruction="""Classify user messages into either "BUG", "CUSTOMER_SUPPORT", or "LOGISTICS". If you think a message
     applies to more than one category, reply with a comma separated list of categories. """,
)


def router(node_input: str):
    routes = node_input.split(",")
    routes = [route.strip() for route in routes]
    return Event(route=routes)


def response_1_bug():
    return Event(message="Handling bug...")


def response_2_support():
    return Event(message="Handling customer support...")


def response_3_logistics():
    return Event(message="Handling logistics...")


# root_agent = Agent(
#     model='gemini-3.5-flash',
#     name='root_agent',
#     description='A helpful assistant for user questions.',
#     instruction='Answer user questions to the best of your knowledge',
#     edges=[
#         ("START", city_generator_agent, lookup_time_function, city_report_agent, completed_message_function)
#     ]
# )


root_agent = Agent(
    name="root_agent",
    model="gemini-3.5-flash",
    edges=[
        ("START", process_message, router),
        (
            router,
            {
                "BUG": response_1_bug,
                "CUSTOMER_SUPPORT": response_2_support,
                "LOGISTICS": response_3_logistics,
            },
        ),
    ],
)

# Build graph routes for agent workflows. 

"""
root_agent = Workflow(
  name="routing_workflow",
  edges=[
    ("START", process_message, router),
    (router,
      {
        "output-1": response_1,
        "output-2": response_2,
        "output-3": response_3,
      },
    ),
  ],
)
"""

# Parallel tasks: fan out and join paths

"""
from google.adk.workflow import JoinNode

my_join_node = JoinNode(name="my_join_node")

edges=[
    ("START", parallel_task_A, my_join_node),
    ("START", parallel_task_B, my_join_node),
    ("START", parallel_task_C, my_join_node),
    (my_join_node, final_task_D),
]
"""