# Storage Facility Underwriting Agent

An AI-powered underwriting system for storage facility investments that automates data collection, analysis, and financial modeling.

## Features

### Automated Data Collection
- **Tax Assessment Scraping**: Automatically retrieves property tax data from county assessor websites
- **Competitor Rate Analysis**: Finds and analyzes rates from nearby storage facilities
- **P&L Classification**: Processes and categorizes profit & loss statements from CSV or PDF formats

### Financial Modeling
- **Excel Model Generation**: Creates comprehensive underwriting models with:
  - Current and pro forma unit mix analysis
  - Revenue projections with escalation
  - Expense modeling with industry benchmarks
  - Debt service calculations
  - IRR, cap rate, and cash-on-cash return metrics
  - 5-year cash flow projections

### Interactive Dashboard
- **Real-time Analysis Progress**: Track scraping and analysis status
- **KPI Visualization**: Key metrics displayed in an intuitive interface
- **Export Options**: Download complete Excel models and PDF reports

## Tech Stack

### Backend
- **Python 3.11**: Core processing engine
- **FastAPI**: REST API framework
- **Playwright**: Web scraping automation
- **OpenPyXL**: Excel file manipulation
- **Pandas**: Data processing and analysis
- **Structlog**: Structured logging

### Frontend
- **React 18**: UI framework
- **TypeScript**: Type-safe development
- **Material-UI**: Apple-like design system
- **Recharts**: Data visualization
- **Framer Motion**: Smooth animations

## Installation

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (for containerized deployment)

### Local Development

1. Clone the repository:
```bash
git clone https://github.com/yourusername/storage-facility-underwriting-agent.git
cd storage-facility-underwriting-agent
```

2. Install backend dependencies:
```bash
cd backend
pip install -r requirements.txt
playwright install chromium
```

3. Install frontend dependencies:
```bash
cd frontend
npm install
```

4. Start the backend server:
```bash
cd backend
uvicorn api.main:app --reload --port 8000
```

5. Start the frontend development server:
```bash
cd frontend
npm start
```

The application will be available at http://localhost:3000

### Docker Deployment

1. Build and run with Docker Compose:
```bash
docker-compose up --build
```

The application will be available at http://localhost

## Deployment on Render

This project is configured for deployment on Render.com:

1. Fork this repository
2. Connect your GitHub account to Render
3. Create new services from the `render.yaml` blueprint
4. Configure environment variables in Render dashboard
5. Deploy!

## Usage

### Starting an Analysis

1. Navigate to the homepage
2. Enter facility information:
   - Facility name and address
   - Parcel IDs for tax lookup
   - Purchase price and financing details

3. Configure investment parameters:
   - Revenue/expense escalation rates
   - Exit cap rate
   - Debt terms (LTV, rate, amortization)

4. Upload P&L data (optional):
   - Supports CSV and PDF formats
   - Automatically categorizes line items

5. Start the analysis:
   - Real-time progress tracking
   - Automated scraping begins
   - Excel model generation

### Viewing Results

Once analysis is complete:
- **Dashboard**: Interactive visualizations of key metrics
- **Excel Download**: Complete underwriting model with all formulas preserved
- **PDF Report**: Quicklook summary for presentations

## Excel Model Structure

The generated Excel model includes:

- **Quicklook**: Executive summary with key metrics
- **Unit Mix**: Current and pro forma unit analysis
- **Comp Rates**: Market rate comparisons
- **Rate Adjustment**: Market-based pricing recommendations
- **P&L**: Detailed income and expense projections
- **Tax Info**: Property tax calculations
- **Model**: 5-year cash flow projections and returns

## API Documentation

### Core Endpoints

- `POST /api/analyze`: Start new underwriting analysis
- `GET /api/status/{job_id}`: Check analysis progress
- `GET /api/download/{job_id}/excel`: Download Excel model
- `GET /api/download/{job_id}/pdf`: Download PDF report
- `GET /api/dashboard/{job_id}`: Get dashboard data

### WebSocket

- `WS /ws/{job_id}`: Real-time analysis updates

## Configuration

### Environment Variables

```env
# Backend
PYTHONUNBUFFERED=1
PORT=8000

# Frontend
REACT_APP_API_URL=http://localhost:8000
```

### Supported Counties

The system includes specialized scrapers for:
- Sevier County, AR
- Dallas County, TX
- Los Angeles County, CA
- Cook County, IL
- Maricopa County, AZ

Generic scraping available for all other counties.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a pull request

## License

This project is proprietary software. All rights reserved.

## Support

For issues and questions, please open a GitHub issue or contact the development team.