import os 
import re
import json
import subprocess
import sys
import traceback
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
import hashlib
import tempfile
import uuid
import time
import math
import random
import string
import shutil
import zipfile
import tarfile
import gzip
import bz2
import lzma
import zlib
import base64
import binascii
import hex
import csv
import statistics
from io import StringIO
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple, Union, Callable, TypeVar, Generic, Optional, List, Dict, Any, Tuple, Union, Callable, TypeVar, Generic
from pathlib import Path

from agents import function_tool
from dotenv import load_dotenv

load_dotenv()

BASE_OUTPUT_DIR = os.environ.get("AGENT_OUTPUT_DIR", "./agent_outputs")

os.makedirs(BASE_OUTPUT_DIR, exist_ok=True)


# Safe modules for code execution
SAFE_BUILTINS = {
    'abs': abs, 'all': all, 'any': any, 'bin': bin, 'bool': bool,
    'chr': chr, 'dict': dict, 'divmod': divmod, 'enumerate': enumerate,
    'filter': filter, 'float': float, 'format': format, 'frozenset': frozenset,
    'hex': hex, 'int': int, 'isinstance': isinstance, 'len': len, 'list': list,
    'map': map, 'max': max, 'min': min, 'oct': oct, 'ord': ord, 'pow': pow,
    'print': print, 'range': range, 'repr': repr, 'reversed': reversed,
    'round': round, 'set': set, 'slice': slice, 'sorted': sorted, 'str': str,
    'sum': sum, 'tuple': tuple, 'type': type, 'zip': zip,
    'True': True, 'False': False, 'None': None,
}

# Blocked patterns for code execution
BLOCKED_CODE_PATTERNS = [
    r'\bimport\s+os\b', r'\bimport\s+sys\b', r'\bimport\s+subprocess\b',
    r'\bimport\s+shutil\b', r'\b__import__\b', r'\beval\s*\(',
    r'\bexec\s*\(', r'\bopen\s*\(', r'\bfile\s*\(', r'\bos\.',
    r'\bsys\.', r'\bsubprocess\.', r'\.system\s*\(', r'\.popen\s*\(',
    r'\bglobals\s*\(', r'\blocals\s*\(', r'\bgetattr\s*\(',
    r'\bsetattr\s*\(', r'\bdelattr\s*\(', r'\bcompile\s*\(',
]

