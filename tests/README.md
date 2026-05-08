# CSV Export Testing Setup

This directory contains the testing infrastructure for the book CSV export feature.

## Test Structure

- `conftest.py` - Test configuration and fixtures
- `test_setup.py` - Basic setup verification tests
- `test_csv_export.py` - CSV export functionality tests (property-based and unit tests)

## Test Configuration

Tests are configured via `pyproject.toml` with the following settings:
- Custom pytest markers for organizing tests (`property`, `unit`, `integration`, `slow`)
- Warning filters to suppress deprecation and legacy API warnings
- Strict marker enforcement to catch typos in test markers

## Test Database

Tests use an isolated SQLite database that is created and destroyed for each test session. This ensures:
- No interference between tests
- Clean state for each test
- No impact on development database

## Fixtures Available

### User Fixtures
- `test_user` - A single test user with standard credentials
- `empty_user` - A user with no books
- `multiple_users_with_books` - Multiple users with their own book collections

### Book Fixtures
- `sample_book` - A single test book
- `book_collection` - A collection of 4 books (including 1 hidden book)

### Client Fixtures
- `client` - Basic test client
- `authenticated_client` - Test client with logged-in user

## Property-Based Testing

Uses Hypothesis library for property-based testing with custom strategies:
- `book_data_strategy()` - Generates random book data (excludes problematic characters)
- `user_data_strategy()` - Generates random user data
- `book_collection_strategy()` - Generates collections of books

## Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run only setup tests
python -m pytest tests/test_setup.py -v

# Run only CSV export tests
python -m pytest tests/test_csv_export.py -v

# Run only property-based tests
python -m pytest tests/ -m property -v

# Run with hypothesis statistics
python -m pytest tests/ --hypothesis-show-statistics
```

## Test Configuration

- Minimum 100 iterations for property-based tests (configured in pyproject.toml)
- Isolated test database for each test session
- CSRF disabled for testing
- Comprehensive fixtures for various test scenarios
- All warnings properly filtered and suppressed

## Next Steps

The test infrastructure is now ready for implementing the actual CSV export functionality tests:

1. Property tests for data completeness
2. Property tests for CSV format compliance
3. Property tests for HTTP response correctness
4. Property tests for user data isolation
5. Unit tests for edge cases and error handling