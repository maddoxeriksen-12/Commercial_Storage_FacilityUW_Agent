"""
FastAPI application for Storage Facility Underwriting Agent
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio
import uuid
from datetime import datetime
from pathlib import Path
import json
import yaml
import tempfile
import structlog
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import UnderwritingAgent
from models.facility import (
    FacilityModel, InvestmentAssumptions, DebtAssumptions,
    TaxInfo, MarketAnalysis
)

logger = structlog.get_logger()

# Initialize FastAPI app
app = FastAPI(
    title="Storage Facility Underwriting API",
    description="AI-powered underwriting agent for storage facilities",
    version="1.0.0"
)

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://*.onrender.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store analysis jobs
analysis_jobs: Dict[str, Dict] = {}


class AnalysisRequest(BaseModel):
    """Request model for starting an analysis"""
    facility_name: str
    address: str
    city_zip: str
    parcel_ids: List[str]
    purchase_price: float
    capex: Optional[float] = 0
    closing_costs: Optional[float] = 0
    deal_source: Optional[str] = "Direct"

    # Assumptions
    revenue_expense_escalator: Optional[float] = 0.03
    exit_cap_rate: Optional[float] = 0.0725
    months_to_stabilization: Optional[int] = 18

    # Debt parameters
    ltv: Optional[float] = 0.70
    interest_rate: Optional[float] = 0.055
    amortization_years: Optional[int] = 30
    interest_only_months: Optional[int] = 0

    # Comp search parameters
    search_radius_miles: Optional[float] = 15
    max_comps: Optional[int] = 10

    # Tax settings
    reassessment_on_purchase: Optional[bool] = True


class AnalysisStatus(BaseModel):
    """Status of an analysis job"""
    job_id: str
    status: str  # pending, running, complete, failed
    progress: float  # 0-100
    current_step: Optional[str] = None
    results: Optional[Dict] = None
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Storage Facility Underwriting API",
        "status": "active",
        "endpoints": {
            "POST /api/analyze": "Start underwriting analysis",
            "GET /api/status/{job_id}": "Check analysis status",
            "GET /api/download/{job_id}/excel": "Download Excel model",
            "GET /api/download/{job_id}/pdf": "Download PDF report",
            "POST /api/upload/pnl": "Upload P&L data",
            "GET /api/dashboard/{job_id}": "Get dashboard data"
        }
    }


@app.post("/api/analyze", response_model=AnalysisStatus)
async def start_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Start underwriting analysis for a storage facility

    This endpoint initiates the scraping and analysis process
    """
    # Generate job ID
    job_id = str(uuid.uuid4())

    # Create configuration for the agent
    config = {
        "facility": {
            "name": request.facility_name,
            "address": request.address,
            "city_zip": request.city_zip,
            "parcel_ids": request.parcel_ids,
            "purchase_price": request.purchase_price,
            "capex": request.capex,
            "closing_costs": request.closing_costs,
            "deal_source": request.deal_source
        },
        "assumptions": {
            "revenue_expense_escalator": request.revenue_expense_escalator,
            "exit_cap_rate": request.exit_cap_rate,
            "months_to_stabilization": request.months_to_stabilization,
            "ramp_month1_rental_pct": 0.095  # Default
        },
        "debt": {
            "ltv": request.ltv,
            "rate": request.interest_rate,
            "amort_years": request.amortization_years,
            "interest_only_months": request.interest_only_months
        },
        "comps": {
            "search_radius_miles": request.search_radius_miles,
            "max_comps": request.max_comps,
            "filters": {
                "exclude_brands": [],
                "include_keywords": ["storage", "self storage", "mini storage"]
            },
            "prefer_public_rates": True
        },
        "tax": {
            "reassessment_on_purchase": request.reassessment_on_purchase,
            "portals": []  # Will be discovered automatically
        },
        "output": {
            "save_as": f"/tmp/underwriting_{job_id}.xlsx",
            "export_quicklook_pdf": True
        }
    }

    # Initialize job tracking
    analysis_jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "current_step": "Initializing",
        "results": None,
        "error": None,
        "created_at": datetime.now(),
        "completed_at": None,
        "config": config
    }

    # Start analysis in background
    background_tasks.add_task(run_analysis, job_id, config)

    return AnalysisStatus(**analysis_jobs[job_id])


