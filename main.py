from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
import asyncio
from datetime import datetime
import json

from scraper.companies_house_scraper import CompaniesHouseScraper
from models.property import Property, DealScore
from database.database import DatabaseManager
from utils.deal_analyzer import DealAnalyzer

app = FastAPI(title="Real Estate Deal Finder", version="1.0.0")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Initialize components
db_manager = DatabaseManager()
scraper = CompaniesHouseScraper()
deal_analyzer = DealAnalyzer()

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await db_manager.initialize()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with search interface"""
    stats = await db_manager.get_statistics()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "stats": stats
    })

@app.get("/scrape", response_class=HTMLResponse)
async def scrape_page(request: Request):
    """Scraping interface page"""
    return templates.TemplateResponse("scrape.html", {"request": request})

@app.post("/api/scrape")
async def start_scraping():
    """Start the scraping process"""
    try:
        # Start scraping in background
        asyncio.create_task(scraper.scrape_companies_house())
        return {"status": "success", "message": "Scraping started successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/search", response_class=HTMLResponse)
async def search_page(request: Request):
    """Property search page"""
    return templates.TemplateResponse("search.html", {"request": request})

@app.post("/api/search")
async def search_properties(
    location: str = Form(""),
    min_price: float = Form(0),
    max_price: float = Form(1000000),
    min_rooms: int = Form(1),
    max_rooms: int = Form(10),
    deal_type: str = Form("all")
):
    """Search properties based on criteria"""
    try:
        properties = await db_manager.search_properties(
            location=location,
            min_price=min_price,
            max_price=max_price,
            min_rooms=min_rooms,
            max_rooms=max_rooms,
            deal_type=deal_type
        )
        
        # Analyze deals and add scores
        for prop in properties:
            prop.deal_score = deal_analyzer.calculate_deal_score(prop)
        
        return {"status": "success", "properties": [prop.to_dict() for prop in properties]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/properties")
async def get_properties():
    """Get all properties"""
    try:
        properties = await db_manager.get_all_properties()
        return {"status": "success", "properties": [prop.to_dict() for prop in properties]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/statistics")
async def get_statistics():
    """Get database statistics"""
    try:
        stats = await db_manager.get_statistics()
        return {"status": "success", "statistics": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/export")
async def export_data():
    """Export filtered data"""
    try:
        properties = await db_manager.get_all_properties()
        data = [prop.to_dict() for prop in properties]
        
        # Create CSV-like response
        csv_data = "Company,Location,Rooms,Price,Deal_Score,Status\n"
        for prop in data:
            csv_data += f"{prop['company_name']},{prop['location']},{prop['rooms']},{prop['price']},{prop.get('deal_score', 0)},{prop['status']}\n"
        
        return {"status": "success", "data": csv_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True) 