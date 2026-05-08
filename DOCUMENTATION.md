# Book Sharing Application Documentation

## Overview

The Book Sharing Application is a Flask-based web platform that enables communities to share books through an invite-only system. Users can add books to their personal libraries, browse available books, request to borrow books from others, and track their borrowing history.

## Key Features

- **Invite-Only Registration**: Maintains a trusted community through invite codes
- **Book Management**: Add, edit, and categorize books (fiction/non-fiction)
- **Borrowing System**: Request to borrow books with approval workflow
- **Social Features**: Comment on books, upvote recommendations
- **User Profiles**: Track borrowing history and manage personal library
- **Availability Tracking**: Real-time book availability status

## Architecture

### Technology Stack

- **Backend**: Flask 3.0.2 with SQLAlchemy 2.0.28
- **Database**: SQLite (file-based at `instance/bookshare.db`)
- **Authentication**: Flask-Login with session management
- **Forms**: Flask-WTF with CSRF protection
- **Deployment**: Gunicorn with Gevent workers

### Application Structure

```
src/
├── app.py              # Application factory
├── extensions.py       # Flask extension initialization
├── models/            # SQLAlchemy data models
├── routes/            # Blueprint route handlers
├── forms/             # WTForms form definitions
├── templates/         # Jinja2 HTML templates
└── static/           # CSS, images, and other assets
```

## Data Model

### Core Entities

#### Users
- **Primary Key**: `user_id`
- **Authentication**: Email/password with hashed storage
- **Invite System**: Each user has a personal invite code
- **Profile**: Alias, bio, registration date

#### Books
- **Primary Key**: `book_id`
- **Ownership**: Linked to user who added the book
- **Metadata**: Title, author, ISBN, purchase URL
- **Status**: Available/borrowed, hidden/visible, fiction/non-fiction
- **Rating**: 1-5 recommendation rating from owner

#### Borrowing System
- **Borrow Requests**: Pending/approved/rejected status
- **Borrowing History**: Complete audit trail of all borrowings
- **Current Borrower**: Active borrowing relationship

#### Social Features
- **Comments**: User comments on books
- **Upvotes**: User endorsements of book recommendations

### Database Schema

```mermaid
erDiagram
    USERS {
        int user_id PK
        string email UK
        string password_hash
        string alias
        text bio
        datetime registration_date
        string invite_code_used
        string personal_invite_code UK
        int invites_used_count
        boolean is_active
    }
    
    BOOKS {
        int book_id PK
        int owner_id FK
        string title
        string author
        string isbn
        string purchase_url
        int recommendation_rating
        boolean is_available
        boolean is_hidden
        boolean is_fiction
        int current_borrower_id FK
        datetime created_at
        datetime updated_at
    }
    
    BORROW_REQUESTS {
        int request_id PK
        int book_id FK
        int requester_id FK
        string status
        datetime created_at
        datetime updated_at
    }
    
    BORROWING_HISTORY {
        int borrow_id PK
        int book_id FK
        int borrower_id FK
        datetime borrow_date
        datetime return_date
    }
    
    BOOK_COMMENTS {
        int comment_id PK
        int book_id FK
        int user_id FK
        text comment_text
        datetime created_at
    }
    
    BOOK_UPVOTES {
        int upvote_id PK
        int book_id FK
        int user_id FK
        datetime created_at
    }
    
    INVITE_CODES {
        string invite_code PK
        int creator_id FK
        datetime created_at
        boolean is_active
    }
    
    USERS ||--o{ BOOKS : owns
    USERS ||--o{ BOOKS : borrows
    USERS ||--o{ BORROW_REQUESTS : requests
    USERS ||--o{ BORROWING_HISTORY : borrows
    USERS ||--o{ BOOK_COMMENTS : comments
    USERS ||--o{ BOOK_UPVOTES : upvotes
    USERS ||--o{ INVITE_CODES : creates
    
    BOOKS ||--o{ BORROW_REQUESTS : "requested for"
    BOOKS ||--o{ BORROWING_HISTORY : "borrowed"
    BOOKS ||--o{ BOOK_COMMENTS : "commented on"
    BOOKS ||--o{ BOOK_UPVOTES : "upvoted"
```

## Application Flow

### User Registration & Authentication