async def run_analysis(job_id: str, config: Dict):
    """Run the underwriting analysis (background task)"""
    try:
        # Update status
        analysis_jobs[job_id]["status"] = "running"
        analysis_jobs[job_id]["progress"] = 5
        analysis_jobs[job_id]["current_step"] = "Loading template"

        # Create temporary config file
        config_path = f"/tmp/config_{job_id}.yml"
        with open(config_path, 'w') as f:
            yaml.dump(config, f)

        # Get template path (you would upload this or have it stored)
        template_path = "/tmp/Storage_Facility_Underwriting_Model_Template.xlsx"

        # Initialize agent
        analysis_jobs[job_id]["progress"] = 10
        analysis_jobs[job_id]["current_step"] = "Initializing agent"

        agent = UnderwritingAgent(config_path, template_path)

        # Run analysis with progress updates
        analysis_jobs[job_id]["progress"] = 20
        analysis_jobs[job_id]["current_step"] = "Scraping tax data"

        # Run the main analysis
        results = await agent.run()

        # Update job with results
        analysis_jobs[job_id]["status"] = "complete"
        analysis_jobs[job_id]["progress"] = 100
        analysis_jobs[job_id]["current_step"] = "Analysis complete"
        analysis_jobs[job_id]["results"] = results
        analysis_jobs[job_id]["completed_at"] = datetime.now()

        logger.info("Analysis completed", job_id=job_id)

    except Exception as e:
        logger.error("Analysis failed", job_id=job_id, error=str(e))
        analysis_jobs[job_id]["status"] = "failed"
        analysis_jobs[job_id]["error"] = str(e)
        analysis_jobs[job_id]["completed_at"] = datetime.now()


@app.get("/api/status/{job_id}", response_model=AnalysisStatus)
async def get_analysis_status(job_id: str):
    """Get the status of an analysis job"""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    return AnalysisStatus(**analysis_jobs[job_id])


@app.get("/api/download/{job_id}/excel")
async def download_excel_model(job_id: str):
    """Download the completed Excel model"""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = analysis_jobs[job_id]
    if job["status"] != "complete":
        raise HTTPException(status_code=400, detail="Analysis not complete")

    excel_path = job["config"]["output"]["save_as"]
    if not Path(excel_path).exists():
        raise HTTPException(status_code=404, detail="Excel file not found")

    return FileResponse(
        excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"underwriting_{job['config']['facility']['name']}.xlsx"
    )


@app.get("/api/download/{job_id}/pdf")
async def download_pdf_report(job_id: str):
    """Download the PDF report"""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = analysis_jobs[job_id]
    if job["status"] != "complete":
        raise HTTPException(status_code=400, detail="Analysis not complete")

    pdf_path = job["config"]["output"]["save_as"].replace('.xlsx', '_quicklook.pdf')
    if not Path(pdf_path).exists():
        raise HTTPException(status_code=404, detail="PDF file not found")

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"quicklook_{job['config']['facility']['name']}.pdf"
    )


