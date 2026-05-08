"""
Test configuration and fixtures for the book CSV export feature.
"""
import os
import tempfile
import pytest
from datetime import datetime, timedelta
from hypothesis import strategies as st

from src.app import create_app
from src.extensions import db
from src.models import User, Book, InviteCode


@pytest.fixture(scope='function')
def app():
    """Create and configure a test Flask application."""
    # Create a temporary file for the test database
    db_fd, db_path = tempfile.mkstemp()
    
    test_config = {
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SECRET_KEY': 'test-secret-key',
        'WTF_CSRF_ENABLED': False,  # Disable CSRF for testing
    }
    
    app = create_app(test_config)
    
    with app.app_context():
        db.create_all()
        
        # Create initial invite code for testing
        initial_code = InviteCode(invite_code='TEST_INVITE', creator_id=1)
        db.session.add(initial_code)
        db.session.commit()
    
    yield app
    
    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Create a test client for the Flask application."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create a test runner for the Flask application."""
    return app.test_cli_runner()


@pytest.fixture
def test_user(app):
    """Create a test user."""
    with app.app_context():
        user = User(
            email='test@example.com',
            password='testpassword123',
            alias='Test User',
            invite_code_used='TEST_INVITE'
        )
        db.session.add(user)
        db.session.commit()
        
        # Refresh the user to ensure it's properly loaded
        user = db.session.get(User, user.user_id)
        return user


@pytest.fixture
def authenticated_client(client, app, test_user):
    """Create an authenticated test client."""
    with app.app_context():
        # Get fresh user instance in current context
        user = db.session.get(User, test_user.user_id)
        with client.session_transaction() as sess:
            sess['_user_id'] = str(user.user_id)
            sess['_fresh'] = True
    return client


@pytest.fixture
def sample_book(app, test_user):
    """Create a sample book for testing."""
    with app.app_context():
        # Get fresh user instance in current context
        user = db.session.get(User, test_user.user_id)
        book = Book(
            owner_id=user.user_id,
            title='Test Book',
            author='Test Author',
            recommendation_rating=4,
            isbn='9781234567890',
            purchase_url='https://example.com/book',
            is_fiction=True
        )
        db.session.add(book)
        db.session.commit()
        
        # Refresh the book to ensure it's properly loaded
        book = db.session.get(Book, book.book_id)
        return book


@pytest.fixture
def book_collection(app, test_user):
    """Create a collection of books for testing."""
    with app.app_context():
        # Get fresh user instance in current context
        user = db.session.get(User, test_user.user_id)
        books = []
        
        # Book 1: Fiction with all fields
        book1 = Book(
            owner_id=user.user_id,
            title='The Great Gatsby',
            author='F. Scott Fitzgerald',
            recommendation_rating=5,
            isbn='9780743273565',
            purchase_url='https://example.com/gatsby',
            is_fiction=True
        )
        books.append(book1)
        
        # Book 2: Non-fiction with minimal fields
        book2 = Book(
            owner_id=user.user_id,
            title='A Brief History of Time',
            author='Stephen Hawking',
            recommendation_rating=4,
            is_fiction=False
        )
        books.append(book2)
        
        # Book 3: Book with special characters
        book3 = Book(
            owner_id=user.user_id,
            title='Book with "Quotes" and, Commas',
            author='Author, Jr.',
            recommendation_rating=3,
            isbn='9781111111111',
            is_fiction=True
        )
        books.append(book3)
        
        # Book 4: Hidden book (should not appear in export)
        book4 = Book(
            owner_id=user.user_id,
            title='Hidden Book',
            author='Hidden Author',
            recommendation_rating=2,
            is_fiction=True
        )
        book4.is_hidden = True
        books.append(book4)
        
        for book in books:
            db.session.add(book)
        
        db.session.commit()
        
        # Refresh all books to ensure they're properly loaded
        refreshed_books = []
        for book in books:
            refreshed_book = db.session.get(Book, book.book_id)
            refreshed_books.append(refreshed_book)
        
        return refreshed_books


@pytest.fixture
def empty_user(app):
    """Create a user with no books."""
    with app.app_context():
        user = User(
            email='empty@example.com',
            password='testpassword123',
            alias='Empty User',
            invite_code_used='TEST_INVITE'
        )
        db.session.add(user)
        db.session.commit()
        
        # Refresh the user to ensure it's properly loaded
        user = db.session.get(User, user.user_id)
        return user


@pytest.fixture
def multiple_users_with_books(app):
    """Create multiple users with their own books for isolation testing."""
    with app.app_context():
        users_and_books = []
        
        for i in range(3):
            user = User(
                email=f'user{i}@example.com',
                password='testpassword123',
                alias=f'User {i}',
                invite_code_used='TEST_INVITE'
            )
            db.session.add(user)
            db.session.flush()  # Get user_id without committing
            
            # Create books for each user
            books = []
            for j in range(2):
                book = Book(
                    owner_id=user.user_id,
                    title=f'User {i} Book {j}',
                    author=f'Author {i}-{j}',
                    recommendation_rating=3,
                    is_fiction=True
                )
                books.append(book)
                db.session.add(book)
            
            users_and_books.append((user, books))
        
        db.session.commit()
        
        # Refresh all users and books to ensure they're properly loaded
        refreshed_users_and_books = []
        for user, books in users_and_books:
            refreshed_user = db.session.get(User, user.user_id)
            refreshed_books = []
            for book in books:
                refreshed_book = db.session.get(Book, book.book_id)
                refreshed_books.append(refreshed_book)
            refreshed_users_and_books.append((refreshed_user, refreshed_books))
        
        return refreshed_users_and_books


# Hypothesis strategies for property-based testing
@st.composite
def book_data_strategy(draw):
    """Generate random book data for property-based testing."""
    return {
        'title': draw(st.text(min_size=1, max_size=255, alphabet=st.characters(blacklist_categories=['Cc', 'Cs'])).filter(lambda x: x.strip())),
        'author': draw(st.text(min_size=1, max_size=255, alphabet=st.characters(blacklist_categories=['Cc', 'Cs'])).filter(lambda x: x.strip())),
        'isbn': draw(st.one_of(st.none(), st.text(min_size=10, max_size=20, alphabet=st.characters(whitelist_categories=['Nd', 'Lu'])))),
        'recommendation_rating': draw(st.integers(min_value=1, max_value=5)),
        'purchase_url': draw(st.one_of(st.none(), st.text(min_size=10, max_size=512, alphabet=st.characters(blacklist_categories=['Cc', 'Cs'])))),
        'is_fiction': draw(st.booleans()),
        'is_available': draw(st.booleans()),
        'is_hidden': draw(st.booleans())
    }


@st.composite
def user_data_strategy(draw):
    """Generate random user data for property-based testing."""
    return {
        'email': draw(st.emails()),
        'alias': draw(st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=['Cc', 'Cs'])).filter(lambda x: x.strip())),
        'password': draw(st.text(min_size=8, max_size=50, alphabet=st.characters(blacklist_categories=['Cc', 'Cs'])))
    }


@st.composite
def book_collection_strategy(draw, min_size=0, max_size=10):
    """Generate a collection of random books for property-based testing."""
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    return draw(st.lists(book_data_strategy(), min_size=size, max_size=size))