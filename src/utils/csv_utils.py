"""
CSV utility functions for the book sharing application.

This module provides helper functions for CSV data formatting, including:
- Proper escaping for special characters in book data
- Date formatting for creation timestamps  
- Boolean to text conversion for availability and category fields
- CSV structure formatting and validation
- Error handling for edge cases and data processing failures

Requirements: 2.5, 2.6, 2.7, 3.3, 3.5, 6.1, 6.2, 6.3, 6.4
"""
import csv
import io
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Configure logger for this module
logger = logging.getLogger(__name__)


def format_book_for_csv(book) -> List[str]:
    """
    Format a single book object for CSV export.
    
    Handles proper escaping, date formatting, boolean conversion, and edge cases.
    
    Args:
        book: Book model instance
        
    Returns:
        List of formatted string values for CSV row
        
    Raises:
        ValueError: If book object is None or missing required fields
        AttributeError: If book object doesn't have expected attributes
        
    Requirements: 2.5, 2.6, 2.7, 3.3, 3.5, 6.1, 6.3
    """
    if book is None:
        logger.error("Attempted to format None book object for CSV")
        raise ValueError("Book object cannot be None")
    
    try:
        # Handle required fields with error checking
        if not hasattr(book, 'title') or book.title is None:
            logger.warning(f"Book {getattr(book, 'book_id', 'unknown')} missing title")
            title = ''
        else:
            title = str(book.title)
        
        if not hasattr(book, 'author') or book.author is None:
            logger.warning(f"Book {getattr(book, 'book_id', 'unknown')} missing author")
            author = ''
        else:
            author = str(book.author)
        
        # Format category with error handling
        try:
            category = format_category(getattr(book, 'is_fiction', False))
        except Exception as e:
            logger.warning(f"Error formatting category for book {getattr(book, 'book_id', 'unknown')}: {e}")
            category = 'Unknown'
        
        # Format availability with error handling
        try:
            available = format_availability(getattr(book, 'is_available', False))
        except Exception as e:
            logger.warning(f"Error formatting availability for book {getattr(book, 'book_id', 'unknown')}: {e}")
            available = 'Unknown'
        
        # Format created date with error handling
        try:
            created_date = format_date(getattr(book, 'created_at', None))
        except Exception as e:
            logger.warning(f"Error formatting date for book {getattr(book, 'book_id', 'unknown')}: {e}")
            created_date = ''
        
        # Handle optional fields with proper error handling
        try:
            isbn = str(book.isbn) if getattr(book, 'isbn', None) else ''
        except Exception as e:
            logger.warning(f"Error formatting ISBN for book {getattr(book, 'book_id', 'unknown')}: {e}")
            isbn = ''
        
        try:
            purchase_url = str(book.purchase_url) if getattr(book, 'purchase_url', None) else ''
        except Exception as e:
            logger.warning(f"Error formatting purchase URL for book {getattr(book, 'book_id', 'unknown')}: {e}")
            purchase_url = ''
        
        # Handle numeric fields with error handling
        try:
            recommendation_rating = str(getattr(book, 'recommendation_rating', 0))
        except Exception as e:
            logger.warning(f"Error formatting recommendation rating for book {getattr(book, 'book_id', 'unknown')}: {e}")
            recommendation_rating = '0'
        
        try:
            upvote_count = str(getattr(book, 'upvote_count', 0))
        except Exception as e:
            logger.warning(f"Error formatting upvote count for book {getattr(book, 'book_id', 'unknown')}: {e}")
            upvote_count = '0'
        
        return [
            title,
            author, 
            isbn,
            category,
            recommendation_rating,
            available,
            purchase_url,
            upvote_count,
            created_date
        ]
        
    except Exception as e:
        logger.error(f"Unexpected error formatting book {getattr(book, 'book_id', 'unknown')} for CSV: {e}")
        raise ValueError(f"Failed to format book for CSV: {str(e)}")


def format_category(is_fiction: bool) -> str:
    """
    Convert boolean fiction flag to readable category text.
    
    Args:
        is_fiction: Boolean indicating if book is fiction
        
    Returns:
        'Fiction' or 'Non-Fiction' string
        
    Requirements: 2.5
    """
    return 'Fiction' if is_fiction else 'Non-Fiction'


def format_availability(is_available: bool) -> str:
    """
    Convert boolean availability flag to readable text.
    
    Args:
        is_available: Boolean indicating if book is available
        
    Returns:
        'Yes' or 'No' string
        
    Requirements: 2.6
    """
    return 'Yes' if is_available else 'No'


