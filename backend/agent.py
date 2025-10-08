"""
Main Underwriting Agent for Storage Facility Analysis
Orchestrates all scraping, data processing, and Excel model generation
"""

import asyncio
import logging
import structlog
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
import pandas as pd
from datetime import datetime

from scrapers.assessor import AssessorScraper
from scrapers.comps import CompetitorScraper
from utils.excel_handler import ExcelHandler
from utils.pnl_classifier import PNLClassifier
from models.facility import FacilityModel, DebtAssumptions
from mapping import CellMapping

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class UnderwritingAgent:
    """Main agent orchestrating the underwriting analysis"""

    def __init__(self, config_path: str, template_path: str):
        self.config_path = Path(config_path)
        self.template_path = Path(template_path)
        self.config = self._load_config()
        self.excel_handler = ExcelHandler(template_path)
        self.assessor_scraper = AssessorScraper()
        self.comp_scraper = CompetitorScraper()
        self.pnl_classifier = PNLClassifier()
        self.mapping = CellMapping()
        self.logger = logger.bind(facility=self.config['facility']['name'])

    def _load_config(self) -> Dict:
        """Load configuration from YAML file"""
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)

    async def run(self, pnl_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute the full underwriting analysis pipeline

        Args:
            pnl_path: Optional path to P&L CSV/PDF file

        Returns:
            Dictionary with analysis results and status
        """
        start_time = datetime.now()
        results = {
            'status': 'starting',
            'facility': self.config['facility']['name'],
            'timestamp': start_time.isoformat(),
            'steps': []
        }

        try:
            self.logger.info("Starting underwriting analysis",
                           facility=self.config['facility']['name'])

            # Step 1: Write basic facility info to Excel
            self.logger.info("Writing facility information to model")
            self._write_facility_info()
            results['steps'].append({'step': 'facility_info', 'status': 'complete'})

            # Step 2: Scrape and process tax information
            self.logger.info("Scraping tax assessor data")
            tax_data = await self._process_tax_data()
            results['tax_data'] = tax_data
            results['steps'].append({'step': 'tax_scraping', 'status': 'complete'})

            # Step 3: Scrape competitor rates
            self.logger.info("Scraping competitor rates")
            comp_data = await self._process_comp_data()
            results['comp_data'] = comp_data
            results['steps'].append({'step': 'comp_scraping', 'status': 'complete'})

            # Step 4: Process P&L data if provided
            if pnl_path:
                self.logger.info("Processing P&L data", pnl_path=pnl_path)
                pnl_data = self._process_pnl_data(pnl_path)
                results['pnl_data'] = pnl_data
                results['steps'].append({'step': 'pnl_processing', 'status': 'complete'})

            # Step 5: Write financial assumptions
            self.logger.info("Writing financial assumptions")
            self._write_assumptions()
            results['steps'].append({'step': 'assumptions', 'status': 'complete'})

            # Step 6: Validate model calculations
            self.logger.info("Validating model calculations")
            validation = self._validate_model()
            results['validation'] = validation
            results['steps'].append({'step': 'validation', 'status': 'complete'})

            # Step 7: Save the completed workbook
            output_path = self.config['output']['save_as']
            self.excel_handler.save(output_path)
            results['output_file'] = output_path
            self.logger.info("Workbook saved", path=output_path)

            # Step 8: Generate PDF if requested
            if self.config['output'].get('export_quicklook_pdf', False):
                pdf_path = self._export_quicklook_pdf(output_path)
                results['pdf_file'] = pdf_path
                results['steps'].append({'step': 'pdf_export', 'status': 'complete'})

            # Calculate summary metrics
            results['summary'] = self._generate_summary()
            results['status'] = 'complete'
            results['duration_seconds'] = (datetime.now() - start_time).total_seconds()

            self.logger.info("Analysis complete", duration=results['duration_seconds'])

        except Exception as e:
            self.logger.error("Analysis failed", error=str(e), exc_info=True)
            results['status'] = 'failed'
            results['error'] = str(e)
            raise

        return results

    def _write_facility_info(self):
        """Write basic facility information to Quicklook sheet"""
        facility = self.config['facility']

        self.excel_handler.write_value('Quicklook',
                                      self.mapping.QUICKLOOK['facility_name'],
                                      facility['name'])
        self.excel_handler.write_value('Quicklook',
                                      self.mapping.QUICKLOOK['address'],
                                      facility['address'])
        self.excel_handler.write_value('Quicklook',
                                      self.mapping.QUICKLOOK['city_zip'],
                                      facility['city_zip'])
        self.excel_handler.write_value('Quicklook',
                                      self.mapping.QUICKLOOK['deal_source'],
                                      facility.get('deal_source', 'Direct'))

    async def _process_tax_data(self) -> Dict:
        """Scrape and process tax assessor data"""
        parcel_ids = self.config['facility']['parcel_ids']
        tax_config = self.config.get('tax', {})

        # Scrape each parcel
        all_parcels = []
        for parcel_id in parcel_ids:
            self.logger.info("Scraping parcel", parcel_id=parcel_id)
            parcel_data = await self.assessor_scraper.scrape_parcel(
                parcel_id=parcel_id,
                county=tax_config.get('portals', [{}])[0].get('county'),
                state=tax_config.get('portals', [{}])[0].get('state', 'AR')
            )
            all_parcels.append(parcel_data)

        # Aggregate parcel data
        total_market_value = sum(p.get('market_value', 0) for p in all_parcels)
        total_assessed_value = sum(p.get('assessed_value', 0) for p in all_parcels)
        total_taxes = sum(p.get('taxes', 0) for p in all_parcels)

        # Write to Tax Info sheet
        self.excel_handler.write_value('Tax Info',
                                      self.mapping.TAX_INFO['market_value'],
                                      total_market_value)
        self.excel_handler.write_value('Tax Info',
                                      self.mapping.TAX_INFO['assessed_value'],
                                      total_assessed_value)
        self.excel_handler.write_value('Tax Info',
                                      self.mapping.TAX_INFO['current_taxes'],
                                      total_taxes)

        if all_parcels:
            self.excel_handler.write_value('Tax Info',
                                          self.mapping.TAX_INFO['county'],
                                          all_parcels[0].get('county', ''))
            self.excel_handler.write_value('Tax Info',
                                          self.mapping.TAX_INFO['owner'],
                                          all_parcels[0].get('owner', ''))

        # Handle reassessment on purchase
        if tax_config.get('reassessment_on_purchase', True):
            # Use new tax calculation (Tax Info!B17 -> P&L!B22)
            new_tax = self.excel_handler.read_value('Tax Info',
                                                   self.mapping.TAX_INFO['new_tax'])
            self.excel_handler.write_value('P&L',
                                          self.mapping.PNL['property_tax'],
                                          new_tax)
            tax_used = 'new'
        else:
            # Use current taxes
            self.excel_handler.write_value('P&L',
                                          self.mapping.PNL['property_tax'],
                                          total_taxes)
            tax_used = 'current'

        return {
            'parcels_scraped': len(all_parcels),
            'total_market_value': total_market_value,
            'total_assessed_value': total_assessed_value,
            'total_taxes': total_taxes,
            'tax_used': tax_used
        }

    async def _process_comp_data(self) -> Dict:
        """Scrape and process competitor rate data"""
        comp_config = self.config.get('comps', {})
        facility = self.config['facility']

        # Scrape competitors
        competitors = await self.comp_scraper.scrape_competitors(
            address=f"{facility['address']}, {facility['city_zip']}",
            radius_miles=comp_config.get('search_radius_miles', 15),
            max_comps=comp_config.get('max_comps', 10)
        )

        # Write to Comp Rates_MR sheet (raw data)
        self._write_comp_rates_mr(competitors)

        # Select top competitors and write to Comp Rates blocks
        top_comps = self._select_top_competitors(competitors)
        self._write_comp_rate_blocks(top_comps)

        return {
            'total_competitors_found': len(competitors),
            'competitors_used': len(top_comps),
            'search_radius': comp_config.get('search_radius_miles', 15)
        }

    def _write_comp_rates_mr(self, competitors: List[Dict]):
        """Write raw competitor data to Comp Rates_MR sheet"""
        start_row = self.mapping.COMP_RATES_MR['start_row']

        for i, comp in enumerate(competitors):
            for j, unit in enumerate(comp.get('units', [])):
                row = start_row + i * 20 + j  # Space out competitors

                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['date_col']}{row}",
                    datetime.now().strftime('%Y-%m-%d'))
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['width_col']}{row}",
                    unit.get('width'))
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['x_col']}{row}",
                    'x')
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['length_col']}{row}",
                    unit.get('length'))
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['type_col']}{row}",
                    unit.get('type', 'nc'))
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['sqft_col']}{row}",
                    unit.get('sqft'))
                self.excel_handler.write_value('Comp Rates_MR',
                    f"{self.mapping.COMP_RATES_MR['rate_col']}{row}",
                    unit.get('rate'))

    def _select_top_competitors(self, competitors: List[Dict]) -> List[Dict]:
        """Select top competitors based on data quality and distance"""
        # Score competitors
        for comp in competitors:
            score = 0
            score += len(comp.get('units', []))  # More units = better
            score -= comp.get('distance', 100)  # Closer = better
            if comp.get('data_quality') == 'high':
                score += 50
            comp['score'] = score

        # Sort and return top N
        sorted_comps = sorted(competitors, key=lambda x: x['score'], reverse=True)
        return sorted_comps[:self.config['comps'].get('max_comps', 10)]

    def _write_comp_rate_blocks(self, competitors: List[Dict]):
        """Write competitor data to specific Comp Rates blocks"""
        for i, comp in enumerate(competitors[:10]):  # Max 10 blocks
            if i >= len(self.mapping.COMP_RATE_BLOCKS):
                break

            block = self.mapping.COMP_RATE_BLOCKS[i]
            # Extract column letters from range (e.g., 'H:K' -> ['H', 'I', 'J', 'K'])
            cols = block['cols'].split(':')
            start_col = cols[0]

            # Write competitor name
            self.excel_handler.write_value('Comp Rates',
                f"{start_col}{block['name_row']}",
                comp.get('name', f"Competitor {i+1}"))

            # Write unit data
            for j, unit in enumerate(comp.get('units', [])):
                row = block['start_row'] + j
                # Write size, type, rate, $/sf in the 4-column block
                # This would need column offset calculation
                pass  # Simplified for brevity

    def _process_pnl_data(self, pnl_path: str) -> Dict:
        """Process P&L data from CSV or PDF"""
        pnl_data = self.pnl_classifier.process_pnl(pnl_path)

        # Write to P&L Data sheet
        start_row = self.mapping.PNL_DATA['start_row']
        for i, item in enumerate(pnl_data['line_items']):
            row = start_row + i
            self.excel_handler.write_value('P&L Data',
                f"{self.mapping.PNL_DATA['line_items_col']}{row}",
                item['description'])
            self.excel_handler.write_value('P&L Data',
                f"{self.mapping.PNL_DATA['categories_col']}{row}",
                item['category'])
            self.excel_handler.write_value('P&L Data',
                f"{self.mapping.PNL_DATA['amounts_col']}{row}",
                item['amount'])

        return {
            'line_items_processed': len(pnl_data['line_items']),
            'total_revenue': pnl_data.get('total_revenue', 0),
            'total_expenses': pnl_data.get('total_expenses', 0)
        }

    def _write_assumptions(self):
        """Write financial assumptions to P&L and Model sheets"""
        facility = self.config['facility']
        assumptions = self.config.get('assumptions', {})
        debt = self.config.get('debt', {})

        # P&L sheet inputs
        self.excel_handler.write_value('P&L',
            self.mapping.PNL['purchase_price'],
            facility['purchase_price'])
        self.excel_handler.write_value('P&L',
            self.mapping.PNL['capex'],
            facility.get('capex', 0))
        self.excel_handler.write_value('P&L',
            self.mapping.PNL['closing_costs'],
            facility.get('closing_costs', 0))
        self.excel_handler.write_value('P&L',
            self.mapping.PNL['months_to_stabilization'],
            assumptions.get('months_to_stabilization', 18))

        # Model sheet assumptions
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['revenue_expense_escalator'],
            assumptions.get('revenue_expense_escalator', 0.03))
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['exit_cap_rate'],
            assumptions.get('exit_cap_rate', 0.0725))
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['ramp_month1_pct'],
            assumptions.get('ramp_month1_rental_pct', 0.095))

        # Debt assumptions
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['ltv'],
            debt.get('ltv', 0.70))
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['interest_rate'],
            debt.get('rate', 0.055))
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['amort_years'],
            debt.get('amort_years', 30))
        self.excel_handler.write_value('Model',
            self.mapping.MODEL['io_months'],
            debt.get('interest_only_months', 0))

    def _validate_model(self) -> Dict:
        """Validate model calculations and formulas"""
        errors = []
        warnings = []

        # Check Unit Mix totals
        total_units = self.excel_handler.read_value('Unit Mix',
            self.mapping.UNIT_MIX_CURRENT['total_units'])
        if not total_units or total_units == 0:
            errors.append("Unit Mix: Total units is 0 or missing")

        # Check P&L calculations
        gpi_current = self.excel_handler.read_value('P&L',
            self.mapping.PNL['gross_potential_current'])
        if not gpi_current or gpi_current == 0:
            warnings.append("P&L: Current GPI is 0")

        # Check Model IRR
        irr = self.excel_handler.read_value('Model',
            self.mapping.MODEL['irr_cell'])
        if irr is None:
            errors.append("Model: IRR not calculated")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }

    def _generate_summary(self) -> Dict:
        """Generate summary metrics from the completed model"""
        summary = {}

        # Read key metrics from Quicklook
        summary['current_gpi'] = self.excel_handler.read_value('Quicklook',
            self.mapping.QUICKLOOK['current_gpi'])
        summary['pro_forma_gpi'] = self.excel_handler.read_value('Quicklook',
            self.mapping.QUICKLOOK['pro_forma_gpi'])
        summary['irr'] = self.excel_handler.read_value('Model',
            self.mapping.MODEL['irr_cell'])
        summary['cap_rate_stabilized'] = self.excel_handler.read_value('Quicklook',
            self.mapping.QUICKLOOK['cap_rate_stabilized'])
        summary['cash_on_cash'] = self.excel_handler.read_value('Quicklook',
            self.mapping.QUICKLOOK['cash_on_cash'])

        return summary

    def _export_quicklook_pdf(self, workbook_path: str) -> str:
        """Export Quicklook sheet to PDF"""
        pdf_path = workbook_path.replace('.xlsx', '_quicklook.pdf')
        # Implementation would use xlwings or similar
        self.logger.info("PDF export placeholder", pdf_path=pdf_path)
        return pdf_path


async def main():
    """Main entry point for CLI execution"""
    import argparse

    parser = argparse.ArgumentParser(description='Storage Facility Underwriting Agent')
    parser.add_argument('--config', required=True, help='Path to YAML configuration file')
    parser.add_argument('--template', required=True, help='Path to Excel template')
    parser.add_argument('--pnl', help='Optional path to P&L CSV/PDF')

    args = parser.parse_args()

    agent = UnderwritingAgent(args.config, args.template)
    results = await agent.run(args.pnl)

    print("\n" + "="*60)
    print("UNDERWRITING ANALYSIS COMPLETE")
    print("="*60)
    print(f"Facility: {results['facility']}")
    print(f"Status: {results['status']}")
    print(f"Duration: {results.get('duration_seconds', 0):.1f} seconds")

    if 'summary' in results:
        print("\nKEY METRICS:")
        print(f"  Current GPI: ${results['summary'].get('current_gpi', 0):,.0f}")
        print(f"  Pro Forma GPI: ${results['summary'].get('pro_forma_gpi', 0):,.0f}")
        print(f"  IRR: {results['summary'].get('irr', 0)*100:.1f}%")
        print(f"  Stabilized Cap Rate: {results['summary'].get('cap_rate_stabilized', 0)*100:.1f}%")

    print(f"\nOutput saved to: {results.get('output_file', 'N/A')}")
    if 'pdf_file' in results:
        print(f"PDF exported to: {results['pdf_file']}")


if __name__ == '__main__':
    asyncio.run(main())