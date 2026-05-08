"""
Test setup verification for the book CSV export feature.
"""
import pytest
from hypothesis import given, strategies as st

from src.models import User, Book
from tests.conftest import book_data_strategy, user_data_strategy


def test_app_creation(app):
    """Test that the Flask app is created correctly for testing."""
    assert app.testing is True
    assert 'SQLALCHEMY_DATABASE_URI' in app.config
    assert app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite:///')


def test_test_user_fixture(test_user):
    """Test that the test user fixture works correctly."""
    assert test_user.email == 'test@example.com'
    assert test_user.alias == 'Test User'
    assert test_user.check_password('testpassword123')


def test_sample_book_fixture(sample_book, test_user):
    """Test that the sample book fixture works correctly."""
    assert sample_book.title == 'Test Book'
    assert sample_book.author == 'Test Author'
    assert sample_book.owner_id == test_user.user_id
    assert sample_book.recommendation_rating == 4


def test_book_collection_fixture(book_collection, test_user):
    """Test that the book collection fixture creates the expected books."""
    # Should have 4 books total (including 1 hidden)
    assert len(book_collection) == 4
    
    # Check that we have the expected books
    titles = [book.title for book in book_collection]
    assert 'The Great Gatsby' in titles
    assert 'A Brief History of Time' in titles
    assert 'Book with "Quotes" and, Commas' in titles
    assert 'Hidden Book' in titles
    
    # Check that all books belong to the test user
    for book in book_collection:
        assert book.owner_id == test_user.user_id
    
    # Check that one book is hidden
    hidden_books = [book for book in book_collection if book.is_hidden]
    assert len(hidden_books) == 1
    assert hidden_books[0].title == 'Hidden Book'


def test_multiple_users_fixture(multiple_users_with_books):
    """Test that the multiple users fixture creates isolated data."""
    assert len(multiple_users_with_books) == 3
    
    for i, (user, books) in enumerate(multiple_users_with_books):
        assert user.email == f'user{i}@example.com'
        assert len(books) == 2
        
        # Verify books belong to the correct user
        for book in books:
            assert book.owner_id == user.user_id


def test_authenticated_client(authenticated_client, test_user):
    """Test that the authenticated client fixture works."""
    # This is a basic test - more detailed authentication tests
    # would be in the actual CSV export tests
    response = authenticated_client.get('/')
    assert response.status_code in [200, 302]  # Either success or redirect


@pytest.mark.property
@given(book_data=book_data_strategy())
def test_book_data_strategy(book_data):
    """Test that the book data strategy generates valid data."""
    assert isinstance(book_data['title'], str)
    assert len(book_data['title'].strip()) > 0
    assert isinstance(book_data['author'], str)
    assert len(book_data['author'].strip()) > 0
    assert book_data['recommendation_rating'] in range(1, 6)
    assert isinstance(book_data['is_fiction'], bool)
    assert isinstance(book_data['is_available'], bool)
    assert isinstance(book_data['is_hidden'], bool)


@pytest.mark.property
@given(user_data=user_data_strategy())
def test_user_data_strategy(user_data):
    """Test that the user data strategy generates valid data."""
    assert isinstance(user_data['email'], str)
    assert '@' in user_data['email']
    assert isinstance(user_data['alias'], str)
    assert len(user_data['alias'].strip()) > 0
    assert isinstance(user_data['password'], str)
    assert len(user_data['password']) >= 8