def format_date(date_obj: Optional[datetime]) -> str:
    """
    Format datetime object for CSV export.
    
    Args:
        date_obj: DateTime object to format, can be None
        
    Returns:
        Formatted date string in YYYY-MM-DD format, or empty string if None
        
    Requirements: 2.7
    """
    if date_obj is None:
        return ''
    return date_obj.strftime('%Y-%m-%d')


def escape_csv_field(field_value: str) -> str:
    """
    Properly escape special characters in CSV field data.
    
    Handles commas, quotes, newlines and other special characters according to CSV standards.
    
    Args:
        field_value: String value to escape
        
    Returns:
        Properly escaped string safe for CSV
        
    Raises:
        TypeError: If field_value cannot be converted to string
        
    Requirements: 3.3, 3.5, 6.3
    """
    if field_value is None:
        return ''
    
    try:
        # Convert to string if not already
        field_str = str(field_value)
    except Exception as e:
        logger.error(f"Failed to convert field value to string: {e}")
        raise TypeError(f"Cannot convert field value to string: {str(e)}")
    
    # Check if field contains special characters that need escaping
    needs_quoting = (
        ',' in field_str or 
        '"' in field_str or 
        '\n' in field_str or 
        '\r' in field_str
    )
    
    if needs_quoting:
        try:
            # Escape existing quotes by doubling them
            escaped = field_str.replace('"', '""')
            # Wrap in quotes
            return f'"{escaped}"'
        except Exception as e:
            logger.error(f"Failed to escape CSV field: {e}")
            # Return safe fallback
            return '""'
    
    return field_str


def get_csv_headers() -> List[str]:
    """
    Get the standard CSV headers for book export.
    
    Returns:
        List of column header names
        
    Requirements: 3.2
    """
    return [
        'Title', 
        'Author', 
        'ISBN', 
        'Category', 
        'Recommendation Rating',
        'Available', 
        'Purchase URL', 
        'Upvote Count', 
        'Created Date'
    ]


def generate_csv_content(books: List) -> str:
    """
    Generate complete CSV content from a list of books.
    
    Handles empty book collections by generating CSV with headers only.
    
    Args:
        books: List of Book model instances (can be empty)
        
    Returns:
        Complete CSV content as string with headers and data
        
    Raises:
        ValueError: If books parameter is None
        IOError: If CSV generation fails
        
    Requirements: 2.1-2.9, 3.1-3.5, 6.1, 6.3
    """
    if books is None:
        logger.error("Books parameter cannot be None")
        raise ValueError("Books parameter cannot be None")
    
    try:
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        
        # Write header row
        headers = get_csv_headers()
        writer.writerow(headers)
        
        # Requirement 6.1: Handle empty book collections (CSV with headers only)
        if not books:
            logger.info("Generating CSV with headers only - no books to export")
        else:
            # Write book data rows with error handling for individual books
            successful_rows = 0
            failed_rows = 0
            
            for book in books:
                try:
                    formatted_row = format_book_for_csv(book)
                    writer.writerow(formatted_row)
                    successful_rows += 1
                except Exception as book_error:
                    logger.error(f"Failed to format book {getattr(book, 'book_id', 'unknown')} for CSV: {book_error}")
                    failed_rows += 1
                    # Continue processing other books rather than failing completely
                    continue
            
            logger.info(f"CSV generation completed: {successful_rows} successful, {failed_rows} failed")
            
            if successful_rows == 0 and failed_rows > 0:
                raise ValueError("All books failed to format for CSV export")
        
        # Get CSV content and close buffer
        csv_content = output.getvalue()
        output.close()
        
        return csv_content
        
    except Exception as e:
        logger.error(f"CSV generation failed: {e}")
        raise IOError(f"Failed to generate CSV content: {str(e)}")


def generate_csv_filename(date_obj: Optional[datetime] = None) -> str:
    """
    Generate standardized CSV filename with date.
    
    Args:
        date_obj: Date to use in filename, defaults to current date
        
    Returns:
        Filename in format "my_books_YYYY-MM-DD.csv"
        
    Raises:
        ValueError: If date formatting fails
        
    Requirements: 4.1, 6.3
    """
    try:
        if date_obj is None:
            date_obj = datetime.now()
        
        date_str = date_obj.strftime('%Y-%m-%d')
        filename = f"my_books_{date_str}.csv"
        
        logger.debug(f"Generated CSV filename: {filename}")
        return filename
        
    except Exception as e:
        logger.error(f"Failed to generate CSV filename: {e}")
        # Provide fallback filename
        fallback_filename = "my_books_export.csv"
        logger.info(f"Using fallback filename: {fallback_filename}")
        return fallback_filename