@function_tool
def execute_python_code(
    code: str,
    timeout_seconds: int = 5,
    return_type: str = "auto"
) -> str:
    """
    Safely execute Python code for calculations and data processing.
    
    ALLOWED:
    - Math operations (arithmetic, math module, statistics)
    - String manipulation
    - List/dict operations
    - Date/time calculations
    - JSON processing
    
    BLOCKED:
    - File operations (open, read, write)
    - System commands (os, subprocess)
    - Network operations
    - Dynamic code execution (eval, exec inside code)
    
    Args:
        code: Python code to execute. Can be expression or statements.
              For statements, assign result to 'result' variable.
        timeout_seconds: Max execution time (1-30 seconds)
        return_type: "auto", "string", "json", "number"
    
    Returns:
        JSON string with: success, output, error, execution_time_ms
    
    Examples:
        execute_python_code("2 + 3 * 4")  # Returns 14
        execute_python_code("math.sqrt(16) + math.pi")  # Returns 7.14...
        execute_python_code("statistics.mean([10, 20, 30])")  # Returns 20.0
        execute_python_code("result = sum(range(1, 101))")  # Returns 5050
    """
    start_time = time.time()
    
    # Validate timeout
    timeout_seconds = max(1, min(timeout_seconds, 30))
    
    # Security check
    code_lower = code.lower()
    for pattern in BLOCKED_CODE_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            return json.dumps({
                "success": False,
                "output": None,
                "error": f"Blocked pattern detected: Code contains restricted operations",
                "execution_time_ms": 0
            })
    
    # Additional safety checks
    dangerous_strings = ['rm ', 'sudo', 'chmod', 'chown', '/etc/', '/bin/', 
                         'password', 'secret', 'token', 'api_key']
    for dangerous in dangerous_strings:
        if dangerous in code_lower:
            return json.dumps({
                "success": False,
                "output": None,
                "error": f"Security check failed: Suspicious content detected",
                "execution_time_ms": 0
            })
    
    # Prepare safe execution environment
    import math as math_module
    import statistics as stats_module
    import json as json_module
    import re as re_module
    from datetime import datetime as dt, timedelta as td, date as d
    from decimal import Decimal
    from collections import Counter, defaultdict, OrderedDict
    from functools import reduce
    
    safe_globals = {
        '__builtins__': SAFE_BUILTINS,
        'math': math_module,
        'statistics': stats_module,
        'json': json_module,
        're': re_module,
        'datetime': dt,
        'timedelta': td,
        'date': d,
        'Decimal': Decimal,
        'Counter': Counter,
        'defaultdict': defaultdict,
        'OrderedDict': OrderedDict,
        'reduce': reduce,
    }
    
    try:
        # Try as expression first
        try:
            result = eval(code, safe_globals, {})
        except SyntaxError:
            # Try as statements
            local_vars = {}
            exec(code, safe_globals, local_vars)
            result = local_vars.get('result', local_vars.get('output', 
                     local_vars.get('answer', str(local_vars) if local_vars else None)))
        
        execution_time = (time.time() - start_time) * 1000
        
        # Format output based on return_type
        if return_type == "json" and isinstance(result, (dict, list)):
            output = json.dumps(result, default=str)
        elif return_type == "number" and isinstance(result, (int, float)):
            output = result
        else:
            output = str(result) if result is not None else "None"
        
        return json.dumps({
            "success": True,
            "output": output,
            "error": None,
            "execution_time_ms": round(execution_time, 2),
            "result_type": type(result).__name__
        })
        
    except Exception as e:
        execution_time = (time.time() - start_time) * 1000
        return json.dumps({
            "success": False,
            "output": None,
            "error": f"{type(e).__name__}: {str(e)}",
            "execution_time_ms": round(execution_time, 2)
        })


@function_tool
def calculate(expression: str) -> str:
    """
    Quick calculator for mathematical expressions.
    
    Supports: +, -, *, /, //, %, **, sqrt, sin, cos, tan, log, exp, abs, 
              round, floor, ceil, pi, e
    
    Args:
        expression: Math expression like "2 + 3 * 4" or "sqrt(16) + pi"
    
    Returns:
        Calculation result or error message
    
    Examples:
        calculate("2 + 3 * 4")  # 14
        calculate("sqrt(16)")  # 4.0
        calculate("sin(pi/2)")  # 1.0
        calculate("log(100, 10)")  # 2.0
        calculate("2 ** 10")  # 1024
    """
    # Add math functions to expression
    expression = expression.replace('sqrt', 'math.sqrt')
    expression = expression.replace('sin', 'math.sin')
    expression = expression.replace('cos', 'math.cos')
    expression = expression.replace('tan', 'math.tan')
    expression = expression.replace('log', 'math.log')
    expression = expression.replace('exp', 'math.exp')
    expression = expression.replace('floor', 'math.floor')
    expression = expression.replace('ceil', 'math.ceil')
    expression = expression.replace('pi', 'math.pi')
    expression = expression.replace(' e ', ' math.e ')
    
    # Fix double math.math
    expression = expression.replace('math.math.', 'math.')
    
    try:
        result = eval(expression, {"__builtins__": {}, "math": math, "abs": abs, "round": round})
        return json.dumps({
            "success": True,
            "expression": expression,
            "result": result
        })
    except Exception as e:
        return json.dumps({
            "success": False,
            "expression": expression,
            "error": str(e)
        })


