from enum import Enum
from pydantic import BaseModel,ConfigDict,Field
class SummaryStyle(str,Enum):
    bullet_points="bullet_points"
    tldr="tldr"
    executive_summary="executive_summary"

class SummaryLength(str,Enum):
    short="short"
    medium="medium" 
    detailed="detailed"

class SummarizeRequest(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True)
    text:str=Field(
        min_length=50,
        max_length=20000,
        description="The text to summarize (50 to 20000 characters).",
    )
    style:SummaryStyle=Field(
        default=SummaryStyle.bullet_points,
        description="The writing style of the summary.",
    )
    length:SummaryLength=Field(
        default=SummaryLength.medium,
        description="How long the summary should be",
    )

class SummaryContent(BaseModel):
    title:str=Field(..., description="A short,clear title for the text.")
    summary:str=Field(..., description="The summary itself.")
    key_takeaways:list[str]=Field(
        ..., description="The most important points as short sentences."
    )

class UsageInfo(BaseModel):
    prompt_tokens:int=Field(...,ge=0,description="Tokens in what we sent.")
    completion_tokens:int=Field(...,ge=0,description="Tokens in the reply.")
    total_tokens:int=Field(...,ge=0,description="Prompt+completion tokens.")
    cost_usd:float=Field(...,ge=0,description="Estimated cost in US dollars.")

class SummarizeResponse(BaseModel):
    result:SummaryContent
    usage:UsageInfo

