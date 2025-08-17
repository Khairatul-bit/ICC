# core/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

class Course(models.Model):
    """Model representing academic courses"""
    course_id = models.AutoField(primary_key=True)
    subject = models.CharField(max_length=255)
    major = models.CharField(max_length=50)
    curriculum = models.CharField(max_length=20)
    sks = models.IntegerField(help_text="Sistem Kredit Semester")
    concentration = models.CharField(max_length=10)
    type = models.CharField(max_length=20)
    semester = models.IntegerField()

    class Meta:
        db_table = 'courses'
        managed = False
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'

    def __str__(self):
        return f"{self.subject} ({self.course_id})"


class Student(models.Model):
    """Model representing students"""
    STATUS_CHOICES = [
        ('A', 'Active'),
        ('L', 'Lulus'),
        ('D', 'Drop Out'),
        ('C', 'Cuti'),
        ('ACTIVE', 'Active'),
        ('GRADUATE', 'Graduate'),
        ('DROPOUT', 'Dropout'),
        ('INACTIVE', 'Inactive'),
    ]
    
    SESSION_CHOICES = [
        ('M', 'Morning'),
        ('A', 'Afternoon'),
        ('E', 'Evening'),
        ('REGULAR', 'Regular'),
        ('EXTENSION', 'Extension'),
        ('WEEKEND', 'Weekend'),
    ]

    student_id = models.BigIntegerField(primary_key=True)
    full_name = models.CharField(max_length=50)
    batch = models.IntegerField()
    current_status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    transfer = models.BooleanField(default=False)
    program_session = models.CharField(max_length=10, choices=SESSION_CHOICES)
    sem_start_date = models.DateField()
    sem_end_date = models.DateField()
    year_start = models.IntegerField()
    year_end = models.IntegerField()
    gpa = models.DecimalField(
        max_digits=3, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('4.00'))]
    )
    
    # ✅ Kolom baru yang ditambahkan
    faculty = models.CharField(max_length=100, null=True, blank=True)
    major = models.CharField(max_length=100, null=True, blank=True)
    cp = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'students'
        managed = False
        verbose_name = 'Student'
        verbose_name_plural = 'Students'

    def __str__(self):
        return f"{self.full_name} ({self.student_id})"
    
    @property
    def batch_year(self):
        """Ambil 4 angka pertama dari batch"""
        return str(self.batch)[:4] if self.batch else ""
    
    @property
    def semester_from_batch(self):
        """Ambil 1 angka terakhir dari batch"""
        return str(self.batch)[-1] if self.batch else ""
    
    @property
    def status_display(self):
        """Convert status code ke display name"""
        status_map = {
            'A': 'Active',
            'L': 'Lulus',
            'D': 'Drop Out',
            'C': 'Cuti',
            'ACTIVE': 'Active',
            'GRADUATE': 'Graduate',
            'DROPOUT': 'Dropout',
            'INACTIVE': 'Inactive',
        }
        return status_map.get(self.current_status, self.current_status)


class Enrollment(models.Model):
    """Model representing student course enrollments"""
    GRADE_CHOICES = [
        ('A', 'A'), ('A-', 'A-'), ('B+', 'B+'), ('B', 'B'),
        ('B-', 'B-'), ('C+', 'C+'), ('C', 'C'), ('C-', 'C-'),
        ('D+', 'D+'), ('D', 'D'), ('E', 'E'), ('F', 'F'),
    ]

    student = models.ForeignKey(
        'Student',  # ✅ Gunakan string reference
        on_delete=models.CASCADE,
        db_column='student_id'
    )
    course = models.ForeignKey(
        'Course',  # ✅ Gunakan string reference
        on_delete=models.CASCADE,
        db_column='course_id',
        null=True,
        blank=True
    )
    subject = models.CharField(max_length=255)
    grade = models.CharField(max_length=5, choices=GRADE_CHOICES)
    semester = models.IntegerField(null=True, blank=True)
    major = models.CharField(max_length=50, null=True, blank=True)
    curriculum = models.CharField(max_length=20, null=True, blank=True)
    type = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'enrollments'
        managed = False
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'

    def __str__(self):
        return f"{self.student.full_name} - {self.subject} ({self.grade})"


class Profile(models.Model):
    """Model representing user profiles for authentication"""
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=20)
    
    # ✅ FIXED - Gunakan field biasa, bukan ForeignKey dengan CASCADE
    student_id = models.BigIntegerField(unique=True)  # Tidak ada CASCADE
    
    photo_profile = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'profile'
        managed = False
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'

    def __str__(self):
        return f"Profile: {self.username}"


class ProfileAdmin(models.Model):
    """Model representing admin profiles for authentication"""
    admin_id = models.IntegerField(primary_key=True)
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=255)
    bureau = models.CharField(max_length=10, null=True, blank=True)  # Foreign key ke Bureau
    photo_profile = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        db_table = 'profile_admin'
        managed = False
        verbose_name = 'Admin Profile'
        verbose_name_plural = 'Admin Profiles'

    def __str__(self):
        return f"Admin: {self.username} ({self.admin_id})"


