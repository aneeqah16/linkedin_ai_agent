from typing import TypedDict


class LinkedInAgentState(TypedDict):
    mode: str 
    user_input: str 
    research_results: list[dict]
    analyst_analysis: str
    content_plan : dict


    