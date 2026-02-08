# Real Estate Deal Finder

A web application that scrapes Companies House liquidation data to find real estate companies with potential deals. The system analyzes companies in liquidation, administration, or insolvency proceedings to identify properties that may be available at discounted prices.

## Features

- **Web Scraping**: Automatically scrapes Companies House liquidation data
- **Property Analysis**: Analyzes property details, room counts, and pricing
- **Deal Scoring**: Scores potential deals based on various factors
- **Modern UI**: Clean, responsive web interface for easy searching
- **Database Storage**: Stores and manages scraped data efficiently
- **Filtering**: Advanced filtering by location, price, room count, and deal type

## Quick Start

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python main.py
```

3. Open your browser and go to `http://localhost:8000`

## Usage

1. **Scrape Data**: Use the scraping interface to fetch latest liquidation data
2. **Search Properties**: Filter by location, price range, room count
3. **Analyze Deals**: View deal scores and potential savings
4. **Export Results**: Download filtered results for further analysis

## Project Structure

- `main.py` - FastAPI application entry point
- `scraper/` - Web scraping modules
- `models/` - Database models and data structures
- `templates/` - HTML templates
- `static/` - CSS, JS, and static assets
- `database/` - Database setup and management

## Legal Notice

This tool is for educational and research purposes. Always verify data accuracy and comply with relevant regulations when using scraped data for business purposes. 