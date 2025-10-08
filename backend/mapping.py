"""
Excel cell mapping for Storage Facility Underwriting Model
All cell references centralized here for maintainability
"""

class CellMapping:
    """Central mapping of all Excel cell addresses for the underwriting model"""

    # Quicklook Dashboard
    QUICKLOOK = {
        'facility_name': 'C5',
        'deal_source': 'C7',
        'address': 'C8',
        'city_zip': 'C9',
        'units': 'C13',
        'sq_ft': 'C14',
        'occupancy': 'C15',
        'current_gpi': 'C16',
        'pro_forma_gpi': 'C17',
        'purchase_price': 'C20',
        'price_per_ft': 'C21',
        'cap_rate_in_place': 'C22',
        'cap_rate_stabilized': 'C23',
        'cash_on_cash': 'C24',
        'irr': 'C25',
        'exit_value': 'C26'
    }

    # Unit Mix - Current (rows 7-37)
    UNIT_MIX_CURRENT = {
        'width_range': 'B7:B37',
        'length_range': 'D7:D37',
        'type_range': 'E7:E37',  # cc/nc
        'sqft_range': 'F7:F37',
        'units_range': 'G7:G37',
        'occ_units_range': 'H7:H37',
        'tenant_rate_range': 'N7:N37',
        'monthly_range': 'O7:O37',
        'annual_range': 'P7:P37',
        # Totals
        'total_units': 'G38',
        'total_sqft': 'J38',
        'total_occ_pct': 'L38',
        'total_annual_gpi': 'P38'
    }

    # Unit Mix - Pro Forma (rows 42-72)
    UNIT_MIX_PRO_FORMA = {
        'width_range': 'B42:B72',
        'length_range': 'D42:D72',
        'type_range': 'E42:E72',
        'sqft_range': 'F42:F72',
        'units_range': 'G42:G72',
        'occ_units_range': 'H42:H72',
        'tenant_rate_range': 'N42:N72',  # Fed from Rate Adj
        'monthly_range': 'O42:O72',
        'annual_range': 'P42:P72',
        # Totals
        'total_units': 'G73',
        'total_sqft': 'J73',
        'total_occ_pct': 'L73',
        'total_annual_gpi': 'P73'
    }

    # Comp Rates blocks (4-column blocks for each competitor)
    COMP_RATE_BLOCKS = [
        {'name_row': 31, 'cols': 'H:K', 'start_row': 35},
        {'name_row': 31, 'cols': 'AA:AD', 'start_row': 35},
        {'name_row': 31, 'cols': 'AT:AW', 'start_row': 35},
        {'name_row': 31, 'cols': 'BM:BP', 'start_row': 35},
        {'name_row': 31, 'cols': 'CF:CI', 'start_row': 35},
        {'name_row': 31, 'cols': 'CY:DB', 'start_row': 35},
        {'name_row': 31, 'cols': 'DR:DU', 'start_row': 35},
        {'name_row': 31, 'cols': 'EK:EN', 'start_row': 35},
        {'name_row': 31, 'cols': 'EX:FA', 'start_row': 35},
        {'name_row': 31, 'cols': 'FQ:FT', 'start_row': 35}
    ]

    # Comp Rates_MR (raw data sheet)
    COMP_RATES_MR = {
        'date_col': 'B',
        'width_col': 'D',
        'x_col': 'E',  # Literal "x"
        'length_col': 'F',
        'type_col': 'G',  # cc/nc
        'label_col': 'I',  # Concatenated label
        'sqft_col': 'K',
        'rate_col': 'N',
        'per_sf_col': 'O',
        'start_row': 20
    }

    # Rate Adjustment
    RATE_ADJ = {
        'market_rates_col': 'AO',  # Market rates output
        'start_row': 10
    }

    # P&L Sheet
    PNL = {
        'gross_potential_current': 'B9',
        'gross_potential_stabilized': 'G9',
        'rental_revenue': 'B11',
        'fee_revenue': 'B15',
        'other_revenue': 'B17',
        'insurance': 'B19',
        'property_tax': 'B22',  # Critical - gets new or current tax
        'utilities': 'B25',
        'repairs_maintenance': 'B28',
        'management_fees': 'B31',
        'payroll': 'B34',
        'marketing': 'B37',
        'professional_fees': 'B40',
        'misc_expense': 'B43',
        'reserves': 'B45',
        'purchase_price': 'B51',
        'capex': 'B70',
        'closing_costs': 'B74',
        'acquisition_price': 'B77',
        'months_to_stabilization': 'J2'
    }

    # P&L Data (raw import)
    PNL_DATA = {
        'line_items_col': 'D',
        'categories_col': 'E',
        'amounts_col': 'F',
        'start_row': 20
    }

    # Tax Info Sheet
    TAX_INFO = {
        'county': 'B7',
        'owner': 'B8',
        'parcel_id': 'B9',
        'acreage': 'B10',
        'purchase_price_link': 'B13',  # Links to P&L!B51
        'assessed_ratio': 'B14',
        'assessed_value_new': 'B15',
        'tax_rate': 'B16',
        'new_tax': 'B17',
        'market_value': 'B31',
        'assessed_value': 'B32',
        'current_taxes': 'B33'
    }

    # Model Sheet
    MODEL = {
        'purchase_price': 'C6',
        'capex': 'C7',
        'revenue_expense_escalator': 'C10',
        'exit_cap_rate': 'C11',
        'sale_month': 'C12',
        'ramp_month1_pct': 'C18',
        # Debt inputs
        'ltv': 'G5',
        'interest_rate': 'G7',
        'amort_years': 'G8',
        'io_months': 'G9',
        # Timeline
        'dates_row': 21,
        'gpr_row': 25,
        'rental_rev_row': 27,
        'noi_row': 61,
        'capex_row': 63,
        'net_cf_row': 66,
        'debt_service_row': 84,
        'levered_cf_row': 90,
        'irr_cell': 'C92'
    }

    # Categories for P&L classification
    PNL_CATEGORIES = {
        'rental_revenue': ['rental income', 'rent', 'unit rental', 'storage rental'],
        'fee_revenue': ['late fees', 'admin fees', 'lock fees', 'merchandise', 'tenant insurance'],
        'other_revenue': ['other income', 'miscellaneous income', 'ancillary'],
        'insurance': ['insurance', 'property insurance', 'liability insurance'],
        'property_tax': ['property tax', 'real estate tax', 'county tax'],
        'utilities': ['utilities', 'electric', 'water', 'sewer', 'gas', 'trash'],
        'repairs_maintenance': ['repairs', 'maintenance', 'r&m', 'repair and maintenance'],
        'management_fees': ['management', 'management fee', 'property management'],
        'payroll': ['payroll', 'salaries', 'wages', 'employee', 'labor'],
        'marketing': ['marketing', 'advertising', 'promotion'],
        'professional_fees': ['professional', 'legal', 'accounting', 'consulting'],
        'miscellaneous': ['miscellaneous', 'other expense', 'other'],
        'reserves': ['reserves', 'replacement reserves', 'capital reserves']
    }