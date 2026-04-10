from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from datetime import time
from .models import DailySlotState, Booking

from django.db import IntegrityError

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                return redirect('dashboard')
            except IntegrityError:
                form.add_error('username', "A user with that name already exists. Please choose another.")
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def is_booking_open():
    """Check if current time is between 08:00 AM and 10:00 AM."""
    now = timezone.localtime().time()
    start_time = time(14, 0)
    end_time = time(15, 0)
    return start_time <= now <= end_time

@login_required
def dashboard_view(request):
    today = timezone.localtime().date()
    
    # Get all bookings for today
    active_bookings = Booking.objects.filter(date=today, status='Active').select_related('user')
    reserve_bookings = Booking.objects.filter(date=today, status='Reserve').select_related('user')
    
    # Check current state
    state, created = DailySlotState.objects.get_or_create(date=today)
    
    total_slots_filled = state.active_count + state.reserve_count
    slots_full = total_slots_filled >= 17
    
    # Has current user booked?
    user_booked = Booking.objects.filter(user=request.user, date=today).exists()
    
    # Time restriction
    booking_open = is_booking_open()
    
    can_book = booking_open and not slots_full and not user_booked
    
    context = {
        'active_bookings': active_bookings,
        'reserve_bookings': reserve_bookings,
        'booking_open': booking_open,
        'can_book': can_book,
        'user_booked': user_booked,
        'slots_full': slots_full,
        'active_count': state.active_count,
        'reserve_count': state.reserve_count
    }
    return render(request, 'booking/dashboard.html', context)

@login_required
def book_slot_view(request):
    if request.method != 'POST':
        return redirect('dashboard')
        
    if not is_booking_open():
        messages.error(request, "Booking is currently closed. Accessible only between 8:00 AM and 10:00 AM.")
        return redirect('dashboard')
        
    today = timezone.localtime().date()
    
    try:
        with transaction.atomic():
            # Lock the DailySlotState for today to prevent race conditions
            state, created = DailySlotState.objects.select_for_update().get_or_create(date=today)
            
            # Check if user already booked today using select_for_update to avoid double booking across transactions
            if Booking.objects.filter(user=request.user, date=today).exists():
                messages.warning(request, "You have already booked a slot for today.")
                return redirect('dashboard')
                
            if state.active_count < 12:
                # Assign Active slot
                Booking.objects.create(user=request.user, date=today, status='Active')
                state.active_count += 1
                state.save()
                messages.success(request, "Successfully booked an Active slot!")
                
            elif state.reserve_count < 5:
                # Assign Reserve slot
                Booking.objects.create(user=request.user, date=today, status='Reserve')
                state.reserve_count += 1
                state.save()
                messages.success(request, "Successfully booked a Reserve slot.")
                
            else:
                # Slots are full
                messages.error(request, "Sorry, all slots for today are full.")
                
    except Exception as e:
        messages.error(request, "An error occurred while booking. Please try again.")
        
    return redirect('dashboard')

