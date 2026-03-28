from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver          

class Hostel(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(
        blank=True, 
        null=True, 
        default="High-speed WiFi included, 24/7 Security & Maintenance"
    )
    required_points = models.IntegerField(default=10) 
    available_slots = models.IntegerField(default=10)
    
    def __str__(self):
        return f"{self.name} (Threshold: {self.required_points})"

class StudentProfile(models.Model):
    APPLICATION_STATUS = [
        ('NONE', 'None'),
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    student_id = models.CharField(max_length=20, unique=True) 
    year = models.IntegerField(default=1) 
    base_points = models.IntegerField(default=10)
    activity_points = models.IntegerField(default=0)
    
    current_hostel = models.ForeignKey(Hostel, on_delete=models.SET_NULL, null=True, blank=True, related_name='residents')
    pending_hostel = models.ForeignKey(Hostel, on_delete=models.SET_NULL, null=True, blank=True, related_name='applicants')
    
    application_status = models.CharField(
        max_length=20, 
        choices=APPLICATION_STATUS, 
        default='NONE'
    )
    
    is_housing_locked = models.BooleanField(default=False) 
    is_active = models.BooleanField(default=True) 

    @property
    def total_points(self):
        return self.base_points + self.activity_points

    def __str__(self):
        return f"{self.student_id} - Year {self.year} ({self.application_status})"

class MeritActivity(models.Model):
    title = models.CharField(max_length=200)
    reward_points = models.IntegerField(default=5)  
    base_hours = models.FloatField(default=2.0)   
    
    def __str__(self): 
        return f"{self.title} ({self.reward_points} pts / {self.base_hours}h)"

class ActivityRecord(models.Model):
    STATUS_CHOICES = [
        ('REGISTERED', 'Registered'),    
        ('PENDING', 'Pending Review'),   
        ('COMPLETED', 'Completed'),      
        ('REJECTED', 'Rejected'),        
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    activity = models.ForeignKey(MeritActivity, on_delete=models.CASCADE)
    
    proof_image = models.ImageField(upload_to='proofs/', null=True, blank=True) 
    actual_hours = models.FloatField(default=0.0) 
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='REGISTERED')
    date_created = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:
            old_record = ActivityRecord.objects.get(pk=self.pk)
            if old_record.status != 'COMPLETED' and self.status == 'COMPLETED':
                
                final_points = self.activity.reward_points
                
                if self.actual_hours > self.activity.base_hours:
                    extra_time = self.actual_hours - self.activity.base_hours
                    final_points += int(extra_time * 5) 
                
                self.student.activity_points += final_points
                self.student.save()
                
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.student_id} - {self.activity.title} ({self.status})"

class Appeal(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200) 
    content = models.TextField()
    status = models.CharField(max_length=20, default='Pending') 

    def __str__(self):
        return f"{self.student.user.username} - {self.subject}"