class Faculty(models.Model):
    """Model representing faculties and majors"""
    faculty_id = models.AutoField(primary_key=True)
    faculty_name = models.CharField(max_length=100)
    major_id = models.IntegerField()
    major_name = models.CharField(max_length=100)
    batch = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'faculty'
        verbose_name = 'Faculty'
        verbose_name_plural = 'Faculties'

    def __str__(self):
        return f"{self.faculty_name} - {self.major_name}"


# ✅ Model baru yang akan dibuat oleh Django (managed=True)
class StudentProgress(models.Model):
    """Model to track student academic progress"""
    student = models.ForeignKey('Student', on_delete=models.CASCADE)
    semester = models.IntegerField()
    total_credits = models.IntegerField(default=0)
    semester_gpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    cumulative_gpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    hard_skills_count = models.IntegerField(default=0)
    soft_skills_count = models.IntegerField(default=0)
    certificates_count = models.IntegerField(default=0)
    retake_warning_count = models.IntegerField(default=0)
    completion_percentage = models.IntegerField(default=0)
    profile_completed = models.BooleanField(default=True)
    skills_submitted = models.BooleanField(default=False)
    certificates_submitted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_progress'
        unique_together = ['student', 'semester']

    def __str__(self):
        return f"{self.student.full_name} - Semester {self.semester}"


class HardSkill(models.Model):
    """Model representing hard skills"""
    skill_id = models.IntegerField(primary_key=True)
    skill_name = models.CharField(max_length=100)
    course_id = models.IntegerField(null=True, blank=True)
    subject = models.CharField(max_length=255, null=True, blank=True)
    # ✅ Tambahkan kolom description
    description = models.CharField(max_length=1250, null=True, blank=True, default="There is no description already input")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'hardskill'
        managed = False
        verbose_name = 'Hard Skill'
        verbose_name_plural = 'Hard Skills'

    def __str__(self):
        return self.skill_name


class SoftSkill(models.Model):
    """Model representing soft skills"""
    skill_id = models.AutoField(primary_key=True)
    skill_name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'softskill'
        managed = False
        verbose_name = 'Soft Skill'
        verbose_name_plural = 'Soft Skills'

    def __str__(self):
        return self.skill_name


class StudentHardSkill(models.Model):
    """Model representing student hard skills"""
    student_id = models.BigIntegerField()  # ✅ Tidak ada ForeignKey CASCADE
    full_name = models.CharField(max_length=50)
    skill_id = models.IntegerField()
    skill_name = models.CharField(max_length=100)
    certificate = models.CharField(max_length=255, null=True, blank=True)
    certificate_title = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_hardskill'
        verbose_name = 'Student Hard Skill'
        verbose_name_plural = 'Student Hard Skills'

    def __str__(self):
        return f"{self.full_name} - {self.skill_name}"

class StudentSoftSkill(models.Model):
    """Model representing student soft skills"""
    student_id = models.BigIntegerField()  # ✅ Tidak ada ForeignKey CASCADE
    full_name = models.CharField(max_length=50)
    skill_id = models.IntegerField()
    skill_name = models.CharField(max_length=100)
    certificate = models.CharField(max_length=255, null=True, blank=True)
    certificate_title = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_softskill'
        verbose_name = 'Student Soft Skill'
        verbose_name_plural = 'Student Soft Skills'

    def __str__(self):
        return f"{self.full_name} - {self.skill_name}"
    
class Bureau(models.Model):
    """Model representing bureaus/departments"""
    bureau_id = models.CharField(max_length=10, primary_key=True)
    bureau_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bureau'
        managed = False
        verbose_name = 'Bureau'
        verbose_name_plural = 'Bureaus'

    def __str__(self):
        return f"{self.bureau_id} - {self.bureau_name}"

class JobPreference(models.Model):
    """Model representing job preferences"""
    job_id = models.AutoField(primary_key=True)
    job_name = models.CharField(max_length=255)
    major_related = models.TextField()  # JSON string of major names
    skill = models.TextField()  # JSON string of skill names  
    
    # ✅ KEEP existing fields for backward compatibility
    job_title_link = models.CharField(max_length=500, null=True, blank=True)
    company_name = models.CharField(max_length=255, null=True, blank=True)
    job_link = models.CharField(max_length=1000, null=True, blank=True)
    
    # ✅ NEW field for multiple job vacancies
    job_vacancies = models.TextField(null=True, blank=True)  # JSON array of job vacancies
    
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'job_preference'
        verbose_name = 'Job Preference'
        verbose_name_plural = 'Job Preferences'

    def __str__(self):
        return f"{self.job_name} ({self.job_id})"

# Tambahkan di core/models.py