def download_roster_pdf(request, date_str=None):
    import io
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from datetime import datetime

    if date_str:
        today = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        today = timezone.localtime().date()

    active_bookings = list(Booking.objects.filter(date=today, status='Active').select_related('user').order_by('timestamp'))
    reserve_bookings = list(Booking.objects.filter(date=today, status='Reserve').select_related('user').order_by('timestamp'))

    buffer = io.BytesIO()
    width, height = A4
    p = canvas.Canvas(buffer, pagesize=A4)
    margin = 20 * mm
    y = height - 20 * mm

    # ── Green top bar ──────────────────────────────────────
    p.setFillColorRGB(0.13, 0.77, 0.37)
    p.rect(0, height - 14 * mm, width, 14 * mm, fill=1, stroke=0)
    p.setFont("Helvetica-Bold", 10)
    p.setFillColorRGB(1, 1, 1)
    p.drawString(margin, height - 9 * mm, "NOCHAT TURF")
    y -= 16 * mm

    # ── Main title ─────────────────────────────────────────
    p.setFont("Helvetica-Bold", 24)
    p.setFillColorRGB(0, 0, 0)
    p.drawString(margin, y, "Today's Players List")
    y -= 9 * mm

    # ── Date line ──────────────────────────────────────────
    p.setFont("Helvetica", 12)
    p.setFillColorRGB(0, 0, 0)
    p.drawString(margin, y, today.strftime('%A, %B %d, %Y'))
    y -= 6 * mm

    # ── Divider ────────────────────────────────────────────
    p.setStrokeColorRGB(0.85, 0.85, 0.85)
    p.setLineWidth(0.5)
    p.line(margin, y, width - margin, y)
    y -= 10 * mm

    # ── ACTIVE PLAYERS ────────────────────────────────────
    # Dark green pill label
    p.setFillColorRGB(0.06, 0.42, 0.15)
    p.roundRect(margin, y - 1.5 * mm, 70 * mm, 8 * mm, 3, fill=1, stroke=0)
    p.setFont("Helvetica-Bold", 10)
    p.setFillColorRGB(1, 1, 1)
    p.drawString(margin + 3 * mm, y + 1.8 * mm, f"ACTIVE PLAYERS   ({len(active_bookings)}/12)")
    y -= 12 * mm

    if active_bookings:
        for idx, booking in enumerate(active_bookings, 1):
            time_str = timezone.localtime(booking.timestamp).strftime('%I:%M %p')
            if idx % 2 == 0:
                p.setFillColorRGB(0.96, 0.96, 0.96)
                p.rect(margin, y - 2 * mm, width - 2 * margin, 7 * mm, fill=1, stroke=0)
            # Number in dark green
            p.setFont("Helvetica-Bold", 10)
            p.setFillColorRGB(0.08, 0.5, 0.2)
            p.drawString(margin + 2 * mm, y + 1.5 * mm, f"{idx:02d}.")
            # Name in black
            p.setFont("Helvetica-Bold", 10)
            p.setFillColorRGB(0, 0, 0)
            p.drawString(margin + 13 * mm, y + 1.5 * mm, booking.user.username)
            # Time in dark grey, right-aligned
            p.setFont("Helvetica", 9)
            p.setFillColorRGB(0, 0, 0)
            p.drawRightString(width - margin, y + 1.5 * mm, f"Booked at {time_str}")
            y -= 7.5 * mm
    else:
        p.setFont("Helvetica", 10)
        p.setFillColorRGB(0.5, 0.5, 0.5)
        p.drawString(margin + 4 * mm, y + 1.5 * mm, "No active players booked.")
        y -= 8 * mm

    y -= 8 * mm

    # ── RESERVE PLAYERS ───────────────────────────────────
    # Dark amber/yellow pill label
    p.setFillColorRGB(0.62, 0.45, 0.0)
    p.roundRect(margin, y - 1.5 * mm, 70 * mm, 8 * mm, 3, fill=1, stroke=0)
    p.setFont("Helvetica-Bold", 10)
    p.setFillColorRGB(1, 1, 1)
    p.drawString(margin + 3 * mm, y + 1.8 * mm, f"RESERVE PLAYERS   ({len(reserve_bookings)}/5)")
    y -= 12 * mm

    if reserve_bookings:
        for idx, booking in enumerate(reserve_bookings, 1):
            time_str = timezone.localtime(booking.timestamp).strftime('%I:%M %p')
            if idx % 2 == 0:
                p.setFillColorRGB(0.96, 0.96, 0.96)
                p.rect(margin, y - 2 * mm, width - 2 * margin, 7 * mm, fill=1, stroke=0)
            # Number in amber
            p.setFont("Helvetica-Bold", 10)
            p.setFillColorRGB(0.62, 0.45, 0.0)
            p.drawString(margin + 2 * mm, y + 1.5 * mm, f"{idx:02d}.")
            # Name in black
            p.setFont("Helvetica-Bold", 10)
            p.setFillColorRGB(0, 0, 0)
            p.drawString(margin + 13 * mm, y + 1.5 * mm, booking.user.username)
            # Time in black
            p.setFont("Helvetica", 9)
            p.setFillColorRGB(0, 0, 0)
            p.drawRightString(width - margin, y + 1.5 * mm, f"Booked at {time_str}")
            y -= 7.5 * mm
    else:
        p.setFont("Helvetica", 10)
        p.setFillColorRGB(0.5, 0.5, 0.5)
        p.drawString(margin + 4 * mm, y + 1.5 * mm, "No reserve players booked.")
        y -= 8 * mm

    # ── FOOTER ─────────────────────────────────────────────
    p.setFillColorRGB(0.93, 0.93, 0.93)
    p.rect(0, 0, width, 10 * mm, fill=1, stroke=0)
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.4, 0.4, 0.4)
    generated_at = timezone.localtime().strftime('%B %d, %Y at %I:%M %p')
    p.drawString(margin, 3.5 * mm, f"Nochat Turf  ·  Generated: {generated_at}")
    p.drawRightString(width - margin, 3.5 * mm, "Internal Use Only")

    p.showPage()
    p.save()

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="turf_roster_{today}.pdf"'

    return response

@login_required
def history_view(request):
    from datetime import datetime
    selected_date = request.GET.get('date', '')
    filtered_date = None

    if selected_date:
        try:
            filtered_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
            states = DailySlotState.objects.filter(date=filtered_date).order_by('-date')
        except ValueError:
            states = DailySlotState.objects.all().order_by('-date')
    else:
        states = DailySlotState.objects.all().order_by('-date')

    return render(request, 'booking/history.html', {
        'states': states,
        'selected_date': selected_date,
        'filtered_date': filtered_date,
    })