@function_tool  
def calculate_statistics(
    numbers: List[float],
    operations: List[str] = None
) -> str:
    """
    Calculate statistical measures for a list of numbers.
    
    Args:
        numbers: List of numeric values
        operations: List of operations to perform. 
                   Options: mean, median, mode, stdev, variance, min, max, sum, count, range
                   Default: all
    
    Returns:
        JSON with requested statistics
    
    Examples:
        calculate_statistics([10, 20, 30, 40, 50])
        calculate_statistics([1, 2, 2, 3, 4], ["mean", "mode"])
    """
    if not numbers:
        return json.dumps({"error": "No numbers provided"})
    
    if operations is None:
        operations = ["mean", "median", "mode", "stdev", "variance", "min", "max", "sum", "count", "range"]
    
    results = {"input_count": len(numbers)}
    
    try:
        if "mean" in operations:
            results["mean"] = statistics.mean(numbers)
        
        if "median" in operations:
            results["median"] = statistics.median(numbers)
        
        if "mode" in operations:
            try:
                results["mode"] = statistics.mode(numbers)
            except statistics.StatisticsError:
                results["mode"] = "No unique mode"
        
        if "stdev" in operations and len(numbers) > 1:
            results["stdev"] = statistics.stdev(numbers)
        
        if "variance" in operations and len(numbers) > 1:
            results["variance"] = statistics.variance(numbers)
        
        if "min" in operations:
            results["min"] = min(numbers)
        
        if "max" in operations:
            results["max"] = max(numbers)
        
        if "sum" in operations:
            results["sum"] = sum(numbers)
        
        if "count" in operations:
            results["count"] = len(numbers)
        
        if "range" in operations:
            results["range"] = max(numbers) - min(numbers)
        
        return json.dumps({"success": True, "statistics": results})
        
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def _generate_filename(prefix: str, extension: str, custom_name: str = None) -> str:
    """Generate a unique filename"""
    if custom_name:
        # Sanitize custom name
        safe_name = re.sub(r'[^\w\-_.]', '_', custom_name)
        if not safe_name.endswith(f'.{extension}'):
            safe_name = f"{safe_name}.{extension}"
        return safe_name
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:6]
    return f"{prefix}_{timestamp}_{unique_id}.{extension}"


def _ensure_output_dir(subdir: str = None) -> Path:
    """Ensure output directory exists and return path"""
    output_dir = Path(BASE_OUTPUT_DIR)
    if subdir:
        output_dir = output_dir / subdir
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


