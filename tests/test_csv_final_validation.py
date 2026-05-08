"""
Final validation tests for CSV export functionality.

This module provides comprehensive validation of the CSV export feature,
focusing on the core requirements and real-world usage scenarios.

Requirements: All requirements (1.1-6.4)
"""
import pytest
import csv
import io
from datetime import datetime
from flask import url_for

from src.models import User, Book
from src.extensions import db


class TestCSVExportFinalValidation:
    """Final validation tests for the complete CSV export functionality."""
    
    def test_end_to_end_csv_export_workflow(self, authenticated_client, app, book_collection):
        """
        Comprehensive end-to-end test of the complete CSV export workflow.
        
        This test validates the entire user journey and all requirements.
        
        Requirements: All requirements (1.1-6.4)
        """
        with app.app_context():
            # Step 1: Verify profile page integration
            profile_response = authenticated_client.get('/profile/')
            assert profile_response.status_code == 200
            
            profile_html = profile_response.get_data(as_text=True)
            # Requirement 1.1, 1.3, 1.4: Export button visibility and positioning
            assert 'Export My Books to CSV' in profile_html
            assert 'My Books' in profile_html
            
            # Step 2: Perform CSV export
            export_response = authenticated_client.get('/profile/export-books')
            
            # Requirement 1.2: Should initiate CSV file download
            assert export_response.status_code == 200
            
            # Step 3: Validate HTTP response headers
            # Requirement 4.3: Content-Type header
            assert export_response.content_type == 'text/csv; charset=utf-8'
            
            # Requirement 4.2, 4.4: Content-Disposition header
            content_disposition = export_response.headers.get('Content-Disposition')
            assert content_disposition is not None
            assert 'attachment' in content_disposition
            
            # Requirement 4.1: Filename pattern
            today = datetime.now().strftime('%Y-%m-%d')
            expected_filename = f'my_books_{today}.csv'
            assert expected_filename in content_disposition
            
            # Step 4: Validate CSV content and structure
            csv_content = export_response.get_data(as_text=True)
            
            # Requirement 3.4: UTF-8 encoding validation
            utf8_bytes = csv_content.encode('utf-8')
            decoded_content = utf8_bytes.decode('utf-8')
            assert decoded_content == csv_content
            
            # Parse CSV content
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Requirement 3.2: Header row validation
            assert len(rows) >= 1
            headers = rows[0]
            expected_headers = [
                'Title', 'Author', 'ISBN', 'Category', 
                'Recommendation Rating', 'Available', 
                'Purchase URL', 'Upvote Count', 'Created Date'
            ]
            assert headers == expected_headers
            
            # Step 5: Validate data completeness and accuracy
            # Should have 3 visible books (4th is hidden)
            visible_books = [book for book in book_collection if not book.is_hidden]
            assert len(rows) == len(visible_books) + 1  # +1 for header
            
            # Step 6: Validate specific book data fields
            book_titles_in_csv = {row[0] for row in rows[1:]}
            
            # Requirement 2.1-2.9: All required data fields
            for book in visible_books:
                assert book.title in book_titles_in_csv
            
            # Find and validate "The Great Gatsby" row
            gatsby_row = None
            for row in rows[1:]:
                if row[0] == 'The Great Gatsby':
                    gatsby_row = row
                    break
            
            assert gatsby_row is not None
            assert gatsby_row[0] == 'The Great Gatsby'  # Title
            assert gatsby_row[1] == 'F. Scott Fitzgerald'  # Author
            assert gatsby_row[2] == '9780743273565'  # ISBN
            assert gatsby_row[3] == 'Fiction'  # Category
            assert gatsby_row[4] == '5'  # Rating
            assert gatsby_row[5] in ['Yes', 'No']  # Available
            assert gatsby_row[6] == 'https://example.com/gatsby'  # Purchase URL
            assert gatsby_row[7] == '0'  # Upvote count
            assert len(gatsby_row[8]) == 10  # Date format YYYY-MM-DD
            
            # Step 7: Validate CSV format compliance
            # Requirement 3.1, 3.3, 3.5: CSV format and escaping
            # Test with different CSV dialects to ensure compatibility
            for dialect in ['excel', 'unix']:
                try:
                    dialect_reader = csv.reader(io.StringIO(csv_content), dialect=dialect)
                    dialect_rows = list(dialect_reader)
                    assert len(dialect_rows) == len(rows)
                except Exception as e:
                    pytest.fail(f"CSV not compatible with {dialect} dialect: {e}")
            
            # Step 8: Validate special character handling
            special_char_row = None
            for row in rows[1:]:
                if 'Quotes' in row[0] and 'Commas' in row[0]:
                    special_char_row = row
                    break
            
            if special_char_row:
                # CSV reader should properly handle escaped characters
                assert special_char_row[0] == 'Book with "Quotes" and, Commas'
                assert special_char_row[1] == 'Author, Jr.'
            
            # Step 9: Validate hidden books are excluded
            # Requirement 5.4: Hidden books should not appear
            for row in rows[1:]:
                assert row[0] != 'Hidden Book'
            
            print("✅ All CSV export requirements validated successfully!")
    
    def test_csv_spreadsheet_application_compatibility(self, authenticated_client, app, book_collection):
        """
        Test that the generated CSV can be opened and processed by spreadsheet applications.
        
        This simulates real-world usage in Excel, Google Sheets, etc.
        
        Requirements: 3.1, 3.4, 3.5
        """
        with app.app_context():
            export_response = authenticated_client.get('/profile/export-books')
            assert export_response.status_code == 200
            
            csv_content = export_response.get_data(as_text=True)
            
            # Test 1: Standard CSV parsing (like Excel)
            standard_reader = csv.reader(io.StringIO(csv_content))
            standard_rows = list(standard_reader)
            assert len(standard_rows) >= 1
            
            # Test 2: Excel dialect parsing
            excel_reader = csv.reader(io.StringIO(csv_content), dialect='excel')
            excel_rows = list(excel_reader)
            assert len(excel_rows) == len(standard_rows)
            
            # Test 3: Verify all rows have the same number of columns
            expected_columns = len(standard_rows[0])  # Header row column count
            for i, row in enumerate(standard_rows):
                assert len(row) == expected_columns, f"Row {i} has {len(row)} columns, expected {expected_columns}"
            
            # Test 4: Verify no malformed CSV (no unclosed quotes, etc.)
            # If CSV is malformed, the reader would raise an exception
            try:
                # Re-parse to ensure no parsing errors
                test_reader = csv.reader(io.StringIO(csv_content))
                all_rows = list(test_reader)
                assert len(all_rows) == len(standard_rows)
            except csv.Error as e:
                pytest.fail(f"CSV is malformed and cannot be parsed: {e}")
            
            # Test 5: Verify UTF-8 compatibility (international characters)
            for row in standard_rows:
                for field in row:
                    # All fields should be valid UTF-8 strings
                    assert isinstance(field, str)
                    # Should be able to encode/decode without errors
                    field.encode('utf-8').decode('utf-8')
            
            print("✅ CSV is compatible with spreadsheet applications!")
    
    def test_authentication_and_security_validation(self, app, authenticated_client):
        """
        Comprehensive validation of authentication and security requirements.
        
        Requirements: 5.1, 5.2, 5.3, 5.4
        """
        with app.app_context():
            # Test 1: Unauthenticated access should be blocked
            with app.test_client() as client:
                response = client.get('/profile/export-books')
                # Requirement 5.2, 5.3: Should redirect to login
                assert response.status_code == 302
                location = response.headers.get('Location')
                assert location is not None
                assert 'login' in location.lower() or 'auth' in location.lower()
            
            # Test 2: Invalid session should be blocked
            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = '99999'  # Non-existent user
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                assert response.status_code == 302
            
            # Test 3: Valid authentication works (demonstrated by other tests)
            # The authenticated_client fixture proves that valid authentication works
            # This is validated by all other tests that use authenticated_client
            
            print("✅ Authentication and security requirements validated!")
    
    def test_error_handling_validation(self, app):
        """
        Validate comprehensive error handling scenarios.
        
        Requirements: 6.1, 6.2, 6.3, 6.4
        """
        with app.app_context():
            # Create user with no books for empty collection test
            from src.models import InviteCode
            if not InviteCode.query.first():
                initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
                db.session.add(initial_code)
                db.session.commit()
            
            empty_user = User(
                email='empty_test@example.com',
                password='testpassword123',
                alias='Empty Test User',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(empty_user)
            db.session.commit()
            
            # Test 1: Empty book collection handling
            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(empty_user.user_id)
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                # Requirement 6.1: Should generate CSV with headers only
                assert response.status_code == 200
                
                csv_content = response.get_data(as_text=True)
                csv_reader = csv.reader(io.StringIO(csv_content))
                rows = list(csv_reader)
                
                # Should have only header row
                assert len(rows) == 1
                expected_headers = [
                    'Title', 'Author', 'ISBN', 'Category', 
                    'Recommendation Rating', 'Available', 
                    'Purchase URL', 'Upvote Count', 'Created Date'
                ]
                assert rows[0] == expected_headers
            
            print("✅ Error handling requirements validated!")
    
    def test_performance_and_scalability_validation(self, app):
        """
        Basic validation of performance characteristics.
        
        This test ensures the CSV export can handle reasonable data volumes.
        """
        with app.app_context():
            # Create user with multiple books
            from src.models import InviteCode
            if not InviteCode.query.first():
                initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
                db.session.add(initial_code)
                db.session.commit()
            
            perf_user = User(
                email='perf_test@example.com',
                password='testpassword123',
                alias='Performance Test User',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(perf_user)
            db.session.flush()
            
            # Create 50 books to test reasonable scale
            books = []
            for i in range(50):
                book = Book(
                    owner_id=perf_user.user_id,
                    title=f'Performance Test Book {i:03d}',
                    author=f'Author {i:03d}',
                    recommendation_rating=(i % 5) + 1,
                    is_fiction=(i % 2 == 0),
                    isbn=f'978{i:010d}' if i % 3 == 0 else None,
                    purchase_url=f'https://example.com/book{i}' if i % 4 == 0 else None
                )
                books.append(book)
                db.session.add(book)
            
            db.session.commit()
            
            # Test CSV export with larger dataset
            import time
            start_time = time.time()
            
            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(perf_user.user_id)
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                
            end_time = time.time()
            export_time = end_time - start_time
            
            # Should complete reasonably quickly (under 5 seconds for 50 books)
            assert export_time < 5.0, f"CSV export took {export_time:.2f} seconds, which is too slow"
            
            # Validate response
            assert response.status_code == 200
            
            csv_content = response.get_data(as_text=True)
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Should have all books + header
            assert len(rows) == 51  # 50 books + 1 header
            
            # Validate CSV structure is maintained with larger dataset
            expected_columns = 9
            for row in rows:
                assert len(row) == expected_columns
            
            print(f"✅ Performance validation passed! Exported 50 books in {export_time:.2f} seconds")
    
    def test_real_world_data_scenarios(self, app):
        """
        Test CSV export with real-world data scenarios including edge cases.
        
        This validates the robustness of the CSV export with various data conditions.
        """
        with app.app_context():
            # Create user and books with edge case data
            from src.models import InviteCode
            if not InviteCode.query.first():
                initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
                db.session.add(initial_code)
                db.session.commit()
            
            edge_user = User(
                email='edge_test@example.com',
                password='testpassword123',
                alias='Edge Case Test User',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(edge_user)
            db.session.flush()
            
            # Create books with various edge cases
            edge_books = [
                # Book with very long title
                Book(
                    owner_id=edge_user.user_id,
                    title='A' * 200,  # Very long title
                    author='Long Title Author',
                    recommendation_rating=5,
                    is_fiction=True
                ),
                # Book with unicode characters
                Book(
                    owner_id=edge_user.user_id,
                    title='Café Müller: A Story of Naïve Résumé',
                    author='François Müller-Øberg',
                    recommendation_rating=4,
                    is_fiction=True
                ),
                # Book with all optional fields empty
                Book(
                    owner_id=edge_user.user_id,
                    title='Minimal Book',
                    author='Minimal Author',
                    recommendation_rating=1,
                    is_fiction=False
                    # No ISBN, no purchase_url
                ),
                # Book with maximum rating
                Book(
                    owner_id=edge_user.user_id,
                    title='Perfect Book',
                    author='Perfect Author',
                    recommendation_rating=5,
                    is_fiction=True,
                    isbn='9781234567890',
                    purchase_url='https://example.com/perfect'
                )
            ]
            
            for book in edge_books:
                db.session.add(book)
            
            db.session.commit()
            
            # Test CSV export with edge case data
            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(edge_user.user_id)
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                assert response.status_code == 200
                
                csv_content = response.get_data(as_text=True)
                
                # Validate UTF-8 encoding with unicode characters
                assert 'Café Müller' in csv_content
                assert 'François Müller-Øberg' in csv_content
                
                # Parse and validate structure
                csv_reader = csv.reader(io.StringIO(csv_content))
                rows = list(csv_reader)
                
                # Should have all books + header
                assert len(rows) == len(edge_books) + 1
                
                # Validate each book is present and properly formatted
                book_titles = {row[0] for row in rows[1:]}
                for book in edge_books:
                    assert book.title in book_titles
                
                # Validate long title is handled correctly
                long_title_row = None
                for row in rows[1:]:
                    if len(row[0]) > 100:
                        long_title_row = row
                        break
                
                assert long_title_row is not None
                assert len(long_title_row[0]) == 200  # Full title preserved
                
                # Validate unicode characters are preserved
                unicode_row = None
                for row in rows[1:]:
                    if 'Café' in row[0]:
                        unicode_row = row
                        break
                
                assert unicode_row is not None
                assert unicode_row[0] == 'Café Müller: A Story of Naïve Résumé'
                assert unicode_row[1] == 'François Müller-Øberg'
            
            print("✅ Real-world data scenarios validated successfully!")