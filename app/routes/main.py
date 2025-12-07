from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Booking, Club

main = Blueprint('main', __name__)

@main.route('/')
def index():
    return render_template('index.html')

@main.route('/profile')
@login_required
def profile():
    my_bookings = Booking.query.filter_by(user_id=current_user.id)\
                               .order_by(Booking.start_time.desc()).all()
    my_clubs = Club.query.filter_by(owner_id=current_user.id).all() \
                 if current_user.role == 'club_owner' else []
    return render_template('profile.html', bookings=my_bookings, clubs=my_clubs)