"""
Excel Handler Module
Manages reading and writing to the Excel underwriting model
Preserves all formulas while updating input cells
"""

import openpyxl
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter, column_index_from_string
from pathlib import Path
from typing import Any, Optional, Union, List
import structlog
import shutil

logger = structlog.get_logger()


class ExcelHandler:
    """Handles Excel file operations while preserving formulas"""

    def __init__(self, template_path: str):
        """
        Initialize Excel handler with template file

        Args:
            template_path: Path to the Excel template file
        """
        self.template_path = Path(template_path)
        self.logger = logger.bind(handler='excel')

        if not self.template_path.exists():
            raise FileNotFoundError(f"Template file not found: {template_path}")

        # Load the workbook
        self.logger.info("Loading Excel template", path=str(self.template_path))
        self.workbook = load_workbook(
            self.template_path,
            data_only=False,  # Keep formulas
            keep_vba=True,    # Preserve any VBA macros
            keep_links=True   # Preserve external links
        )
        self.logger.info("Template loaded successfully",
                        sheets=self.workbook.sheetnames)

    def write_value(self, sheet_name: str, cell_ref: str, value: Any):
        """
        Write a value to a specific cell

        Args:
            sheet_name: Name of the worksheet
            cell_ref: Cell reference (e.g., 'B5')
            value: Value to write
        """
        try:
            if sheet_name not in self.workbook.sheetnames:
                self.logger.error("Sheet not found", sheet=sheet_name)
                raise ValueError(f"Sheet '{sheet_name}' not found in workbook")

            sheet = self.workbook[sheet_name]
            sheet[cell_ref] = value

            self.logger.debug("Value written", sheet=sheet_name, cell=cell_ref, value=value)

        except Exception as e:
            self.logger.error("Failed to write value",
                            sheet=sheet_name, cell=cell_ref, error=str(e))
            raise

    def write_range(self, sheet_name: str, start_cell: str,
                   values: Union[List[List], List]):
        """
        Write values to a range of cells

        Args:
            sheet_name: Name of the worksheet
            start_cell: Starting cell reference
            values: 2D list of values or 1D list for single row/column
        """
        try:
            sheet = self.workbook[sheet_name]

            # Parse start cell
            col_letters = ''.join(filter(str.isalpha, start_cell))
            row_num = int(''.join(filter(str.isdigit, start_cell)))
            col_num = column_index_from_string(col_letters)

            # Handle 1D list
            if values and not isinstance(values[0], list):
                values = [[v] for v in values]  # Convert to column

            # Write values
            for i, row_values in enumerate(values):
                for j, value in enumerate(row_values):
                    cell_col = get_column_letter(col_num + j)
                    cell_row = row_num + i
                    sheet[f"{cell_col}{cell_row}"] = value

            self.logger.debug("Range written",
                            sheet=sheet_name, start=start_cell, size=len(values))

        except Exception as e:
            self.logger.error("Failed to write range",
                            sheet=sheet_name, start=start_cell, error=str(e))
            raise

    def read_value(self, sheet_name: str, cell_ref: str) -> Any:
        """
        Read a value from a specific cell

        Args:
            sheet_name: Name of the worksheet
            cell_ref: Cell reference

        Returns:
            Cell value
        """
        try:
            sheet = self.workbook[sheet_name]
            cell = sheet[cell_ref]

            # If cell has a formula, we need to get the calculated value
            # This requires either using data_only=True or external calculation
            return cell.value

        except Exception as e:
            self.logger.error("Failed to read value",
                            sheet=sheet_name, cell=cell_ref, error=str(e))
            return None

    def read_range(self, sheet_name: str, range_ref: str) -> List[List]:
        """
        Read values from a range of cells

        Args:
            sheet_name: Name of the worksheet
            range_ref: Range reference (e.g., 'A1:C10')

        Returns:
            2D list of values
        """
        try:
            sheet = self.workbook[sheet_name]
            cells = sheet[range_ref]

            # Convert to 2D list
            values = []
            for row in cells:
                row_values = []
                for cell in row:
                    row_values.append(cell.value)
                values.append(row_values)

            return values

        except Exception as e:
            self.logger.error("Failed to read range",
                            sheet=sheet_name, range=range_ref, error=str(e))
            return []

    def clear_range(self, sheet_name: str, range_ref: str):
        """
        Clear values in a range while preserving formulas

        Args:
            sheet_name: Name of the worksheet
            range_ref: Range reference to clear
        """
        try:
            sheet = self.workbook[sheet_name]
            cells = sheet[range_ref]

            for row in cells:
                for cell in row:
                    # Only clear if not a formula
                    if not (isinstance(cell.value, str) and
                           cell.value.startswith('=')):
                        cell.value = None

            self.logger.debug("Range cleared", sheet=sheet_name, range=range_ref)

        except Exception as e:
            self.logger.error("Failed to clear range",
                            sheet=sheet_name, range=range_ref, error=str(e))
            raise

    def copy_sheet_values(self, source_sheet: str, target_sheet: str,
                         source_range: str, target_start: str):
        """
        Copy values from one sheet to another

        Args:
            source_sheet: Source worksheet name
            target_sheet: Target worksheet name
            source_range: Source range reference
            target_start: Target starting cell
        """
        try:
            values = self.read_range(source_sheet, source_range)
            self.write_range(target_sheet, target_start, values)

            self.logger.debug("Values copied between sheets",
                            from_sheet=source_sheet, to_sheet=target_sheet)

        except Exception as e:
            self.logger.error("Failed to copy between sheets", error=str(e))
            raise

    def save(self, output_path: Optional[str] = None):
        """
        Save the workbook

        Args:
            output_path: Path to save the workbook (if None, overwrites template)
        """
        try:
            save_path = Path(output_path) if output_path else self.template_path

            # Create backup if overwriting
            if save_path == self.template_path:
                backup_path = save_path.with_suffix('.backup.xlsx')
                shutil.copy2(save_path, backup_path)
                self.logger.info("Backup created", backup=str(backup_path))

            self.workbook.save(save_path)
            self.logger.info("Workbook saved", path=str(save_path))

        except Exception as e:
            self.logger.error("Failed to save workbook", error=str(e))
            raise

    def calculate_formulas(self):
        """
        Force recalculation of formulas
        Note: This requires external tools or opening in Excel
        """
        # Set calculation mode flag
        self.workbook.calculation.calcMode = 'automatic'
        self.logger.info("Formula calculation mode set to automatic")

    def validate_cell_reference(self, cell_ref: str) -> bool:
        """
        Validate that a cell reference is valid

        Args:
            cell_ref: Cell reference to validate

        Returns:
            True if valid, False otherwise
        """
        try:
            # Extract column and row
            col_letters = ''.join(filter(str.isalpha, cell_ref))
            row_num = ''.join(filter(str.isdigit, cell_ref))

            if not col_letters or not row_num:
                return False

            # Check if valid column
            column_index_from_string(col_letters)

            # Check if valid row
            row_int = int(row_num)
            if row_int < 1 or row_int > 1048576:  # Excel row limits
                return False

            return True

        except:
            return False

    def get_sheet_names(self) -> List[str]:
        """Get list of all sheet names in the workbook"""
        return self.workbook.sheetnames

    def sheet_exists(self, sheet_name: str) -> bool:
        """Check if a sheet exists in the workbook"""
        return sheet_name in self.workbook.sheetnames

    def get_used_range(self, sheet_name: str) -> str:
        """
        Get the used range of a worksheet

        Args:
            sheet_name: Name of the worksheet

        Returns:
            Range string (e.g., 'A1:Z100')
        """
        try:
            sheet = self.workbook[sheet_name]
            min_row = sheet.min_row
            max_row = sheet.max_row
            min_col = get_column_letter(sheet.min_column)
            max_col = get_column_letter(sheet.max_column)

            return f"{min_col}{min_row}:{max_col}{max_row}"

        except Exception as e:
            self.logger.error("Failed to get used range",
                            sheet=sheet_name, error=str(e))
            return "A1:A1"

    def protect_sheet(self, sheet_name: str, password: Optional[str] = None):
        """
        Protect a worksheet from editing

        Args:
            sheet_name: Name of the worksheet
            password: Optional password for protection
        """
        try:
            sheet = self.workbook[sheet_name]
            sheet.protection.sheet = True
            if password:
                sheet.protection.password = password

            self.logger.info("Sheet protected", sheet=sheet_name)

        except Exception as e:
            self.logger.error("Failed to protect sheet",
                            sheet=sheet_name, error=str(e))
            raise

    def unprotect_sheet(self, sheet_name: str):
        """
        Remove protection from a worksheet

        Args:
            sheet_name: Name of the worksheet
        """
        try:
            sheet = self.workbook[sheet_name]
            sheet.protection.sheet = False
            sheet.protection.password = None

            self.logger.info("Sheet unprotected", sheet=sheet_name)

        except Exception as e:
            self.logger.error("Failed to unprotect sheet",
                            sheet=sheet_name, error=str(e))
            raise

    def close(self):
        """Close the workbook"""
        if self.workbook:
            self.workbook.close()
            self.logger.info("Workbook closed")