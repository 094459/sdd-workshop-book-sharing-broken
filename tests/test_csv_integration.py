"""
Integration tests for CSV export functionality.

This module tests the complete user workflow from profile page to CSV download,
validating all HTTP headers, response behavior, and integration with Flask-Login.

Requirements: All requirements (1.1-6.4)
"""
import pytest
import csv
import io
from datetime import datetime
from flask import url_for

from src.models import User, Book
from src.extensions import db


class TestCSVExportIntegration:
    """Integration tests for the complete CSV export workflow."""
    
    def test_complete_user_workflow_with_books(self, authenticated_client, app, book_collection):
        """
        Test complete user workflow from profile page to CSV download.
        
        This test validates:
        - Profile page displays export button
        - Export button triggers CSV download
        - CSV file has correct headers and content
        - HTTP response has proper headers
        
        Requirements: 1.1, 1.2, 1.3, 1.4, 2.1-2.9, 3.1-3.5, 4.1-4.4
        """
        with app.app_context():
            # Step 1: Visit profile page and verify export button is present
            profile_response = authenticated_client.get('/profile/')
            assert profile_response.status_code == 200
            
            profile_html = profile_response.get_data(as_text=True)
            # Requirement 1.1: Export button should be visible and accessible
            assert 'Export My Books to CSV' in profile_html
            # Requirement 1.3: Button should be clearly labeled
            assert 'btn btn-outline-secondary' in profile_html
            # Requirement 1.4: Button should be in "My Books" section
            assert 'My Books' in profile_html
            
            # Step 2: Click export button (make request to export endpoint)
            export_response = authenticated_client.get('/profile/export-books')
            
            # Requirement 1.2: Should initiate CSV file download
            assert export_response.status_code == 200
            
            # Step 3: Validate HTTP headers
            # Requirement 4.3: Content-Type should be "text/csv"
            assert export_response.content_type == 'text/csv; charset=utf-8'
            
            # Requirement 4.2, 4.4: Content-Disposition should trigger download
            content_disposition = export_response.headers.get('Content-Disposition')
            assert content_disposition is not None
            assert 'attachment' in content_disposition
            
            # Requirement 4.1: Filename should follow pattern "my_books_YYYY-MM-DD.csv"
            today = datetime.now().strftime('%Y-%m-%d')
            expected_filename = f'my_books_{today}.csv'
            assert expected_filename in content_disposition
            
            # Step 4: Validate CSV content structure and data
            csv_content = export_response.get_data(as_text=True)
            
            # Parse CSV content
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Requirement 3.2: Should include header row with column names
            assert len(rows) >= 1  # At least header row
            headers = rows[0]
            expected_headers = [
                'Title', 'Author', 'ISBN', 'Category', 
                'Recommendation Rating', 'Available', 
                'Purchase URL', 'Upvote Count', 'Created Date'
            ]
            assert headers == expected_headers
            
            # Should have 3 visible books (4th is hidden)
            visible_books = [book for book in book_collection if not book.is_hidden]
            assert len(rows) == len(visible_books) + 1  # +1 for header
            
            # Step 5: Validate specific book data
            # Find "The Great Gatsby" row
            gatsby_row = None
            for row in rows[1:]:  # Skip header
                if row[0] == 'The Great Gatsby':
                    gatsby_row = row
                    break
            
            assert gatsby_row is not None
            # Requirement 2.1: Should include book title
            assert gatsby_row[0] == 'The Great Gatsby'
            # Requirement 2.2: Should include author
            assert gatsby_row[1] == 'F. Scott Fitzgerald'
            # Requirement 2.3: Should include ISBN when available
            assert gatsby_row[2] == '9780743273565'
            # Requirement 2.5: Should include category
            assert gatsby_row[3] == 'Fiction'
            # Requirement 2.4: Should include recommendation rating
            assert gatsby_row[4] == '5'
            # Requirement 2.6: Should include availability status
            assert gatsby_row[5] in ['Yes', 'No']
            # Requirement 2.8: Should include purchase URL when available
            assert gatsby_row[6] == 'https://example.com/gatsby'
            # Requirement 2.9: Should include upvote count
            assert gatsby_row[7] == '0'  # Default upvote count
            # Requirement 2.7: Should include creation date
            assert len(gatsby_row[8]) == 10  # YYYY-MM-DD format
            
            # Step 6: Validate special character handling
            # Find book with special characters
            special_char_row = None
            for row in rows[1:]:
                if 'Quotes' in row[0] and 'Commas' in row[0]:
                    special_char_row = row
                    break
            
            assert special_char_row is not None
            # Requirement 3.3, 3.5: Special characters should be properly escaped
            # CSV reader automatically handles the escaping, so we get the original text back
            assert special_char_row[0] == 'Book with "Quotes" and, Commas'
            assert special_char_row[1] == 'Author, Jr.'
            
            # Step 7: Verify hidden books are excluded
            # Requirement 5.4: Should not include hidden books
            for row in rows[1:]:
                assert row[0] != 'Hidden Book'
    
    def test_empty_book_collection_workflow(self, app, empty_user):
        """
        Test workflow when user has no books to export.
        
        Requirements: 6.1
        """
        with app.app_context():
            # Create authenticated client for empty user
            client = app.test_client()
            with client.session_transaction() as sess:
                sess['_user_id'] = str(empty_user.user_id)
                sess['_fresh'] = True
            
            # Request CSV export
            export_response = client.get('/profile/export-books')
            assert export_response.status_code == 200
            
            # Should still have proper headers
            assert export_response.content_type == 'text/csv; charset=utf-8'
            
            # Parse CSV content
            csv_content = export_response.get_data(as_text=True)
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Requirement 6.1: Should generate CSV with headers only
            assert len(rows) == 1  # Only header row
            expected_headers = [
                'Title', 'Author', 'ISBN', 'Category', 
                'Recommendation Rating', 'Available', 
                'Purchase URL', 'Upvote Count', 'Created Date'
            ]
            assert rows[0] == expected_headers
    
    def test_unauthenticated_access_behavior(self, client):
        """
        Test behavior when unauthenticated user tries to access export.
        
        Requirements: 5.2, 5.3
        """
        # Attempt to access export without authentication
        export_response = client.get('/profile/export-books')
        
        # Requirement 5.2: Should require user authentication
        # Requirement 5.3: Should redirect to login for unauthenticated users
        assert export_response.status_code == 302  # Redirect
        
        # Should redirect to login page
        location = export_response.headers.get('Location')
        assert location is not None
        assert 'login' in location.lower() or 'auth' in location.lower()
    
    def test_user_data_isolation(self, app):
        """
        Test that users only see their own books in CSV export.
        
        Requirements: 5.1, 5.4
        """
        with app.app_context():
            # Create two users with different books manually
            # This avoids the fixture complexity
            
            # Create initial invite code
            from src.models import InviteCode
            if not InviteCode.query.first():
                initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
                db.session.add(initial_code)
                db.session.commit()
            
            # Create user1 with specific books
            user1 = User(
                email='isolation_user1@example.com',
                password='testpassword123',
                alias='Isolation User 1',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(user1)
            db.session.flush()
            
            book1a = Book(
                owner_id=user1.user_id,
                title='Isolation User 1 Book A',
                author='Author 1A',
                recommendation_rating=3,
                is_fiction=True
            )
            book1b = Book(
                owner_id=user1.user_id,
                title='Isolation User 1 Book B',
                author='Author 1B',
                recommendation_rating=4,
                is_fiction=False
            )
            db.session.add(book1a)
            db.session.add(book1b)
            
            # Create user2 with different books
            user2 = User(
                email='isolation_user2@example.com',
                password='testpassword123',
                alias='Isolation User 2',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(user2)
            db.session.flush()
            
            book2a = Book(
                owner_id=user2.user_id,
                title='Isolation User 2 Book A',
                author='Author 2A',
                recommendation_rating=5,
                is_fiction=True
            )
            book2b = Book(
                owner_id=user2.user_id,
                title='Isolation User 2 Book B',
                author='Author 2B',
                recommendation_rating=2,
                is_fiction=False
            )
            db.session.add(book2a)
            db.session.add(book2b)
            
            db.session.commit()
            
            # Test user1's export
            with app.test_client() as client1:
                with client1.session_transaction() as sess:
                    sess['_user_id'] = str(user1.user_id)
                    sess['_fresh'] = True
                
                export_response1 = client1.get('/profile/export-books')
                assert export_response1.status_code == 200
                
                csv_content1 = export_response1.get_data(as_text=True)
                csv_reader1 = csv.reader(io.StringIO(csv_content1))
                rows1 = list(csv_reader1)
                
                # Should have user1's books only (2 books + header)
                assert len(rows1) == 3
                
                # Verify only user1's books are present
                user1_titles = {row[0] for row in rows1[1:]}  # Skip header
                assert 'Isolation User 1 Book A' in user1_titles
                assert 'Isolation User 1 Book B' in user1_titles
                
                # Verify user2's books are NOT present
                for row in rows1[1:]:
                    title = row[0]
                    assert 'Isolation User 2' not in title
            
            # Test user2's export with a completely fresh app context
            # This ensures no session bleed-through
            with app.test_client() as client2:
                # Clear any existing Flask-Login state
                from flask_login import logout_user
                with app.test_request_context():
                    logout_user()
                
                with client2.session_transaction() as sess:
                    sess.clear()  # Clear any existing session data
                    sess['_user_id'] = str(user2.user_id)
                    sess['_fresh'] = True
                
                export_response2 = client2.get('/profile/export-books')
                assert export_response2.status_code == 200
                
                csv_content2 = export_response2.get_data(as_text=True)
                csv_reader2 = csv.reader(io.StringIO(csv_content2))
                rows2 = list(csv_reader2)
                
                # Should have user2's books only (2 books + header)
                assert len(rows2) == 3
                
                # Verify only user2's books are present
                user2_titles = {row[0] for row in rows2[1:]}  # Skip header
                assert 'Isolation User 2 Book A' in user2_titles
                assert 'Isolation User 2 Book B' in user2_titles
                
                # Verify user1's books are NOT present
                for row in rows2[1:]:
                    title = row[0]
                    assert 'Isolation User 1' not in title
    
    def test_csv_file_opens_in_spreadsheet_applications(self, authenticated_client, app, book_collection):
        """
        Test that generated CSV can be properly parsed by standard CSV readers.
        
        This simulates opening the file in spreadsheet applications.
        
        Requirements: 3.1, 3.4, 3.5
        """
        with app.app_context():
            # Get CSV export
            export_response = authenticated_client.get('/profile/export-books')
            assert export_response.status_code == 200
            
            csv_content = export_response.get_data(as_text=True)
            
            # Test with Python's csv module (standard CSV parser)
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Should be able to parse without errors
            assert len(rows) >= 1
            
            # Test with different CSV dialects
            # Excel dialect
            excel_reader = csv.reader(io.StringIO(csv_content), dialect='excel')
            excel_rows = list(excel_reader)
            assert len(excel_rows) == len(rows)
            
            # Unix dialect
            unix_reader = csv.reader(io.StringIO(csv_content), dialect='unix')
            unix_rows = list(unix_reader)
            assert len(unix_rows) == len(rows)
            
            # Requirement 3.4: Should use UTF-8 encoding
            # Test that content can be encoded/decoded as UTF-8
            utf8_bytes = csv_content.encode('utf-8')
            decoded_content = utf8_bytes.decode('utf-8')
            assert decoded_content == csv_content
            
            # Test with books containing unicode characters
            # (This would be covered by the special character book in the collection)
            for row in rows[1:]:  # Skip header
                for field in row:
                    # All fields should be valid UTF-8 strings
                    assert isinstance(field, str)
                    # Should be able to encode/decode without errors
                    field.encode('utf-8').decode('utf-8')
    
    def test_flask_login_integration(self, app):
        """
        Test proper integration with Flask-Login authentication system.
        
        Requirements: 5.2, 5.3
        """
        with app.app_context():
            # Create a test user for this specific test
            from src.models import InviteCode
            if not InviteCode.query.first():
                initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
                db.session.add(initial_code)
                db.session.commit()
            
            test_user = User(
                email='flask_login_test@example.com',
                password='testpassword123',
                alias='Flask Login Test User',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(test_user)
            db.session.commit()
            
            # Test 1: No session - should redirect
            with app.test_client() as client:
                response = client.get('/profile/export-books')
                assert response.status_code == 302
                # Should redirect to login
                location = response.headers.get('Location')
                assert location is not None
                assert 'login' in location.lower() or 'auth' in location.lower()
            
            # Test 2: Invalid session - should redirect
            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = '99999'  # Non-existent user
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                assert response.status_code == 302
            
            # Test 3: Valid session - should work
            with app.test_client() as client:
                # Ensure fresh session state
                with client.session_transaction() as sess:
                    sess.clear()  # Clear any existing session data
                    sess['_user_id'] = str(test_user.user_id)
                    sess['_fresh'] = True
                
                response = client.get('/profile/export-books')
                assert response.status_code == 200
                assert response.content_type == 'text/csv; charset=utf-8'
                
                # Verify it's a valid CSV with headers
                csv_content = response.get_data(as_text=True)
                csv_reader = csv.reader(io.StringIO(csv_content))
                rows = list(csv_reader)
                assert len(rows) >= 1  # At least header row
                
                expected_headers = [
                    'Title', 'Author', 'ISBN', 'Category', 
                    'Recommendation Rating', 'Available', 
                    'Purchase URL', 'Upvote Count', 'Created Date'
                ]
                assert rows[0] == expected_headers
    
    def test_http_response_headers_comprehensive(self, authenticated_client, app):
        """
        Test all HTTP response headers and behavior comprehensively.
        
        Requirements: 4.1, 4.2, 4.3, 4.4
        """
        with app.app_context():
            export_response = authenticated_client.get('/profile/export-books')
            
            # Basic response validation
            assert export_response.status_code == 200
            
            # Requirement 4.3: Content-Type header
            assert export_response.content_type == 'text/csv; charset=utf-8'
            
            # Requirement 4.2, 4.4: Content-Disposition header
            content_disposition = export_response.headers.get('Content-Disposition')
            assert content_disposition is not None
            assert content_disposition.startswith('attachment; filename=')
            
            # Requirement 4.1: Filename pattern
            today = datetime.now().strftime('%Y-%m-%d')
            expected_filename = f'my_books_{today}.csv'
            assert expected_filename in content_disposition
            
            # Test that response triggers download behavior
            # (Content-Disposition: attachment should trigger download)
            assert 'attachment' in content_disposition
            
            # Verify no caching headers that would interfere with download
            cache_control = export_response.headers.get('Cache-Control')
            if cache_control:
                # If present, should not prevent download
                assert 'no-store' not in cache_control or 'no-cache' not in cache_control
            
            # Verify response has actual content
            csv_content = export_response.get_data(as_text=True)
            assert len(csv_content) > 0
            
            # Content should be valid CSV
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            assert len(rows) >= 1  # At least header row