class JobPreferenceAnalysis(models.Model):
    """Model untuk menyimpan hasil analisis job preference mahasiswa"""
    analysis_id = models.AutoField(primary_key=True)
    student_id = models.BigIntegerField()
    student_name = models.CharField(max_length=50)
    semester = models.IntegerField()
    batch = models.IntegerField()
    major = models.CharField(max_length=100)
    faculty = models.CharField(max_length=100)
    
    # Job preference selected
    job_preference_id = models.IntegerField()
    job_preference_name = models.CharField(max_length=255)
    
    # Analysis results
    compatibility_score = models.DecimalField(max_digits=5, decimal_places=2)
    prediction_result = models.CharField(max_length=10)  # 'high' or 'low'
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Detailed scoring
    skills_score = models.DecimalField(max_digits=5, decimal_places=2)
    grades_score = models.DecimalField(max_digits=5, decimal_places=2) 
    certificate_score = models.DecimalField(max_digits=5, decimal_places=2)
    gpa_bonus = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Skills analysis
    required_skills_count = models.IntegerField()
    possessed_skills_count = models.IntegerField()
    missing_skills = models.TextField()  # JSON array
    
    # Recommendations
    recommended_courses = models.TextField()  # JSON array
    recommended_certifications = models.TextField()  # JSON array
    alternative_jobs = models.TextField()  # JSON array
    
    # Metadata
    last_update = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    next_semester_subjects = models.TextField(null=True, blank=True)  # JSON array
    score_breakdown = models.TextField(null=True, blank=True)  # JSON object
    
    job_vacancy_links = models.TextField(null=True, blank=True)  # JSON field
    alternative_job_analysis = models.TextField(null=True, blank=True)  # JSON field

    class Meta:
        db_table = 'job_preference_analysis'
        
    def __str__(self):
        return f"{self.student_name} - {self.job_preference_name}"


class MLModel(models.Model):
    """Model untuk menyimpan metadata ML models"""
    model_id = models.AutoField(primary_key=True)
    model_name = models.CharField(max_length=100)
    model_version = models.CharField(max_length=20)
    model_type = models.CharField(max_length=50)
    accuracy = models.DecimalField(max_digits=5, decimal_places=4)
    precision_score = models.DecimalField(max_digits=5, decimal_places=4)
    recall_score = models.DecimalField(max_digits=5, decimal_places=4)
    f1_score = models.DecimalField(max_digits=5, decimal_places=4)
    
    # File paths
    model_file_path = models.CharField(max_length=500)
    scaler_file_path = models.CharField(max_length=500)
    pca_file_path = models.CharField(max_length=500)
    encoder_file_path = models.CharField(max_length=500, null=True, blank=True)
    
    # Training info
    training_date = models.DateTimeField(auto_now_add=True)
    training_samples = models.IntegerField()
    feature_count = models.IntegerField()
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'models'
        
    def __str__(self):
        return f"{self.model_name} v{self.model_version}"


class Company(models.Model):
    """Model representing companies"""
    company_id = models.AutoField(primary_key=True)
    company_name = models.CharField(max_length=255)
    company_email = models.EmailField(max_length=255, null=True, blank=True)
    company_address = models.TextField(null=True, blank=True)
    company_description = models.TextField(null=True, blank=True)
    company_website = models.URLField(max_length=255, null=True, blank=True)
    company_logo = models.TextField(null=True, blank=True)  # Base64 encoded image
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'company'
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'
        
    def __str__(self):
        return f"{self.company_name}"


class ProfileCompany(models.Model):
    """Model representing company profiles for authentication"""
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=255)
    company = models.ForeignKey('Company', on_delete=models.CASCADE, related_name='profiles')
    photo_profile = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'profile_company'
        verbose_name = 'Company Profile'
        verbose_name_plural = 'Company Profiles'
        
    def __str__(self):
        return f"Company: {self.username} ({self.company.company_name})"


class StudentJobPreference(models.Model):
    """Model representing student job preferences"""
    id = models.AutoField(primary_key=True)
    student = models.ForeignKey('Student', on_delete=models.CASCADE)
    job_preference = models.ForeignKey('JobPreference', on_delete=models.CASCADE)
    company = models.ForeignKey('Company', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'student_job_preference'
        verbose_name = 'Student Job Preference'
        verbose_name_plural = 'Student Job Preferences'
        unique_together = ['student', 'job_preference', 'company']
        
    def __str__(self):
        return f"{self.student.full_name} - {self.job_preference.job_name} at {self.company.company_name}"


class CertificateApproval(models.Model):
    """Model representing certificate approvals"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    id = models.AutoField(primary_key=True)
    student_id = models.BigIntegerField()
    skill_id = models.IntegerField()
    skill_type = models.CharField(max_length=10)  # 'hard' or 'soft'
    certificate = models.CharField(max_length=255)
    certificate_title = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    approved_by = models.ForeignKey('ProfileAdmin', on_delete=models.SET_NULL, null=True, blank=True)
    approval_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'certificate_approval'
        verbose_name = 'Certificate Approval'
        verbose_name_plural = 'Certificate Approvals'
        
    def __str__(self):
        return f"Certificate for Student {self.student_id} - Skill {self.skill_id} ({self.status})"
