from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Club, PC, Booking, Rating, Review
from app import db

club_bp = Blueprint('club', __name__, url_prefix='/club')

# ——— СПИСОК ВСЕХ КЛУБОВ ———
@club_bp.route('/')
def clubs_list():
    clubs = Club.query.all()
    
    # Рассчитываем рейтинг для каждого клуба
    for club in clubs:
        ratings = [r.value for r in club.ratings]
        if ratings:
            club.avg_rating = sum(ratings) / len(ratings)
            club.ratings_count = len(ratings)
        else:
            club.avg_rating = None
            club.ratings_count = 0
    
    return render_template('club/list.html', clubs=clubs)

# ——— СОЗДАНИЕ КЛУБА (только для владельцев) ———
@club_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_club():
    if current_user.role != 'club_owner':
        flash('Только владельцы могут создавать клубы', 'danger')
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        club = Club(
            name=request.form['name'],
            address=request.form['address'],
            description=request.form['description'],
            lat=float(request.form['lat']) if request.form['lat'] else None,
            lng=float(request.form['lng']) if request.form['lng'] else None,
            owner_id=current_user.id
        )
        db.session.add(club)
        db.session.commit()
        flash('Клуб успешно создан!', 'success')
        return redirect(url_for('club.club_detail', club_id=club.id))

    return render_template('club/create.html')

# ——— СТРАНИЦА ОДНОГО КЛУБА С КАРТОЙ ———
@club_bp.route('/<int:club_id>')
def club_detail(club_id):
    from datetime import datetime
    club = Club.query.get_or_404(club_id)
    pcs = PC.query.filter_by(club_id=club_id).all()
    
    # Добавляем информацию о бронированиях для каждого ПК
    now = datetime.now()
    for pc in pcs:
        # Получаем активные бронирования (которые еще не закончились)
        active_bookings = [b for b in pc.bookings if b.end_time >= now]
        active_bookings.sort(key=lambda x: x.start_time)
        # Присваиваем как атрибут объекта (SQLAlchemy позволяет это)
        setattr(pc, 'active_bookings', active_bookings)
    
    return render_template('club/detail.html', club=club, pcs=pcs, now=now)

# ---------- ДОБАВЛЕНИЕ КОМПЬЮТЕРА (только владелец клуба) ----------
@club_bp.route('/<int:club_id>/add-pc', methods=['GET', 'POST'])
@login_required
def add_pc(club_id):
    club = Club.query.get_or_404(club_id)
    if club.owner_id != current_user.id:
        flash('Вы не владелец этого клуба!', 'danger')
        return redirect(url_for('club.club_detail', club_id=club_id))

    if request.method == 'POST':
        pc = PC(
            number=request.form['number'],
            specs=request.form['specs'],
            price_per_hour=float(request.form['price']),
            club_id=club.id
        )
        db.session.add(pc)
        db.session.commit()
        flash(f'ПК №{pc.number} успешно добавлен!', 'success')
        return redirect(url_for('club.club_detail', club_id=club_id))

    return render_template('club/add_pc.html', club=club)


# ---------- БРОНИРОВАНИЕ ПК ----------
@club_bp.route('/book/<int:pc_id>', methods=['GET', 'POST'])
@login_required
def book_pc(pc_id):
    from datetime import datetime, date
    from app.models import Booking
    
    pc = PC.query.get_or_404(pc_id)
    
    # Проверка роли
    if current_user.role != 'player':
        flash('Только игроки могут бронировать ПК', 'danger')
        return redirect(url_for('club.club_detail', club_id=pc.club_id))

    # Получаем существующие бронирования для отображения
    existing_bookings = Booking.query.filter(
        Booking.pc_id == pc_id,
        Booking.end_time >= datetime.now()
    ).order_by(Booking.start_time).all()

    if request.method == 'POST':
        start_str = request.form['date'] + ' ' + request.form['start_time']
        end_str = request.form['date'] + ' ' + request.form['end_time']
        
        try:
            start_time = datetime.strptime(start_str, '%Y-%m-%d %H:%M')
            end_time = datetime.strptime(end_str, '%Y-%m-%d %H:%M')
        except ValueError:
            flash('Неверный формат даты или времени', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка на прошлое время
        if start_time < datetime.now():
            flash('Нельзя забронировать время в прошлом!', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка корректности времени
        if start_time >= end_time:
            flash('Время окончания должно быть позже времени начала', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка пересечения броней
        conflict = Booking.query.filter(
            Booking.pc_id == pc_id,
            Booking.start_time < end_time,
            Booking.end_time > start_time
        ).first()

        if conflict:
            flash('Это время уже занято! Выберите другое время.', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())
        
        # Создание бронирования
        booking = Booking(
            user_id=current_user.id,
            pc_id=pc_id,
            club_id=pc.club_id,
            start_time=start_time,
            end_time=end_time
        )
        db.session.add(booking)
        db.session.commit()
        flash(f'ПК №{pc.number} успешно забронирован на {start_time.strftime("%d.%m.%Y %H:%M")} - {end_time.strftime("%H:%M")}!', 'success')
        return redirect(url_for('club.club_detail', club_id=pc.club_id))

    return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

# ——— ОСТАВИТЬ ОТЗЫВ И ОЦЕНКУ ———
@club_bp.route('/<int:club_id>/review', methods=['POST'])
@login_required
def leave_review(club_id):
    club = Club.query.get_or_404(club_id)
    
    try:
        rating_value = int(request.form.get('rating', 0))
        if rating_value < 1 or rating_value > 5:
            flash('Оценка должна быть от 1 до 5', 'danger')
            return redirect(url_for('club.club_detail', club_id=club_id))
    except (ValueError, TypeError):
        flash('Неверная оценка', 'danger')
        return redirect(url_for('club.club_detail', club_id=club_id))
    
    text = request.form.get('review_text', '').strip()

    # Проверяем, не оставлял ли уже оценку
    existing = Rating.query.filter_by(user_id=current_user.id, club_id=club_id).first()
    if existing:
        existing.value = rating_value
    else:
        rating = Rating(value=rating_value, user_id=current_user.id, club_id=club_id)
        db.session.add(rating)

    # Отзыв (можно оставлять много)
    if text:
        review = Review(text=text, user_id=current_user.id, club_id=club_id)
        db.session.add(review)

    db.session.commit()
    flash('Спасибо за отзыв!', 'success')
    return redirect(url_for('club.club_detail', club_id=club_id))