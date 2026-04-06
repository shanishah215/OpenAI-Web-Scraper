import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from openai import AsyncOpenAI
from typing import Dict, Any, List
from scrapper import scrape_url

app = FastAPI()

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class ScrapeRequest(BaseModel):
    url: str


class ScrapedData(BaseModel):
    title: str
    images: List[str]
    description: str
    full_text: str
    extra_data: Dict[str, Any]


class GeneratedPost(BaseModel):
    title: str
    intro: str
    body: str
    highlights: List[str]
    conclusion: str


class OpenAIResponse(BaseModel):
    title: str
    intro: str
    body: str
    highlights: List[str]
    conclusion: str


async def generate_post_with_gpt4o(scraped_data: ScrapedData) -> GeneratedPost:
    """Generate a new post using GPT-4o with structured output."""
    
    # Create image list text
    image_text = ""
    if scraped_data.images:
        image_text = f"\nImages found: {', '.join(scraped_data.images[:5])}"
    
    # Prepare prompt for GPT-4o with structured output
    prompt = f"""
    Based on the following scraped content, generate a new engaging post:

    Original Title: {scraped_data.title}
    Description: {scraped_data.description}
    Full Content: {scraped_data.full_text}
    Extra Data: {scraped_data.extra_data}
    {image_text}

    Generate the content with these requirements:
    - title: A compelling, engaging title
    - intro: An engaging introduction paragraph
    - body: Rephrased and expanded content based on the original
    - highlights: Array of 3-5 key points from the content
    - conclusion: A compelling conclusion
    """
    
    try:
        # Use structured output with Pydantic schema
        completion = await client.beta.chat.completions.parse(
            model="gpt-4o",
            messages=[
                {
                    "role": "system", 
                    "content": "You are a skilled content writer. Generate engaging posts based on scraped content using the provided schema."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format=OpenAIResponse,
            max_tokens=5000,
            temperature=0.7
        )
        
        # Get the parsed response
        answer = completion.choices[0].message.parsed
        if not answer:
            raise Exception("Unable to generate response - parsed content is None")
        
        # Convert to GeneratedPost model
        return GeneratedPost(
            title=answer.title,
            intro=answer.intro,
            body=answer.body,
            highlights=answer.highlights,
            conclusion=answer.conclusion
        )
            
    except Exception as e:
        print(f"Error generating content with GPT-4o: {str(e)}")
        # Fallback response
        return GeneratedPost(
            title="Error generating title",
            intro="Unable to generate introduction",
            body="Error occurred while generating content",
            highlights=["Error occurred"],
            conclusion="Unable to generate conclusion"
        )
    

@app.post("/scrape")
async def scrape_and_generate(request: ScrapeRequest):
    """
    Scrape URL and generate a new post using GPT-4o.
    """
    try:
        scraped_data_raw = scrape_url(request.url)
        
        scraped_data = ScrapedData(
            title=scraped_data_raw.get("title", ""),
            images=scraped_data_raw.get("images", []),
            description=scraped_data_raw.get("description", ""),
            full_text=scraped_data_raw.get("full_text", ""),
            extra_data=scraped_data_raw.get("extra_data", {})
        )

        
        generated_post = await generate_post_with_gpt4o(scraped_data)

        return JSONResponse(generated_post.model_dump())
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@app.get("/")
async def root():
    return {"message": "URL Scraper and Content Generator API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
