"""
User profile routes for the book sharing application.
"""
import csv
import io
import logging
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, Response
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError

from src.extensions import db
from src.models import User, Book, BorrowRequest, BorrowingHistory
from src.forms.profile import ProfileForm
from src.utils.csv_utils import generate_csv_content, generate_csv_filename

# Configure logger for this module
logger = logging.getLogger(__name__)

profile_bp = Blueprint('profile', __name__, url_prefix='/profile')

@profile_bp.route('/')
@login_required
def index():
    """Display current user's profile."""
    return render_template('profile/index.html', user=current_user)

@profile_bp.route('/edit', methods=['POST'])
@login_required
def edit():
    """Edit current user's profile."""
    form = ProfileForm(obj=current_user)
    
    if form.validate_on_submit():
        current_user.alias = form.alias.data
        current_user.bio = form.bio.data
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile.index'))
    
    return render_template('profile/edit.html', form=form)

@profile_bp.route('/edit', methods=['GET'])
@login_required
def edit_get():
    """Display form to edit current user's profile."""
    form = ProfileForm(obj=current_user)
    return render_template('profile/edit.html', form=form)

@profile_bp.route('/books')
@login_required
def books():
    """Display books owned by the current user."""
    # Using join to eagerly load borrower information
    user_books = Book.query.filter_by(owner_id=current_user.user_id).all()
    return render_template('profile/books.html', books=user_books)

@profile_bp.route('/borrowed')
@login_required
def borrowed():
    """Display books currently borrowed by the user."""
    borrowed_books = Book.query.filter_by(current_borrower_id=current_user.user_id).all()
    return render_template('profile/borrowed.html', books=borrowed_books)

@profile_bp.route('/history')
@login_required
def history():
    """Display borrowing history for the current user - both borrowed and lent books."""
    # Books the user has borrowed from others
    borrowed_history = BorrowingHistory.query.filter_by(borrower_id=current_user.user_id).all()
    
    # Books the user has lent to others (books owned by the user that have been borrowed)
    lent_history = BorrowingHistory.query.join(Book).filter(Book.owner_id == current_user.user_id).all()
    
    return render_template('profile/history.html', 
                          borrowed_history=borrowed_history,
                          lent_history=lent_history)

@profile_bp.route('/requests')
@login_required
def requests():
    """Display borrow requests made by and to the current user."""
    # Requests made by the current user
    outgoing_requests = BorrowRequest.query.filter_by(requester_id=current_user.user_id).all()
    
    # Requests for books owned by the current user
    incoming_requests = BorrowRequest.query.join(Book).filter(
        Book.owner_id == current_user.user_id,
        BorrowRequest.status == 'pending'
    ).all()
    
    return render_template('profile/requests.html', 
                          outgoing_requests=outgoing_requests,
                          incoming_requests=incoming_requests)

@profile_bp.route('/invite')
@login_required
def invite():
    """Display the user's invite code."""
    return render_template('profile/invite.html', invite_code=current_user.personal_invite_code)

@profile_bp.route('/<int:user_id>')
def view(user_id):
    """View another user's profile."""
    user = User.query.get_or_404(user_id)
    
    # Get public books owned by this user
    public_books = Book.query.filter_by(owner_id=user_id, is_available=True).all()
    
    return render_template('profile/view.html', user=user, books=public_books)

@profile_bp.route('/export-books')
@login_required
def export_books():
    """Export user's books as CSV file."""
    try:
        # Query user's non-hidden books with proper error handling
        try:
            books = Book.query.filter_by(
                owner_id=current_user.user_id, 
                is_hidden=False
            ).all()
        except SQLAlchemyError as db_error:
            # Requirement 6.2: Handle database query failures
            logger.error(f"Database error during CSV export for user {current_user.user_id}: {str(db_error)}")
            flash('A database error occurred while retrieving your books. Please try again later.', 'error')
            return redirect(url_for('profile.index'))
        
        # Requirement 6.1: Handle empty book collections (CSV with headers only)
        if not books:
            logger.info(f"User {current_user.user_id} exported empty book collection")
        
        # Generate CSV content using utility functions with error handling
        try:
            csv_content = generate_csv_content(books)
        except Exception as csv_error:
            # Requirement 6.3: Log errors for debugging purposes
            logger.error(f"CSV generation error for user {current_user.user_id}: {str(csv_error)}")
            flash('An error occurred while formatting your book data. Please try again.', 'error')
            return redirect(url_for('profile.index'))
        
        # Generate filename using utility function
        try:
            filename = generate_csv_filename()
        except Exception as filename_error:
            # Requirement 6.3: Log errors for debugging purposes
            logger.error(f"Filename generation error for user {current_user.user_id}: {str(filename_error)}")
            flash('An error occurred while preparing the export file. Please try again.', 'error')
            return redirect(url_for('profile.index'))
        
        # Create response with appropriate headers
        try:
            response = Response(
                csv_content,
                mimetype='text/csv',
                headers={
                    'Content-Disposition': f'attachment; filename="{filename}"'
                }
            )
            
            # Log successful export
            logger.info(f"User {current_user.user_id} successfully exported {len(books)} books to CSV")
            return response
            
        except Exception as response_error:
            # Requirement 6.3: Log errors for debugging purposes
            logger.error(f"HTTP response creation error for user {current_user.user_id}: {str(response_error)}")
            flash('An error occurred while preparing the download. Please try again.', 'error')
            return redirect(url_for('profile.index'))
        
    except Exception as general_error:
        # Requirement 6.2, 6.3, 6.4: General error handling with logging and user feedback
        logger.error(f"Unexpected error during CSV export for user {current_user.user_id}: {str(general_error)}")
        flash('An unexpected error occurred while generating the CSV export. Please try again.', 'error')
        # Requirement 6.4: Return user to profile page with error notification
        return redirect(url_for('profile.index'))