```mermaid
sequenceDiagram
    participant U as User
    participant A as Auth System
    participant DB as Database
    participant IC as Invite Code System
    
    U->>A: Register with invite code
    A->>IC: Validate invite code
    IC->>DB: Check code exists & active
    DB-->>IC: Code valid
    IC-->>A: Code validated
    A->>DB: Create user account
    A->>IC: Generate personal invite code
    IC->>DB: Store personal invite code
    A->>IC: Mark used invite code
    IC->>DB: Update invite usage
    A-->>U: Registration successful
```

### Book Borrowing Workflow

```mermaid
sequenceDiagram
    participant B as Borrower
    participant S as System
    participant O as Owner
    participant DB as Database
    
    B->>S: Request to borrow book
    S->>DB: Create borrow request
    S->>O: Notify owner (via UI)
    O->>S: Approve/reject request
    
    alt Request Approved
        S->>DB: Update book status (unavailable)
        S->>DB: Set current borrower
        S->>DB: Create borrowing history
        S->>DB: Reject other pending requests
        S-->>B: Approval notification
    else Request Rejected
        S->>DB: Update request status
        S-->>B: Rejection notification
    end
    
    Note over B,DB: Later...
    B->>S: Return book
    S->>DB: Update book status (available)
    S->>DB: Clear current borrower
    S->>DB: Update borrowing history
```

### Book Discovery & Interaction

```mermaid
sequenceDiagram
    participant U as User
    participant S as System
    participant DB as Database
    
    U->>S: Browse books (dashboard)
    S->>DB: Query available books
    DB-->>S: Return book list
    S-->>U: Display books with ratings
    
    U->>S: View book details
    S->>DB: Get book, comments, upvotes
    DB-->>S: Return book data
    S-->>U: Show book page
    
    U->>S: Add comment
    S->>DB: Store comment
    
    U->>S: Toggle upvote
    S->>DB: Add/remove upvote
    DB-->>S: Updated upvote count
    S-->>U: Updated UI
```

## User Interface Flow

### Main Navigation Paths

```mermaid
graph TD
    A[Dashboard] --> B[All Books]
    A --> C[Available Books]
    A --> D[Fiction/Non-Fiction Filter]
    
    B --> E[Book Details]
    C --> E
    
    E --> F[Request Borrow]
    E --> G[Add Comment]
    E --> H[Toggle Upvote]
    
    A --> I[Profile Menu]
    I --> J[My Books]
    I --> K[Borrowed Books]
    I --> L[Borrowing History]
    I --> M[Borrow Requests]
    I --> N[Invite Code]
    
    J --> O[Add New Book]
    J --> P[Edit Book]
    J --> Q[Toggle Visibility]
    
    M --> R[Approve Request]
    M --> S[Reject Request]
    
    K --> T[Return Book]
```

## API Endpoints

### Authentication Routes (`/auth`)
- `GET /auth/login` - Login form
- `POST /auth/login` - Process login
- `GET /auth/register` - Registration form  
- `POST /auth/register` - Process registration
- `GET /auth/logout` - Logout user

### Book Routes (`/books`)
- `GET /books/` - List all books
- `GET /books/<id>` - View book details
- `GET /books/create` - New book form
- `POST /books/create` - Create new book
- `GET /books/<id>/edit` - Edit book form
- `POST /books/<id>/edit` - Update book
- `POST /books/<id>/toggle-visibility` - Hide/show book
- `POST /books/<id>/comment` - Add comment
- `POST /books/<id>/upvote` - Toggle upvote
- `POST /books/<id>/borrow` - Request to borrow
- `POST /books/<id>/return` - Return borrowed book
- `POST /books/requests/<id>/approve` - Approve borrow request
- `POST /books/requests/<id>/reject` - Reject borrow request

### Profile Routes (`/profile`)
- `GET /profile/` - View own profile
- `GET /profile/edit` - Edit profile form
- `POST /profile/edit` - Update profile
- `GET /profile/books` - My books
- `GET /profile/borrowed` - Currently borrowed books
- `GET /profile/history` - Borrowing history
- `GET /profile/requests` - Borrow requests (in/out)
- `GET /profile/invite` - My invite code
- `GET /profile/<user_id>` - View other user's profile

### Main Routes
- `GET /` - Dashboard with book listings

## Security Features

### Authentication & Authorization
- **Session-based authentication** via Flask-Login
- **Password hashing** using Werkzeug's secure methods
- **CSRF protection** on all forms via Flask-WTF
- **Route protection** with `@login_required` decorator

### Access Control
- **Book ownership** - Only owners can edit/hide their books
- **Borrow permissions** - Users cannot borrow their own books
- **Request management** - Only book owners can approve/reject requests
- **Profile privacy** - Users can only edit their own profiles

### Data Validation
- **Form validation** via WTForms with server-side checks
- **Database constraints** ensure data integrity
- **Input sanitization** prevents XSS attacks

## Configuration

### Environment Variables
- `SECRET_KEY` - Flask session encryption key
- `FLASK_DEBUG` - Enable debug mode (true/false)
- `GUNICORN_*` - Production server configuration

### Database Configuration
- **Development**: SQLite file at `instance/bookshare.db`
- **Production**: Configurable via `SQLALCHEMY_DATABASE_URI`
- **Migrations**: Managed via Flask-Migrate/Alembic

## Getting Started

### Prerequisites
- Python 3.8+
- pip or uv package manager

### Installation & Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd book-sharing-app
   ```

2. **Install dependencies**
   ```bash
   # Using pip
   pip install -r requirements.txt
   
   # Using uv (recommended)
   uv sync
   ```

3. **Set up environment variables**
   ```bash
   # Create .env file
   echo "SECRET_KEY=your-secret-key-here" > .env
   echo "FLASK_DEBUG=true" >> .env
   ```

4. **Initialize the database**
   ```bash
   # Using pip
   python run.py
   
   # Using uv
   uv run python run.py
   ```
   
   The application will automatically:
   - Create the `instance/` directory
   - Initialize the SQLite database
   - Create all required tables
   - Set up the initial invite code "INITIAL"

### Running the Application

#### Development Mode
```bash
# Using pip
python run.py

# Using uv (recommended)
uv run python run.py
```

The application will start on `http://127.0.0.1:5000`

#### Production Mode
```bash
# Using Gunicorn
gunicorn -c gunicorn_config.py wsgi:application

# Or using the Procfile (for Heroku)
web: gunicorn -c gunicorn_config.py wsgi:application
```

### First Time Setup

1. **Access the application** at `http://127.0.0.1:5000`
2. **Register the first user** using invite code: `INITIAL`
3. **Add your first book** to start building the library
4. **Share your personal invite code** to invite others

### Database Management

```bash
# Create a new migration after model changes
flask db migrate -m "Description of changes"

# Apply migrations to database
flask db upgrade

# View migration history
flask db history
```

## Development Guidelines

### Code Organization
- **Models**: One file per model in `src/models/`
- **Routes**: Organized by feature in `src/routes/`
- **Forms**: Grouped by functionality in `src/forms/`
- **Templates**: Hierarchical structure matching routes

### Best Practices
- Use Flask's application factory pattern
- Implement proper error handling and user feedback
- Follow RESTful conventions for routes
- Maintain database relationships and constraints
- Use form validation for all user inputs

### Testing
- Unit tests for models and business logic
- Integration tests for route handlers
- Form validation testing
- Database relationship testing

## Troubleshooting

### Common Issues

1. **Database not found**
   - Ensure the `instance/` directory exists
   - Run the application once to auto-create the database

2. **Import errors**
   - Verify all dependencies are installed
   - Check Python path and virtual environment

3. **Permission errors**
   - Ensure write permissions for `instance/` directory
   - Check file ownership and permissions

4. **Port conflicts**
   - Default port is 5000, change in `run.py` if needed
   - Kill any existing processes using the port

### Logging
- Development: Debug information printed to console
- Production: Configure logging via Gunicorn settings
- Database queries: Enable SQLAlchemy logging if needed

## Deployment

### Heroku Deployment
1. Create `Procfile` (already included)
2. Set environment variables in Heroku dashboard
3. Deploy via Git push or GitHub integration

### Traditional Server Deployment
1. Install dependencies on server
2. Configure Gunicorn with appropriate workers
3. Set up reverse proxy (nginx recommended)
4. Configure SSL certificates
5. Set production environment variables

## Contributing

### Development Workflow
1. Create feature branch
2. Implement changes with tests
3. Update documentation if needed
4. Submit pull request

### Code Standards
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings for all functions and classes
- Maintain consistent indentation and formatting

---

*This documentation covers the core functionality and setup of the Book Sharing Application. For specific implementation details, refer to the source code and inline comments.*