@function_tool(strict_mode=False)
def save_to_csv(
    data: List[Dict[str, Any]],
    filename: str = None,
    include_headers: bool = True,
    delimiter: str = ","
) -> str:
    """
    Save data to a CSV file.
    
    Args:
        data: List of dictionaries to save. Each dict is a row.
        filename: Optional custom filename (auto-generated if not provided)
        include_headers: Whether to include column headers (default: True)
        delimiter: CSV delimiter (default: comma)
    
    Returns:
        JSON with file path, record count, and preview
    
    Example:
        save_to_csv([
            {"name": "Product A", "qty": 100, "price": 9.99},
            {"name": "Product B", "qty": 50, "price": 19.99}
        ], filename="inventory_report")
    """
    if not data:
        return json.dumps({
            "success": False,
            "error": "No data provided"
        })
    
    try:
        output_dir = _ensure_output_dir("csv")
        file_name = _generate_filename("data", "csv", filename)
        file_path = output_dir / file_name
        
        # Get all unique keys from all records
        all_keys = []
        for record in data:
            for key in record.keys():
                if key not in all_keys:
                    all_keys.append(key)
        
        # Write CSV
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=all_keys, delimiter=delimiter, extrasaction='ignore')
            
            if include_headers:
                writer.writeheader()
            
            for record in data:
                writer.writerow(record)
        
        # Generate preview (first 5 rows)
        preview_lines = []
        if include_headers:
            preview_lines.append(delimiter.join(all_keys))
        for record in data[:5]:
            preview_lines.append(delimiter.join(str(record.get(k, '')) for k in all_keys))
        
        file_size = os.path.getsize(file_path)
        
        return json.dumps({
            "success": True,
            "file_path": str(file_path),
            "filename": file_name,
            "record_count": len(data),
            "column_count": len(all_keys),
            "columns": all_keys,
            "file_size_bytes": file_size,
            "preview": "\n".join(preview_lines)
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool(strict_mode=False)
def save_to_json(
    data: Union[Dict[str, Any], List[Any]],
    filename: str = None,
    pretty_print: bool = True,
    indent: int = 2
) -> str:
    """
    Save data to a JSON file.
    
    Args:
        data: Dictionary or list to save
        filename: Optional custom filename
        pretty_print: Whether to format JSON nicely (default: True)
        indent: Indentation level for pretty print (default: 2)
    
    Returns:
        JSON with file path and preview
    
    Example:
        save_to_json({
            "report": "Inventory Summary",
            "total_products": 150,
            "total_value": 25000.00
        }, filename="summary")
    """
    if data is None:
        return json.dumps({
            "success": False,
            "error": "No data provided"
        })
    
    try:
        output_dir = _ensure_output_dir("json")
        file_name = _generate_filename("data", "json", filename)
        file_path = output_dir / file_name
        
        # Write JSON
        with open(file_path, 'w', encoding='utf-8') as f:
            if pretty_print:
                json.dump(data, f, indent=indent, default=str, ensure_ascii=False)
            else:
                json.dump(data, f, default=str, ensure_ascii=False)
        
        # Generate preview
        json_str = json.dumps(data, indent=indent if pretty_print else None, default=str)
        preview = json_str[:500] + "..." if len(json_str) > 500 else json_str
        
        file_size = os.path.getsize(file_path)
        record_count = len(data) if isinstance(data, list) else 1
        
        return json.dumps({
            "success": True,
            "file_path": str(file_path),
            "filename": file_name,
            "record_count": record_count,
            "file_size_bytes": file_size,
            "preview": preview
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def save_to_markdown(
    content: str,
    filename: str = None,
    title: str = None,
    add_timestamp: bool = True,
    add_toc: bool = False
) -> str:
    """
    Save content to a Markdown file.
    
    Args:
        content: Markdown content to save
        filename: Optional custom filename
        title: Optional title to add at the top
        add_timestamp: Add generation timestamp (default: True)
        add_toc: Add table of contents based on headers (default: False)
    
    Returns:
        JSON with file path and preview
    
    Example:
        save_to_markdown(
            "## Summary\\n\\nTotal products: 150\\n\\n## Details\\n\\n...",
            filename="inventory_report",
            title="Inventory Report"
        )
    """
    if not content:
        return json.dumps({
            "success": False,
            "error": "No content provided"
        })
    
    try:
        output_dir = _ensure_output_dir("markdown")
        file_name = _generate_filename("document", "md", filename)
        file_path = output_dir / file_name
        
        # Build document
        doc_parts = []
        
        # Add title
        if title:
            doc_parts.append(f"# {title}\n")
        
        # Add timestamp
        if add_timestamp:
            doc_parts.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
        
        # Add table of contents
        if add_toc:
            headers = re.findall(r'^(#{1,6})\s+(.+)$', content, re.MULTILINE)
            if headers:
                toc = ["## Table of Contents\n"]
                for level, header_text in headers:
                    indent = "  " * (len(level) - 1)
                    anchor = header_text.lower().replace(' ', '-').replace('.', '')
                    toc.append(f"{indent}- [{header_text}](#{anchor})")
                doc_parts.append("\n".join(toc) + "\n")
        
        # Add separator if we added anything
        if doc_parts:
            doc_parts.append("---\n")
        
        # Add main content
        doc_parts.append(content)
        
        final_content = "\n".join(doc_parts)
        
        # Write file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(final_content)
        
        file_size = os.path.getsize(file_path)
        preview = final_content[:500] + "..." if len(final_content) > 500 else final_content
        
        return json.dumps({
            "success": True,
            "file_path": str(file_path),
            "filename": file_name,
            "file_size_bytes": file_size,
            "line_count": final_content.count('\n') + 1,
            "preview": preview
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def save_to_txt(
    content: str,
    filename: str = None,
    append: bool = False
) -> str:
    """
    Save content to a plain text file.
    
    Args:
        content: Text content to save
        filename: Optional custom filename
        append: Append to existing file instead of overwriting (default: False)
    
    Returns:
        JSON with file path and info
    
    Example:
        save_to_txt("Log entry: Processing completed", filename="agent_log", append=True)
    """
    if not content:
        return json.dumps({
            "success": False,
            "error": "No content provided"
        })
    
    try:
        output_dir = _ensure_output_dir("txt")
        file_name = _generate_filename("text", "txt", filename)
        file_path = output_dir / file_name
        
        mode = 'a' if append else 'w'
        with open(file_path, mode, encoding='utf-8') as f:
            if append:
                f.write(f"\n--- {datetime.now().isoformat()} ---\n")
            f.write(content)
        
        file_size = os.path.getsize(file_path)
        
        return json.dumps({
            "success": True,
            "file_path": str(file_path),
            "filename": file_name,
            "file_size_bytes": file_size,
            "mode": "appended" if append else "created",
            "preview": content[:300] + "..." if len(content) > 300 else content
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def save_to_html(
    content: str,
    filename: str = None,
    title: str = "Report",
    include_styles: bool = True
) -> str:
    """
    Save content to an HTML file with optional styling.
    
    Args:
        content: HTML body content (can include markdown-style formatting)
        filename: Optional custom filename
        title: Page title
        include_styles: Add basic CSS styling (default: True)
    
    Returns:
        JSON with file path and info
    
    Example:
        save_to_html(
            "<h2>Summary</h2><p>Total: 150 products</p>",
            title="Inventory Report"
        )
    """
    if not content:
        return json.dumps({
            "success": False,
            "error": "No content provided"
        })
    
    try:
        output_dir = _ensure_output_dir("html")
        file_name = _generate_filename("page", "html", filename)
        file_path = output_dir / file_name
        
        # Basic responsive CSS
        styles = """
        <style>
            * { box-sizing: border-box; }
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                line-height: 1.6;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background: #f5f5f5;
            }
            .container {
                background: white;
                padding: 30px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            h1, h2, h3 { color: #333; }
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
            }
            th, td {
                padding: 12px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }
            th { background: #f8f9fa; font-weight: 600; }
            tr:hover { background: #f5f5f5; }
            .timestamp { color: #666; font-size: 0.9em; }
            code { background: #f4f4f4; padding: 2px 6px; border-radius: 4px; }
            pre { background: #f4f4f4; padding: 15px; border-radius: 4px; overflow-x: auto; }
        </style>
        """ if include_styles else ""
        
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {styles}
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <p class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <hr>
        {content}
    </div>
</body>
</html>"""
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        file_size = os.path.getsize(file_path)
        
        return json.dumps({
            "success": True,
            "file_path": str(file_path),
            "filename": file_name,
            "file_size_bytes": file_size,
            "title": title
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool(strict_mode=False)
def format_as_table(
    data: List[Dict[str, Any]],
    columns: List[str] = None,
    max_col_width: int = 40,
    max_rows: int = 50
) -> str:
    """
    Format data as a readable ASCII table.
    
    Args:
        data: List of dictionaries to format
        columns: Specific columns to include (None = all)
        max_col_width: Maximum column width (default: 40)
        max_rows: Maximum rows to display (default: 50)
    
    Returns:
        Formatted ASCII table string
    
    Example:
        format_as_table([
            {"name": "Hammer", "qty": 100, "price": 9.99},
            {"name": "Nails", "qty": 500, "price": 2.99}
        ])
    """
    if not data:
        return "No data to display"
    
    # Determine columns
    if columns is None:
        columns = list(data[0].keys())
    
    # Limit rows
    display_data = data[:max_rows]
    truncated = len(data) > max_rows
    
    # Calculate column widths
    widths = {}
    for col in columns:
        col_width = len(str(col))
        for row in display_data:
            val = str(row.get(col, ""))
            col_width = max(col_width, min(len(val), max_col_width))
        widths[col] = col_width
    
    # Build table
    lines = []
    
    # Header
    header = " | ".join(str(col).ljust(widths[col])[:widths[col]] for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    
    lines.append(header)
    lines.append(separator)
    
    # Rows
    for row in display_data:
        row_str = " | ".join(
            str(row.get(col, ""))[:widths[col]].ljust(widths[col]) 
            for col in columns
        )
        lines.append(row_str)
    
    if truncated:
        lines.append(f"\n... and {len(data) - max_rows} more rows")
    
    lines.append(f"\nTotal: {len(data)} records")
    
    return "\n".join(lines)


@function_tool(strict_mode=False)
def format_as_markdown_table(
    data: List[Dict[str, Any]],
    columns: List[str] = None,
    alignment: str = "left"
) -> str:
    """
    Format data as a Markdown table.
    
    Args:
        data: List of dictionaries to format
        columns: Specific columns to include (None = all)
        alignment: Column alignment - "left", "center", "right"
    
    Returns:
        Markdown table string
    
    Example:
        format_as_markdown_table([
            {"Product": "Hammer", "Qty": 100},
            {"Product": "Nails", "Qty": 500}
        ])
    """
    if not data:
        return "No data to display"
    
    if columns is None:
        columns = list(data[0].keys())
    
    # Header row
    header = "| " + " | ".join(columns) + " |"
    
    # Alignment row
    align_map = {"left": ":---", "center": ":---:", "right": "---:"}
    align_str = align_map.get(alignment, ":---")
    align_row = "| " + " | ".join([align_str] * len(columns)) + " |"
    
    # Data rows
    rows = []
    for record in data:
        row = "| " + " | ".join(str(record.get(col, "")) for col in columns) + " |"
        rows.append(row)
    
    return "\n".join([header, align_row] + rows)


@function_tool(strict_mode=False)
def convert_to_html_table(
    data: List[Dict[str, Any]],
    columns: List[str] = None,
    table_class: str = "data-table"
) -> str:
    """
    Convert data to an HTML table.
    
    Args:
        data: List of dictionaries to convert
        columns: Specific columns to include
        table_class: CSS class for the table
    
    Returns:
        HTML table string
    """
    if not data:
        return "<p>No data to display</p>"
    
    if columns is None:
        columns = list(data[0].keys())
    
    # Build HTML
    html_parts = [f'<table class="{table_class}">']
    
    # Header
    html_parts.append("<thead><tr>")
    for col in columns:
        html_parts.append(f"<th>{col}</th>")
    html_parts.append("</tr></thead>")
    
    # Body
    html_parts.append("<tbody>")
    for record in data:
        html_parts.append("<tr>")
        for col in columns:
            value = record.get(col, "")
            html_parts.append(f"<td>{value}</td>")
        html_parts.append("</tr>")
    html_parts.append("</tbody>")
    
    html_parts.append("</table>")
    
    return "\n".join(html_parts)



@function_tool
def get_current_datetime(format_string: str = None) -> str:
    """
    Get current date and time information.
    
    Args:
        format_string: Optional custom format (e.g., "%Y-%m-%d")
    
    Returns:
        JSON with various datetime representations
    """
    now = datetime.now()
    
    result = {
        "iso": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
        "day_of_week": now.strftime("%A"),
        "week_number": now.isocalendar()[1],
        "day_of_year": now.timetuple().tm_yday,
        "timestamp": now.timestamp()
    }
    
    if format_string:
        try:
            result["custom_format"] = now.strftime(format_string)
        except:
            result["custom_format_error"] = "Invalid format string"
    
    return json.dumps(result)


@function_tool
def calculate_date(
    base_date: str = None,
    days: int = 0,
    weeks: int = 0,
    months: int = 0,
    operation: str = "add"
) -> str:
    """
    Calculate a date based on offset from a base date.
    
    Args:
        base_date: Starting date (YYYY-MM-DD format). Default: today
        days: Number of days to add/subtract
        weeks: Number of weeks to add/subtract
        months: Number of months to add/subtract (approximate)
        operation: "add" or "subtract"
    
    Returns:
        JSON with calculated date
    
    Example:
        calculate_date(days=7)  # 7 days from now
        calculate_date("2024-01-15", months=3)  # 3 months after Jan 15
    """
    try:
        if base_date:
            base = datetime.strptime(base_date, "%Y-%m-%d")
        else:
            base = datetime.now()
        
        total_days = days + (weeks * 7) + (months * 30)  # Approximate months
        
        if operation == "subtract":
            total_days = -total_days
        
        result_date = base + timedelta(days=total_days)
        
        return json.dumps({
            "success": True,
            "base_date": base.strftime("%Y-%m-%d"),
            "result_date": result_date.strftime("%Y-%m-%d"),
            "result_datetime": result_date.isoformat(),
            "day_of_week": result_date.strftime("%A"),
            "days_offset": total_days
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def date_difference(
    date_1: str,
    date_2: str = None
) -> str:
    """
    Calculate the difference between two dates.
    
    Args:
        date_1: First date (YYYY-MM-DD)
        date_2: Second date (YYYY-MM-DD). Default: today
    
    Returns:
        JSON with difference in various units
    """
    try:
        d1 = datetime.strptime(date_1, "%Y-%m-%d")
        d2 = datetime.strptime(date_2, "%Y-%m-%d") if date_2 else datetime.now()
        
        delta = d2 - d1
        
        return json.dumps({
            "success": True,
            "date_1": date_1,
            "date_2": date_2 or datetime.now().strftime("%Y-%m-%d"),
            "difference": {
                "days": delta.days,
                "weeks": round(delta.days / 7, 2),
                "months": round(delta.days / 30, 2),
                "years": round(delta.days / 365, 2)
            },
            "is_past": delta.days > 0,
            "is_future": delta.days < 0
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def list_saved_files(
    file_type: str = None,
    search_pattern: str = None
) -> str:
    """
    List files saved by the agent.
    
    Args:
        file_type: Filter by type (csv, json, md, txt, html)
        search_pattern: Filter by filename pattern
    
    Returns:
        JSON with list of files
    """
    try:
        output_dir = Path(BASE_OUTPUT_DIR)
        files = []
        
        # Determine directories to search
        if file_type:
            subdirs = [output_dir / file_type]
        else:
            subdirs = [d for d in output_dir.iterdir() if d.is_dir()]
        
        for subdir in subdirs:
            if not subdir.exists():
                continue
            
            for file_path in subdir.iterdir():
                if file_path.is_file():
                    if search_pattern and search_pattern.lower() not in file_path.name.lower():
                        continue
                    
                    files.append({
                        "filename": file_path.name,
                        "path": str(file_path),
                        "type": file_path.suffix[1:],
                        "size_bytes": file_path.stat().st_size,
                        "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                    })
        
        # Sort by modified time (newest first)
        files.sort(key=lambda x: x["modified"], reverse=True)
        
        return json.dumps({
            "success": True,
            "file_count": len(files),
            "files": files[:50]  # Limit to 50
        })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@function_tool
def read_saved_file(file_path: str) -> str:
    """
    Read content of a previously saved file.
    
    Args:
        file_path: Path to the file (from list_saved_files)
    
    Returns:
        File content or error
    """
    try:
        path = Path(file_path)
        
        # Security check - must be in output directory
        if not str(path.resolve()).startswith(str(Path(BASE_OUTPUT_DIR).resolve())):
            return json.dumps({
                "success": False,
                "error": "Access denied: File outside allowed directory"
            })
        
        if not path.exists():
            return json.dumps({
                "success": False,
                "error": "File not found"
            })
        
        # Read based on extension
        ext = path.suffix.lower()
        
        if ext == '.json':
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return json.dumps({
                "success": True,
                "filename": path.name,
                "content_type": "json",
                "content": data
            })
        else:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            return json.dumps({
                "success": True,
                "filename": path.name,
                "content_type": ext[1:],
                "content": content[:10000],  # Limit content size
                "truncated": len(content) > 10000
            })
        
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })