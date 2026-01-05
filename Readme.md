# Paylocity Job Scraper

A fast, async Python scraper for Paylocity-hosted job boards.

## Features
- 🚀 Async parallel HTTP requests
- 🔁 Automatic retries with backoff
- 📄 Extracts jobs from `window.pageData`
- 🧠 Uses JSON-LD for stable job details
- ❌ No browser automation (no Playwright)

## Requirements
- Python 3.9+
- aiohttp
- beautifulsoup4

## Installation

```bash
pip install -r requirements.txt