@app.post("/api/upload/pnl")
async def upload_pnl_data(
    job_id: str,
    file: UploadFile = File(...)
):
    """Upload P&L data for analysis"""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    # Save uploaded file
    temp_path = f"/tmp/pnl_{job_id}_{file.filename}"
    with open(temp_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # Store path for analysis
    analysis_jobs[job_id]["pnl_path"] = temp_path

    return {"message": "P&L file uploaded successfully", "filename": file.filename}


@app.get("/api/dashboard/{job_id}")
async def get_dashboard_data(job_id: str):
    """Get dashboard data for visualization"""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = analysis_jobs[job_id]
    if job["status"] != "complete":
        raise HTTPException(status_code=400, detail="Analysis not complete")

    results = job["results"]
    summary = results.get("summary", {})

    # Prepare dashboard data
    dashboard = {
        "kpis": {
            "purchase_price": job["config"]["facility"]["purchase_price"],
            "current_gpi": summary.get("current_gpi", 0),
            "pro_forma_gpi": summary.get("pro_forma_gpi", 0),
            "irr": summary.get("irr", 0),
            "cap_rate_stabilized": summary.get("cap_rate_stabilized", 0),
            "cash_on_cash": summary.get("cash_on_cash", 0)
        },
        "tax_analysis": results.get("tax_data", {}),
        "competitor_analysis": results.get("comp_data", {}),
        "charts": {
            "revenue_projection": generate_revenue_projection(results),
            "occupancy_ramp": generate_occupancy_ramp(results),
            "cash_flow": generate_cash_flow_chart(results)
        },
        "facility_info": job["config"]["facility"],
        "assumptions": job["config"]["assumptions"]
    }

    return dashboard


def generate_revenue_projection(results: Dict) -> Dict:
    """Generate revenue projection chart data"""
    # This would calculate based on escalation rates
    years = [2024, 2025, 2026, 2027, 2028]
    base_revenue = results.get("summary", {}).get("current_gpi", 1000000)
    escalator = 0.03

    revenues = []
    for i, year in enumerate(years):
        revenue = base_revenue * (1 + escalator) ** i
        revenues.append(revenue)

    return {
        "labels": years,
        "datasets": [{
            "label": "Projected Revenue",
            "data": revenues
        }]
    }


def generate_occupancy_ramp(results: Dict) -> Dict:
    """Generate occupancy ramp chart data"""
    months = list(range(1, 19))  # 18 months to stabilization
    current_occ = 0.75  # Example
    target_occ = 0.90

    occupancies = []
    for month in months:
        # Linear ramp for simplicity
        occ = current_occ + (target_occ - current_occ) * (month / 18)
        occupancies.append(occ * 100)

    return {
        "labels": [f"Month {m}" for m in months],
        "datasets": [{
            "label": "Occupancy %",
            "data": occupancies
        }]
    }


def generate_cash_flow_chart(results: Dict) -> Dict:
    """Generate cash flow chart data"""
    years = [1, 2, 3, 4, 5]
    base_cf = 250000  # Example base cash flow

    cash_flows = []
    for year in years:
        cf = base_cf * (1.03 ** year)  # 3% growth
        cash_flows.append(cf)

    return {
        "labels": [f"Year {y}" for y in years],
        "datasets": [{
            "label": "Net Cash Flow",
            "data": cash_flows
        }]
    }


@app.get("/api/markets")
async def get_supported_markets():
    """Get list of supported markets/counties for tax scraping"""
    return {
        "markets": [
            {"state": "AR", "county": "Sevier", "quality": "high"},
            {"state": "TX", "county": "Dallas", "quality": "medium"},
            {"state": "CA", "county": "Los Angeles", "quality": "medium"},
            {"state": "IL", "county": "Cook", "quality": "medium"},
            {"state": "AZ", "county": "Maricopa", "quality": "medium"}
        ],
        "note": "Other counties supported with generic scraping"
    }


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket, job_id: str):
    """WebSocket for real-time updates during analysis"""
    await websocket.accept()

    if job_id not in analysis_jobs:
        await websocket.send_json({"error": "Job not found"})
        await websocket.close()
        return

    # Send updates while job is running
    while analysis_jobs[job_id]["status"] == "running":
        await websocket.send_json({
            "status": analysis_jobs[job_id]["status"],
            "progress": analysis_jobs[job_id]["progress"],
            "current_step": analysis_jobs[job_id]["current_step"]
        })
        await asyncio.sleep(1)

    # Send final status
    await websocket.send_json({
        "status": analysis_jobs[job_id]["status"],
        "progress": 100,
        "complete": True
    })
    await websocket.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)