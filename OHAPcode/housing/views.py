from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from .models import Hostel, MeritActivity, StudentProfile, Appeal, ActivityRecord
from django.db import transaction, IntegrityError
from django.contrib import messages

from django.db import transaction 

def register(request):
    error_message = None
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        student_id = request.POST.get('student_id')
        
        if form.is_valid() and student_id:
            try:
                with transaction.atomic():
                    if StudentProfile.objects.filter(student_id=student_id).exists():
                        error_message = "This Student ID is already registered."
                        return render(request, 'register.html', {'form': form, 'error_message': error_message})

                    user = form.save()
                    
                    profile, created = StudentProfile.objects.get_or_create(
                        user=user,
                        defaults={
                            'student_id': student_id,
                            'year': 1,
                            'base_points': 10,
                            'application_status': 'NONE'
                        }
                    )
                    
                    if not created:
                        profile.student_id = student_id
                        profile.save()

                messages.success(request, "Registration successful!")
                return redirect('login')
                
            except Exception as e:
                error_message = f"An unexpected error occurred: {str(e)}"
        else:
            if not student_id:
                error_message = "Student ID is required."
            else:
                error_message = form.errors.as_text()
    else:
        form = UserCreationForm()
    
    return render(request, 'register.html', {'form': form, 'error_message': error_message})
@login_required
def dashboard(request):
    try:
        student = request.user.studentprofile
        appeal_count = Appeal.objects.filter(student=student, status='Pending').count()
        context = {
            'student': student,
            'appeal_count': appeal_count,
        }
        return render(request, 'dashboard.html', context)
    except StudentProfile.DoesNotExist:
        messages.warning(request, "Admin accounts do not have a student profile.")
        return redirect('/admin/')

@login_required
def hostel_list(request):
    student = request.user.studentprofile
    hostels = Hostel.objects.all()
    
    if request.method == 'POST':
        hostel_id = request.POST.get('hostel_id')
        selected_hostel = get_object_or_404(Hostel, id=hostel_id)
        
        can_apply_status = student.application_status in ['NONE', 'REJECTED']
        points_enough = student.total_points >= selected_hostel.required_points
        has_slots = selected_hostel.available_slots > 0
        
        if points_enough and not student.is_housing_locked and can_apply_status and has_slots:
            student.pending_hostel = selected_hostel
            student.application_status = 'PENDING'
            student.is_housing_locked = True 
            student.save()
            
            selected_hostel.available_slots -= 1
            selected_hostel.save()
            
            messages.success(request, f"Application for {selected_hostel.name} submitted! Slot reserved.")
            return redirect('hostel_list')
        else:
            if not has_slots:
                messages.error(request, "This hostel is already full! No slots available.")
            elif student.is_housing_locked:
                messages.error(request, "Your account is locked due to a pending application.")
            elif not points_enough:
                messages.error(request, f"Insufficient points! You need {selected_hostel.required_points} points.")
            else:
                messages.error(request, "Application failed. Please check your status.")
                
            return redirect('hostel_list')
            
    return render(request, 'hostels.html', {'hostels': hostels, 'student': student})

@login_required
def activity_list(request):
    student = request.user.studentprofile
    activities = MeritActivity.objects.all()
    records = ActivityRecord.objects.filter(student=student)
    user_records = {r.activity_id: r for r in records}

    if request.method == 'POST':
        action = request.POST.get('action')
        activity_id = request.POST.get('activity_id')
        activity = get_object_or_404(MeritActivity, id=activity_id)

        if action == 'register':
            ActivityRecord.objects.get_or_create(
                student=student, 
                activity=activity,
                defaults={'status': 'REGISTERED'}
            )
            messages.success(request, "Registered successfully!")
        
        elif action == 'submit_proof':
            proof = request.FILES.get('proof_image')
            input_hours = request.POST.get('hours')
            
            if proof and input_hours:
                try:
                    actual_hours = float(input_hours)
                    record = ActivityRecord.objects.get(student=student, activity=activity)
                    record.proof_image = proof
                    record.actual_hours = actual_hours
                    record.status = 'PENDING'
                    record.save()  
                    messages.info(request, f"Proof for '{activity.title}' uploaded! Wait for admin approval.")
                except ValueError:
                    messages.error(request, "Please enter a valid number for hours.")
                except ActivityRecord.DoesNotExist:
                    messages.error(request, "Record not found. Please register first.")
            else:
                messages.error(request, "Please select an image and enter the activity hours.")
        
        return redirect('activity_list')

    return render(request, 'activities.html', {
        'activities': activities, 
        'student': student, 
        'user_records': user_records
    })

@login_required
def appeal_create(request):
    student = request.user.studentprofile
    if request.method == 'POST':
        subject = request.POST.get('subject')
        content = request.POST.get('content')
        Appeal.objects.create(student=student, subject=subject, content=content)
        messages.success(request, "Appeal sent.")
        return redirect('appeal_create')
    
    my_appeals = Appeal.objects.filter(student=student)
    return render(request, 'appeals.html', {'my_appeals': my_appeals, 'student': student})