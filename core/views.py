from datetime import datetime
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction, connection  # ✅ FIXED IMPORT
import json
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import base64
import uuid
import os
from django.utils import timezone
import logging
import joblib
import json
import numpy as np
from decimal import Decimal
from django.db.models import Count
from decimal import Decimal
from core.models import (
    JobPreference, JobPreferenceAnalysis, MLModel, Student, Profile, 
    ProfileAdmin, Faculty, HardSkill, SoftSkill, StudentHardSkill, 
    StudentSoftSkill, Bureau
)


# Student Login API
@csrf_exempt
@require_http_methods(["POST"])
def login_api(request):
    try:
        # Parse request data
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        # Validate input
        if not username or not password:
            return JsonResponse({'error': 'Username and password are required'}, status=400)
        
        print(f"Login attempt: {username}")
        
        # Find user by username and password
        try:
            profile = Profile.objects.get(username=username, password=password)
        except Profile.DoesNotExist:
            return JsonResponse({'error': 'Invalid username or password'}, status=401)
        
        # Get student data
        try:
            student = Student.objects.get(student_id=profile.student_id)
        except Student.DoesNotExist:
            return JsonResponse({'error': 'Student data not found'}, status=404)
        
        print(f"Found student: {student.full_name}")
        
        # Return student data for frontend
        response_data = {
            'student_id': student.student_id,
            'full_name': student.full_name,
            'username': profile.username,
            'batch': student.batch,
            'current_status': student.current_status,
            'program_session': student.program_session,
            'photo_profile': getattr(profile, 'photo_profile', '') or '',
            'type': 'student'
        }
        
        return JsonResponse(response_data)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print(f"Login error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

# Admin Login API
@csrf_exempt
@require_http_methods(["POST"])
def admin_login_api(request):
    """API endpoint untuk admin login"""
    try:
        # Parse request data
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        # Validate input
        if not username or not password:
            return JsonResponse({'error': 'Username and password are required'}, status=400)
        
        print(f"Admin login attempt: {username}")
        
        # Find admin by username and password
        try:
            admin_profile = ProfileAdmin.objects.get(username=username, password=password)
        except ProfileAdmin.DoesNotExist:
            return JsonResponse({'error': 'Invalid admin username or password'}, status=401)
        
        print(f"Found admin: {admin_profile.username}")
        
        # Return admin data for frontend
        response_data = {
            'id': admin_profile.admin_id,
            'admin_id': admin_profile.admin_id,
            'username': admin_profile.username,
            'type': 'admin',
            'bureau': getattr(admin_profile, 'bureau', '') or '',
            'photo_profile': getattr(admin_profile, 'photo_profile', '') or ''
        }
        
        return JsonResponse(response_data)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print(f"Admin login error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

# Student Data API
@csrf_exempt
@require_http_methods(["GET", "PUT"])
def student_data_api(request, student_id):
    try:
        student = Student.objects.get(student_id=student_id)
        profile = Profile.objects.get(student_id=student_id)
        
        print(f"Fetching data for student: {student.full_name}")
        
        if request.method == "GET":
            batch_str = str(student.batch)
            batch_year = batch_str[:4] if len(batch_str) >= 4 else batch_str
            semester = batch_str[-1] if len(batch_str) >= 5 else "1"
            
            status_map = {
                'A': 'Active', 'L': 'Lulus', 'D': 'Drop Out', 'C': 'Cuti',
                'ACTIVE': 'Active', 'GRADUATE': 'Graduate', 'DROPOUT': 'Dropout', 'INACTIVE': 'Inactive',
            }
            
            session_map = {
                'M': 'Morning', 'N': 'Night', 'A': 'Afternoon', 'E': 'Evening',
                'REGULAR': 'Regular', 'EXTENSION': 'Extension', 'WEEKEND': 'Weekend',
            }
            
            try:
                faculty_list = list(Faculty.objects.values('faculty_name').distinct())
                faculty_options = [{'value': f['faculty_name'], 'label': f['faculty_name']} for f in faculty_list]
            except:
                faculty_options = [
                    {'value': '003 - Computer Science', 'label': '003 - Computer Science'},
                    {'value': '002 - Engineering', 'label': '002 - Engineering'}
                ]
            
            majors = []
            if hasattr(student, 'faculty') and student.faculty:
                try:
                    major_list = Faculty.objects.filter(faculty_name=student.faculty).values('major_name').distinct()
                    majors = [{'value': m['major_name'], 'label': m['major_name']} for m in major_list]
                except:
                    majors = [
                        {'value': '242 - Information System', 'label': '242 - Information System'},
                        {'value': '241 - Computer Science', 'label': '241 - Computer Science'}
                    ]
            
            data = {
                'student': {
                    'student_name': student.full_name,
                    'student_id': str(student.student_id),
                    'batch': batch_year,
                    'semester': semester,
                    'status': status_map.get(student.current_status, student.current_status),
                    'program_session': session_map.get(student.program_session, student.program_session),
                    'enrolled_in': str(student.batch),
                    'faculty': getattr(student, 'faculty', '') or 'Not Set',  # ✅ Pastikan ini tidak kosong
                    'major': getattr(student, 'major', '') or 'Not Set',      # ✅ Pastikan ini tidak kosong
                    'cp': getattr(student, 'cp', '') or '',
                    'password': profile.password,
                    'photo_profile': getattr(profile, 'photo_profile', '') or ''
                },
                'options': {
                    'faculties': faculty_options,
                    'majors': majors
                }
            }
            
            return JsonResponse(data)
            
        elif request.method == "PUT":
            data = json.loads(request.body)
            
            if hasattr(student, 'faculty'):
                student.faculty = data.get('faculty', '')
            if hasattr(student, 'major'):
                student.major = data.get('major', '')
            if hasattr(student, 'cp'):
                student.cp = data.get('cp', '')
                
            student.save()
            
            return JsonResponse({'success': True, 'message': 'Data updated successfully'})
            
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student not found'}, status=404)
    except Profile.DoesNotExist:
        return JsonResponse({'error': 'Profile not found'}, status=404)
    except Exception as e:
        print(f"Student data API error: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


# Get Majors by Faculty API
@require_http_methods(["GET"])
def get_majors_by_faculty(request, faculty_name):
    try:
        try:
            majors = Faculty.objects.filter(faculty_name=faculty_name).values('major_name').distinct()
            major_list = [{'value': m['major_name'], 'label': m['major_name']} for m in majors]
        except:
            majors_by_faculty = {
                '003 - Computer Science': [
                    {'value': '242 - Information System', 'label': '242 - Information System'},
                    {'value': '241 - Computer Science', 'label': '241 - Computer Science'}
                ],
                '002 - Engineering': [
                    {'value': '243 - Software Engineering', 'label': '243 - Software Engineering'},
                    {'value': '244 - Computer Engineering', 'label': '244 - Computer Engineering'}
                ]
            }
            major_list = majors_by_faculty.get(faculty_name, [])
        
        return JsonResponse({'majors': major_list})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Hard Skills API
@csrf_exempt
@require_http_methods(["GET"])
def get_hardskills_api(request):
    try:
        hardskills = HardSkill.objects.values('skill_id', 'skill_name')
        hardskill_list = [{'value': h['skill_id'], 'label': h['skill_name']} for h in hardskills]
        return JsonResponse({'hardskills': hardskill_list})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Soft Skills API
@csrf_exempt
@require_http_methods(["GET"])
def get_softskills_api(request):
    try:
        softskills = SoftSkill.objects.values('skill_id', 'skill_name')
        softskill_list = [{'value': s['skill_id'], 'label': s['skill_name']} for s in softskills]
        return JsonResponse({'softskills': softskill_list})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

import logging

# Setup logging
logger = logging.getLogger(__name__)

@csrf_exempt
@require_http_methods(["POST"])
def save_student_hardskill_api(request):
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        skill_id = data.get('skill_id')
        skill_name = data.get('skill_name')
        certificate_title = data.get('certificate_title', '')
        certificate_file_data = data.get('certificate_file', '')
        
        print(f"🔄 HARDSKILL SAVE START - Student ID: {student_id}, Skill: {skill_name}")
        print(f"📝 Certificate title: {certificate_title}")
        print(f"📁 Certificate file length: {len(certificate_file_data) if certificate_file_data else 0}")
        
        with transaction.atomic():
            try:
                student = Student.objects.select_for_update().get(student_id=student_id)
                print(f"✅ Student locked: {student.full_name}")
            except Student.DoesNotExist:
                print(f"❌ Student {student_id} not found!")
                return JsonResponse({'error': 'Student not found'}, status=404)
            
            # ✅ Get existing hardskill record if exists
            existing_hardskill = StudentHardSkill.objects.filter(
                student_id=student_id,
                skill_id=skill_id
            ).first()
            
            # Initialize certificate_path properly
            certificate_path = None
            old_certificate_path = None
            
            # Keep track of old certificate for deletion if being replaced
            if existing_hardskill and existing_hardskill.certificate:
                old_certificate_path = existing_hardskill.certificate
            
            # Handle certificate upload
            if certificate_file_data and certificate_file_data.startswith('data:image'):
                try:
                    header, base64_data = certificate_file_data.split(',', 1)
                    file_data = base64.b64decode(base64_data)
                    
                    # Determine file extension
                    if 'jpeg' in header or 'jpg' in header:
                        ext = 'jpg'
                    elif 'png' in header:
                        ext = 'png'
                    else:
                        ext = 'jpg'
                    
                    # ✅ Delete old certificate file if exists
                    if old_certificate_path:
                        try:
                            full_old_path = os.path.join(settings.MEDIA_ROOT, old_certificate_path)
                            if os.path.exists(full_old_path):
                                os.remove(full_old_path)
                                print(f"🗑️ Old certificate deleted: {full_old_path}")
                            if default_storage.exists(old_certificate_path):
                                default_storage.delete(old_certificate_path)
                        except Exception as delete_error:
                            print(f"⚠️ Error deleting old certificate: {delete_error}")
                    
                    file_name = f"certificates/hardskill_{student_id}_{skill_id}_{uuid.uuid4().hex}.{ext}"
                    certificate_path = default_storage.save(file_name, ContentFile(file_data))
                    
                    # Verify file was saved
                    full_path = os.path.join(settings.MEDIA_ROOT, certificate_path)
                    print(f"✅ Certificate saved to: {full_path}")
                    print(f"📁 File exists: {os.path.exists(full_path)}")
                    print(f"📊 File size: {os.path.getsize(full_path) if os.path.exists(full_path) else 'N/A'}")
                    
                except Exception as e:
                    print(f"❌ Certificate upload failed: {e}")
                    certificate_path = None
            else:
                # ✅ If no new file uploaded, keep existing certificate path
                if existing_hardskill and existing_hardskill.certificate:
                    certificate_path = existing_hardskill.certificate
                    print(f"📁 Keeping existing certificate: {certificate_path}")
            
            # ✅ FIXED - Certificate title logic
            default_title = f"Certificate {skill_name}"
            final_certificate_title = None
            
            # Save certificate title if:
            # 1. File exists (new or existing) - use provided title or default
            # 2. Custom title provided (different from default)
            if certificate_path:
                final_certificate_title = certificate_title if certificate_title else default_title
                print(f"📝 Saving with certificate file - Title: {final_certificate_title}")
            elif certificate_title and certificate_title.strip() and certificate_title != default_title:
                final_certificate_title = certificate_title
                print(f"📝 Saving custom title only: {final_certificate_title}")
            else:
                print(f"📝 No certificate to save")
            
            # Save hardskill data
            student_hardskill, created = StudentHardSkill.objects.update_or_create(
                student_id=student_id,
                skill_id=skill_id,
                defaults={
                    'full_name': student.full_name,
                    'skill_name': skill_name,
                    'certificate': certificate_path,  # This will be None if no file
                    'certificate_title': final_certificate_title  # This will be None if no certificate
                }
            )
            
            action = "created" if created else "updated"
            print(f"✅ StudentHardSkill {action}: {student_hardskill.skill_name}")
            print(f"📁 Certificate path: {student_hardskill.certificate}")
            print(f"📝 Certificate title: {student_hardskill.certificate_title}")
            
            # Re-verify student exists
            student_recheck = Student.objects.filter(student_id=student_id).first()
            if not student_recheck:
                print(f"🚨 CRITICAL ERROR: Student {student_id} DISAPPEARED!")
                raise Exception("Student data lost during hardskill save operation")
            
            print(f"✅ HARDSKILL SAVE SUCCESS - Student {student_id} still exists")

        return JsonResponse({
            'success': True,
            'message': 'Hardskill saved successfully',
            'certificate_title': final_certificate_title,
            'certificate_path': certificate_path,  # ✅ Return path for frontend
            'has_certificate': bool(certificate_path or final_certificate_title),
            'action': action
        })
        
    except Exception as e:
        print(f"❌ HARDSKILL SAVE ERROR: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)
    
# ✅ NEW - Database Monitoring API
@csrf_exempt
@require_http_methods(["GET"])
def monitor_student_api(request, student_id):
    """API untuk monitor student data real-time"""
    try:
        with connection.cursor() as cursor:
            # Get detailed student info dengan raw SQL
            cursor.execute("""
                SELECT 
                    s.student_id,
                    s.full_name,
                    s.faculty,
                    s.major,
                    s.cp,
                    COUNT(DISTINCT sh.skill_id) as hardskill_count,
                    COUNT(DISTINCT ss.skill_id) as softskill_count,
                    p.username,
                    p.student_id as profile_student_id
                FROM students s
                LEFT JOIN student_hardskill sh ON s.student_id = sh.student_id
                LEFT JOIN student_softskill ss ON s.student_id = ss.student_id
                LEFT JOIN profile p ON s.student_id = p.student_id
                WHERE s.student_id = %s
                GROUP BY s.student_id, s.full_name, s.faculty, s.major, s.cp, p.username, p.student_id
            """, [student_id])
            
            result = cursor.fetchone()
            
        if result:
            monitor_data = {
                'student_id': result[0],
                'full_name': result[1],
                'faculty': result[2] or 'Not Set',
                'major': result[3] or 'Not Set',
                'cp': result[4] or 'Not Set',
                'hardskill_count': result[5],
                'softskill_count': result[6],
                'profile_username': result[7],
                'profile_student_id': result[8],
                'status': 'EXISTS',
                'timestamp': timezone.now().isoformat()
            }
        else:
            monitor_data = {
                'student_id': student_id,
                'status': 'NOT_FOUND',
                'timestamp': timezone.now().isoformat()
            }
        
        return JsonResponse({
            'success': True,
            'monitor_data': monitor_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

# ✅ SAME FIX for softskill
# ✅ SAME FIX for softskill
@csrf_exempt
@require_http_methods(["POST"])
def save_student_softskill_api(request):
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        skill_id = data.get('skill_id')
        skill_name = data.get('skill_name')
        certificate_title = data.get('certificate_title', '')
        certificate_file_data = data.get('certificate_file', '')
        
        print(f"🔄 SOFTSKILL SAVE START - Student ID: {student_id}, Skill: {skill_name}")
        print(f"📝 Certificate title: {certificate_title}")
        print(f"📁 Certificate file length: {len(certificate_file_data) if certificate_file_data else 0}")
        
        with transaction.atomic():
            try:
                student = Student.objects.select_for_update().get(student_id=student_id)
                print(f"✅ Student locked: {student.full_name}")
            except Student.DoesNotExist:
                print(f"❌ Student {student_id} not found!")
                return JsonResponse({'error': 'Student not found'}, status=404)
            
            # ✅ Get existing softskill record if exists
            existing_softskill = StudentSoftSkill.objects.filter(
                student_id=student_id,
                skill_id=skill_id
            ).first()
            
            # Initialize certificate_path properly
            certificate_path = None
            old_certificate_path = None
            
            # Keep track of old certificate for deletion if being replaced
            if existing_softskill and existing_softskill.certificate:
                old_certificate_path = existing_softskill.certificate
            
            # Handle certificate upload
            if certificate_file_data and certificate_file_data.startswith('data:image'):
                try:
                    header, base64_data = certificate_file_data.split(',', 1)
                    file_data = base64.b64decode(base64_data)
                    
                    # Determine file extension
                    if 'jpeg' in header or 'jpg' in header:
                        ext = 'jpg'
                    elif 'png' in header:
                        ext = 'png'
                    else:
                        ext = 'jpg'
                    
                    # ✅ Delete old certificate file if exists
                    if old_certificate_path:
                        try:
                            full_old_path = os.path.join(settings.MEDIA_ROOT, old_certificate_path)
                            if os.path.exists(full_old_path):
                                os.remove(full_old_path)
                                print(f"🗑️ Old certificate deleted: {full_old_path}")
                            if default_storage.exists(old_certificate_path):
                                default_storage.delete(old_certificate_path)
                        except Exception as delete_error:
                            print(f"⚠️ Error deleting old certificate: {delete_error}")
                    
                    file_name = f"certificates/softskill_{student_id}_{skill_id}_{uuid.uuid4().hex}.{ext}"
                    certificate_path = default_storage.save(file_name, ContentFile(file_data))
                    
                    # Verify file was saved
                    full_path = os.path.join(settings.MEDIA_ROOT, certificate_path)
                    print(f"✅ Certificate saved to: {full_path}")
                    print(f"📁 File exists: {os.path.exists(full_path)}")
                    print(f"📊 File size: {os.path.getsize(full_path) if os.path.exists(full_path) else 'N/A'}")
                    
                except Exception as e:
                    print(f"❌ Certificate upload failed: {e}")
                    certificate_path = None
            else:
                # ✅ If no new file uploaded, keep existing certificate path
                if existing_softskill and existing_softskill.certificate:
                    certificate_path = existing_softskill.certificate
                    print(f"📁 Keeping existing certificate: {certificate_path}")
            
            # ✅ FIXED - Certificate title logic
            default_title = f"Certificate {skill_name}"
            final_certificate_title = None
            
            # Save certificate title if:
            # 1. File exists (new or existing) - use provided title or default
            # 2. Custom title provided (different from default)
            if certificate_path:
                final_certificate_title = certificate_title if certificate_title else default_title
                print(f"📝 Saving with certificate file - Title: {final_certificate_title}")
            elif certificate_title and certificate_title.strip() and certificate_title != default_title:
                final_certificate_title = certificate_title
                print(f"📝 Saving custom title only: {final_certificate_title}")
            else:
                print(f"📝 No certificate to save")
            
            # Save softskill data
            student_softskill, created = StudentSoftSkill.objects.update_or_create(
                student_id=student_id,
                skill_id=skill_id,
                defaults={
                    'full_name': student.full_name,
                    'skill_name': skill_name,
                    'certificate': certificate_path,  # This will be None if no file
                    'certificate_title': final_certificate_title  # This will be None if no certificate
                }
            )
            
            action = "created" if created else "updated"
            print(f"✅ StudentSoftSkill {action}: {student_softskill.skill_name}")
            print(f"📁 Certificate path: {student_softskill.certificate}")
            print(f"📝 Certificate title: {student_softskill.certificate_title}")
            
            # Re-verify student exists
            student_recheck = Student.objects.filter(student_id=student_id).first()
            if not student_recheck:
                print(f"🚨 CRITICAL ERROR: Student {student_id} DISAPPEARED!")
                raise Exception("Student data lost during softskill save operation")
            
            print(f"✅ SOFTSKILL SAVE SUCCESS - Student {student_id} still exists")

        return JsonResponse({
            'success': True,
            'message': 'Softskill saved successfully',
            'certificate_title': final_certificate_title,
            'certificate_path': certificate_path,  # ✅ Return path for frontend
            'has_certificate': bool(certificate_path or final_certificate_title),
            'action': action
        })
        
    except Exception as e:
        print(f"❌ SOFTSKILL SAVE ERROR: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["DELETE"])
def delete_student_hardskill_api(request):
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        skill_id = data.get('skill_id')
        
        print(f"🗑️ HARDSKILL DELETE START - Student ID: {student_id}, Skill ID: {skill_id}")
        
        with transaction.atomic():
            try:
                # Find the hardskill record
                student_hardskill = StudentHardSkill.objects.get(
                    student_id=student_id,
                    skill_id=skill_id
                )
                
                skill_name = student_hardskill.skill_name
                
                # ✅ ENHANCED - Delete certificate file if exists (multiple cleanup methods)
                if student_hardskill.certificate:
                    certificate_path = student_hardskill.certificate
                    
                    # Method 1: Direct file system deletion
                    try:
                        full_path = os.path.join(settings.MEDIA_ROOT, certificate_path)
                        if os.path.exists(full_path):
                            os.remove(full_path)
                            print(f"✅ Certificate file deleted (direct): {full_path}")
                        else:
                            print(f"⚠️ Certificate file not found (direct): {full_path}")
                    except Exception as file_error:
                        print(f"❌ Error deleting certificate file (direct): {file_error}")
                    
                    # Method 2: Django storage deletion
                    try:
                        if default_storage.exists(certificate_path):
                            default_storage.delete(certificate_path)
                            print(f"✅ Certificate deleted from storage: {certificate_path}")
                        else:
                            print(f"⚠️ Certificate not found in storage: {certificate_path}")
                    except Exception as storage_error:
                        print(f"❌ Error deleting from storage: {storage_error}")
                
                # Delete the database record
                student_hardskill.delete()
                
                print(f"✅ HARDSKILL DELETE SUCCESS - {skill_name} removed for student {student_id}")
                
                return JsonResponse({
                    'success': True,
                    'message': f'Hardskill {skill_name} deleted successfully',
                    'deleted_skill': skill_name,
                    'skill_id': skill_id
                })
                
            except StudentHardSkill.DoesNotExist:
                print(f"⚠️ Hardskill not found for student {student_id}, skill {skill_id}")
                return JsonResponse({
                    'success': True,
                    'message': 'Hardskill already deleted or not found',
                    'skill_id': skill_id
                })
                
    except Exception as e:
        print(f"❌ HARDSKILL DELETE ERROR: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_student_softskill_api(request):
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        skill_id = data.get('skill_id')
        
        print(f"🗑️ SOFTSKILL DELETE START - Student ID: {student_id}, Skill ID: {skill_id}")
        
        with transaction.atomic():
            try:
                # Find the softskill record
                student_softskill = StudentSoftSkill.objects.get(
                    student_id=student_id,
                    skill_id=skill_id
                )
                
                skill_name = student_softskill.skill_name
                
                # ✅ ENHANCED - Delete certificate file if exists (multiple cleanup methods)
                if student_softskill.certificate:
                    certificate_path = student_softskill.certificate
                    
                    # Method 1: Direct file system deletion
                    try:
                        full_path = os.path.join(settings.MEDIA_ROOT, certificate_path)
                        if os.path.exists(full_path):
                            os.remove(full_path)
                            print(f"✅ Certificate file deleted (direct): {full_path}")
                        else:
                            print(f"⚠️ Certificate file not found (direct): {full_path}")
                    except Exception as file_error:
                        print(f"❌ Error deleting certificate file (direct): {file_error}")
                    
                    # Method 2: Django storage deletion
                    try:
                        if default_storage.exists(certificate_path):
                            default_storage.delete(certificate_path)
                            print(f"✅ Certificate deleted from storage: {certificate_path}")
                        else:
                            print(f"⚠️ Certificate not found in storage: {certificate_path}")
                    except Exception as storage_error:
                        print(f"❌ Error deleting from storage: {storage_error}")
                
                # Delete the database record
                student_softskill.delete()
                
                print(f"✅ SOFTSKILL DELETE SUCCESS - {skill_name} removed for student {student_id}")
                
                return JsonResponse({
                    'success': True,
                    'message': f'Softskill {skill_name} deleted successfully',
                    'deleted_skill': skill_name,
                    'skill_id': skill_id
                })
                
            except StudentSoftSkill.DoesNotExist:
                print(f"⚠️ Softskill not found for student {student_id}, skill {skill_id}")
                return JsonResponse({
                    'success': True,
                    'message': 'Softskill already deleted or not found',
                    'skill_id': skill_id
                })
                
    except Exception as e:
        print(f"❌ SOFTSKILL DELETE ERROR: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)
    
# ✅ NEW - Debug Student API
@csrf_exempt
@require_http_methods(["GET"])
def debug_student_api(request, student_id):
    """API untuk debug student data"""
    try:
        # Check student existence
        student_exists = Student.objects.filter(student_id=student_id).exists()
        
        if student_exists:
            student = Student.objects.get(student_id=student_id)
            student_data = {
                'student_id': student.student_id,
                'full_name': student.full_name,
                'faculty': getattr(student, 'faculty', '') or 'Not Set',
                'major': getattr(student, 'major', '') or 'Not Set',
                'cp': getattr(student, 'cp', '') or 'Not Set',
            }
        else:
            student_data = None
        
        # Check profile existence
        profile_exists = Profile.objects.filter(student_id=student_id).exists()
        profile_data = None
        if profile_exists:
            profile = Profile.objects.get(student_id=student_id)
            profile_data = {
                'username': profile.username,
                'student_id': profile.student_id
            }
        
        # Check hardskills
        hardskills_count = StudentHardSkill.objects.filter(student_id=student_id).count()
        
        # Check softskills
        softskills_count = StudentSoftSkill.objects.filter(student_id=student_id).count()
        
        debug_info = {
            'student_exists': student_exists,
            'student_data': student_data,
            'profile_exists': profile_exists,
            'profile_data': profile_data,
            'hardskills_count': hardskills_count,
            'softskills_count': softskills_count,
            'timestamp': timezone.now().isoformat()
        }
        
        return JsonResponse({
            'success': True,
            'debug_info': debug_info
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
@require_http_methods(["GET"])
def get_student_skills_api(request, student_id):
    try:
        # ✅ Include certificate info in the response
        hardskills = StudentHardSkill.objects.filter(student_id=student_id).values(
            'skill_id', 'skill_name', 'certificate_title', 'certificate'
        )
        
        softskills = StudentSoftSkill.objects.filter(student_id=student_id).values(
            'skill_id', 'skill_name', 'certificate_title', 'certificate'
        )
        
        # ✅ Add has_certificate logic
        hardskills_with_cert = []
        for skill in hardskills:
            default_title = f"Certificate {skill['skill_name']}"
            has_certificate = bool(
                skill['certificate'] or 
                (skill['certificate_title'] and skill['certificate_title'] != default_title)
            )
            
            hardskills_with_cert.append({
                **skill,
                'has_certificate': has_certificate,
                'certificate_path': skill['certificate']
            })
        
        softskills_with_cert = []
        for skill in softskills:
            default_title = f"Certificate {skill['skill_name']}"
            has_certificate = bool(
                skill['certificate'] or 
                (skill['certificate_title'] and skill['certificate_title'] != default_title)
            )
            
            softskills_with_cert.append({
                **skill,
                'has_certificate': has_certificate,
                'certificate_path': skill['certificate']
            })
        
        return JsonResponse({
            'hardskills': hardskills_with_cert,
            'softskills': softskills_with_cert
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# Get Student Progress API
@csrf_exempt
@require_http_methods(["GET"])
def get_student_progress_api(request, student_id):
    try:
        student = Student.objects.get(student_id=student_id)
        
        profile_completed = bool(
            getattr(student, 'faculty', '') and 
            getattr(student, 'major', '') and 
            getattr(student, 'cp', '')
        )
        
        hardskills_count = StudentHardSkill.objects.filter(student_id=student_id).count()
        softskills_count = StudentSoftSkill.objects.filter(student_id=student_id).count()
        
        certificates_count = (
            StudentHardSkill.objects.filter(
                student_id=student_id
            ).exclude(
                certificate_title__startswith='Certificate '
            ).count() +
            StudentSoftSkill.objects.filter(
                student_id=student_id
            ).exclude(
                certificate_title__startswith='Certificate '
            ).count()
        )
        
        # ✅ ADD THIS - Check if student has completed job prediction
        job_prediction_completed = JobPreferenceAnalysis.objects.filter(
            student_id=student_id
        ).exists()
        
        retake_warnings = 0
        
        return JsonResponse({
            'profile_completed': profile_completed,
            'soft_skills_submitted': softskills_count > 0,
            'hard_skills_submitted': hardskills_count > 0,
            'job_prediction_completed': job_prediction_completed,  # ✅ UPDATE THIS
            'hard_skills_count': hardskills_count,
            'soft_skills_count': softskills_count,
            'certificates_count': certificates_count,
            'retake_warnings': retake_warnings
        })
        
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Update Profile API
@csrf_exempt
@require_http_methods(["POST"])
def update_profile_api(request):
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        username = data.get('username')
        password = data.get('password')
        photo_profile = data.get('photo_profile', '')
        
        profile = Profile.objects.get(student_id=student_id)
        
        if Profile.objects.filter(username=username).exclude(student_id=student_id).exists():
            return JsonResponse({'error': 'Username already exists'}, status=400)
        
        profile.username = username
        profile.password = password
        profile.photo_profile = photo_profile
        profile.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Profile updated successfully',
            'username': profile.username,
            'photo_profile': profile.photo_profile
        })
        
    except Profile.DoesNotExist:
        return JsonResponse({'error': 'Profile not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Bureau Options API
@csrf_exempt
@require_http_methods(["GET"])
def get_bureaus_api(request):
    try:
        bureaus = Bureau.objects.values('bureau_id', 'bureau_name')
        bureau_list = [{'value': b['bureau_id'], 'label': b['bureau_name']} for b in bureaus]
        return JsonResponse({'bureaus': bureau_list})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Admin Profile API
@csrf_exempt
@require_http_methods(["GET"])
def get_admin_profile_api(request, admin_id):
    try:
        admin_profile = ProfileAdmin.objects.get(admin_id=admin_id)
        
        data = {
            'admin': {
                'admin_id': admin_profile.admin_id,
                'username': admin_profile.username,
                'password': admin_profile.password,
                'bureau': getattr(admin_profile, 'bureau', '') or '',
                'photo_profile': getattr(admin_profile, 'photo_profile', '') or ''
            }
        }
        
        return JsonResponse(data)
        
    except ProfileAdmin.DoesNotExist:
        return JsonResponse({'error': 'Admin profile not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Update Admin Profile API
@csrf_exempt
@require_http_methods(["POST"])
def update_admin_profile_api(request):
    try:
        data = json.loads(request.body)
        admin_id = data.get('admin_id')
        username = data.get('username')
        password = data.get('password')
        bureau = data.get('bureau', '')
        photo_profile = data.get('photo_profile', '')
        
        admin_profile = ProfileAdmin.objects.get(admin_id=admin_id)
        
        # Check if username already exists (exclude current admin)
        if ProfileAdmin.objects.filter(username=username).exclude(admin_id=admin_id).exists():
            return JsonResponse({'error': 'Username already exists'}, status=400)
        
        admin_profile.username = username
        admin_profile.password = password
        if hasattr(admin_profile, 'bureau'):
            admin_profile.bureau = bureau
        if hasattr(admin_profile, 'photo_profile'):
            admin_profile.photo_profile = photo_profile
        admin_profile.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Admin profile updated successfully',
            'username': admin_profile.username,
            'photo_profile': getattr(admin_profile, 'photo_profile', '') or ''
        })
        
    except ProfileAdmin.DoesNotExist:
        return JsonResponse({'error': 'Admin profile not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Bureau Name API
@csrf_exempt
@require_http_methods(["GET"])
def get_bureau_name_api(request, bureau_id):
    """API endpoint untuk mendapatkan nama bureau berdasarkan ID"""
    try:
        bureau = Bureau.objects.get(bureau_id=bureau_id)
        return JsonResponse({
            'bureau_id': bureau.bureau_id,
            'bureau_name': bureau.bureau_name
        })
    except Bureau.DoesNotExist:
        # Fallback data
        bureau_names = {
            'PU001': 'Internship and Career Center',
            'PU002': 'Lecturer of Computing'
        }
        bureau_name = bureau_names.get(bureau_id, 'Unknown Bureau')
        return JsonResponse({
            'bureau_id': bureau_id,
            'bureau_name': bureau_name
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ✅ UPDATED - Get Faculties API dengan student count
@csrf_exempt
@require_http_methods(["GET"])
def get_faculties_api(request):
    try:
        # Group faculties and majors
        faculties_data = Faculty.objects.values('faculty_name', 'major_id', 'major_name').distinct()
        
        # Group by faculty_name
        faculty_groups = {}
        for item in faculties_data:
            faculty_name = item['faculty_name']
            if faculty_name not in faculty_groups:
                faculty_groups[faculty_name] = {
                    'faculty_name': faculty_name,
                    'majors': []
                }
            
            # ✅ Count students untuk setiap major
            student_count = Student.objects.filter(
                faculty=faculty_name,
                major=item['major_name']
            ).count()
            
            faculty_groups[faculty_name]['majors'].append({
                'major_id': item['major_id'],
                'major_name': item['major_name'],
                'student_count': student_count  # ✅ Tambahkan student count
            })
        
        return JsonResponse({'faculties': list(faculty_groups.values())})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Get Students by Major API
@csrf_exempt
@require_http_methods(["POST"])
def get_students_by_major_api(request):
    """API endpoint untuk mendapatkan daftar student berdasarkan faculty dan major"""
    try:
        data = json.loads(request.body)
        faculty_name = data.get('faculty_name')
        major_name = data.get('major_name')
        
        print(f"Fetching students for faculty: {faculty_name}, major: {major_name}")
        
        # ✅ CHANGED - Query berdasarkan profile.student_id, bukan students langsung
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT
                    p.student_id,
                    s.full_name,
                    s.faculty,
                    s.major,
                    MAX(sh.created_at) as last_hardskill_update
                FROM profile p
                INNER JOIN students s ON p.student_id = s.student_id
                LEFT JOIN student_hardskill sh ON p.student_id = sh.student_id
                WHERE s.faculty = %s AND s.major = %s
                GROUP BY p.student_id, s.full_name, s.faculty, s.major
                ORDER BY s.full_name
            """, [faculty_name, major_name])
            
            results = cursor.fetchall()
        
        student_list = []
        for row in results:
            student_id = row[0]
            full_name = row[1]
            faculty = row[2]
            major = row[3]
            last_update_raw = row[4]
            
            # Format last update
            if last_update_raw:
                last_update = last_update_raw.strftime('%d %B, %Y')
            else:
                last_update = 'No updates'
            
            # Determine status
            status = 'In Progress'  # Default status
            
            student_data = {
                'student_id': str(student_id),
                'name': full_name,
                'last_update': last_update,
                'status': status,
                'faculty': faculty,
                'major': major
            }
            
            student_list.append(student_data)
        
        return JsonResponse({
            'success': True,
            'students': student_list,
            'total': len(student_list)
        })
        
    except Exception as e:
        print(f"Error fetching students by major: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# Delete Student API
@csrf_exempt
@require_http_methods(["DELETE"])
def delete_student_api(request, student_id):
    """API endpoint untuk menghapus student"""
    try:
        # Delete student dari tabel students
        student = Student.objects.get(student_id=student_id)
        student_name = student.full_name
        
        # Delete related data
        StudentHardSkill.objects.filter(student_id=student_id).delete()
        StudentSoftSkill.objects.filter(student_id=student_id).delete()
        Profile.objects.filter(student_id=student_id).delete()
        
        # Delete student
        student.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Student {student_name} deleted successfully'
        })
        
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student not found'}, status=404)
    except Exception as e:
        print(f"Error deleting student: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW APIs for Student Dashboard
@csrf_exempt
@require_http_methods(["GET"])
def get_skill_domain_stats_api(request):
    """API endpoint untuk mendapatkan statistik skill domain"""
    try:
        # Get hardskill statistics
        hardskill_stats = StudentHardSkill.objects.values('skill_name').annotate(
            student_count=Count('student_id', distinct=True)
        ).order_by('-student_count')[:10]
        
        # Get total hardskill submissions
        total_hardskill_submissions = StudentHardSkill.objects.count()
        
        # Get unique students with hardskills
        students_with_hardskills = StudentHardSkill.objects.values('student_id').distinct().count()
        
        return JsonResponse({
            'success': True,
            'data': {
                'top_skills': list(hardskill_stats),
                'total_submissions': total_hardskill_submissions,
                'students_with_skills': students_with_hardskills
            }
        })
        
    except Exception as e:
        print(f"Error fetching skill domain stats: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_job_preference_history_api(request, student_id):
    """API untuk mendapatkan history analisis job preference - FIXED VERSION"""
    try:
        print(f"📋 Fetching history for student {student_id}")
        
        # Verify student exists
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Student with ID {student_id} not found'
            }, status=404)

        # Get history
        history_records = JobPreferenceAnalysis.objects.filter(
            student_id=student_id
        ).order_by('-created_at')

        # Format history data
        history_data = []
        for record in history_records:
            try:
                history_item = {
                    'analysis_id': record.analysis_id,
                    'job_preference_name': record.job_preference_name,
                    'compatibility_score': float(record.compatibility_score),
                    'prediction_result': record.prediction_result,
                    'confidence_score': float(record.confidence_score),
                    'skills_score': float(record.skills_score),
                    'grades_score': float(record.grades_score),
                    'certificate_score': float(record.certificate_score),
                    'gpa_bonus': float(record.gpa_bonus),
                    'required_skills_count': record.required_skills_count,
                    'possessed_skills_count': record.possessed_skills_count,
                    'missing_skills': json.loads(record.missing_skills) if record.missing_skills else [],
                    'recommended_courses': json.loads(record.recommended_courses) if record.recommended_courses else [],
                    'recommended_certifications': json.loads(record.recommended_certifications) if record.recommended_certifications else [],
                    'alternative_jobs': json.loads(record.alternative_jobs) if record.alternative_jobs else [],
                    'last_update': record.last_update.strftime('%Y-%m-%d %H:%M:%S'),
                    'created_at': record.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                history_data.append(history_item)
            except Exception as e:
                print(f"⚠️ Error processing record {record.analysis_id}: {e}")
                continue

        print(f"✅ Found {len(history_data)} history records")

        return JsonResponse({
            'success': True,
            'history': history_data,
            'count': len(history_data)
        })

    except Exception as e:
        print(f"❌ Error fetching history: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Failed to fetch history: {str(e)}'
        }, status=500)

# ✅ NEW - Get Skill Domain List API
@csrf_exempt
@require_http_methods(["GET"])
def get_skill_domain_list_api(request):
    """API endpoint untuk mendapatkan daftar hardskill dari tabel hardskill"""
    try:
        # Get all hardskills with last update from created_at
        hardskills = HardSkill.objects.values(
            'skill_id',
            'skill_name',
            'created_at',
            'updated_at'
        ).order_by('-created_at')
        
        hardskill_list = []
        for skill in hardskills:
            # Format last update
            if skill['updated_at']:
                last_update = skill['updated_at'].strftime('%d %B, %Y')
            elif skill['created_at']:
                last_update = skill['created_at'].strftime('%d %B, %Y')
            else:
                last_update = 'No updates'
            
            hardskill_data = {
                'skill_id': skill['skill_id'],
                'skill_name': skill['skill_name'],
                'last_update': last_update,
                'created_at': skill['created_at'].isoformat() if skill['created_at'] else None,
                'updated_at': skill['updated_at'].isoformat() if skill['updated_at'] else None
            }
            
            hardskill_list.append(hardskill_data)
        
        return JsonResponse({
            'success': True,
            'hardskills': hardskill_list,
            'total': len(hardskill_list)
        })
        
    except Exception as e:
        print(f"Error fetching skill domain list: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW - Delete HardSkill API
@csrf_exempt
@require_http_methods(["DELETE"])
def delete_hardskill_api(request, skill_id):
    """API endpoint untuk menghapus hardskill dari tabel hardskill"""
    try:
        # Delete hardskill dari tabel hardskill
        hardskill = HardSkill.objects.get(skill_id=skill_id)
        skill_name = hardskill.skill_name
        
        # Delete related student hardskills first (optional - tergantung business logic)
        # StudentHardSkill.objects.filter(skill_id=skill_id).delete()
        
        # Delete hardskill
        hardskill.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Hard skill "{skill_name}" deleted successfully'
        })
        
    except HardSkill.DoesNotExist:
        return JsonResponse({'error': 'Hard skill not found'}, status=404)
    except Exception as e:
        print(f"Error deleting hardskill: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW - Get Courses Subjects API
@csrf_exempt
@require_http_methods(["GET"])
def get_courses_subjects_api(request):
    """API endpoint untuk mendapatkan daftar subjects dari tabel courses"""
    try:
        from core.models import Course
        
        # Get unique subjects from courses table
        subjects = Course.objects.values('course_id', 'subject').distinct().order_by('subject')
        
        subject_list = []
        for subject in subjects:
            subject_data = {
                'course_id': subject['course_id'],
                'subject': subject['subject']
            }
            subject_list.append(subject_data)
        
        return JsonResponse({
            'success': True,
            'subjects': subject_list,
            'total': len(subject_list)
        })
        
    except Exception as e:
        print(f"Error fetching courses subjects: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW - Add HardSkill API
@csrf_exempt
@require_http_methods(["POST"])
def add_hardskill_api(request):
    """API endpoint untuk menambahkan hardskill baru"""
    try:
        data = json.loads(request.body)
        skill_name = data.get('skill_name', '').strip()
        description = data.get('description', '').strip()
        related_subjects = data.get('related_subjects', [])
        
        # Validation
        if not skill_name:
            return JsonResponse({'error': 'Skill name is required'}, status=400)
        
        if len(related_subjects) < 2:
            return JsonResponse({'error': 'Please select at least 2 related subjects'}, status=400)
        
        if len(description) > 1250:
            return JsonResponse({'error': 'Description cannot exceed 1250 characters'}, status=400)
        
        # Set default description if empty
        if not description:
            description = "There is no description already input"
        
        # Get next skill_id
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT MAX(skill_id) FROM hardskill")
            max_id = cursor.fetchone()[0]
            next_skill_id = (max_id + 1) if max_id else 10001
        
        # Convert related_subjects to comma-separated string
        subjects_str = ', '.join([subject['subject'] for subject in related_subjects])
        
        # Create new hardskill
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO hardskill (skill_id, skill_name, description, subject, created_at, updated_at)
                VALUES (%s, %s, %s, %s, NOW(), NOW())
            """, [next_skill_id, skill_name, description, subjects_str])
        
        return JsonResponse({
            'success': True,
            'message': 'Success add skill domain',
            'skill_id': next_skill_id
        })
        
    except Exception as e:
        print(f"Error adding hardskill: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW - Get HardSkill Detail API
@csrf_exempt
@require_http_methods(["GET"])
def get_hardskill_detail_api(request, skill_id):
    """API endpoint untuk mendapatkan detail hardskill"""
    try:
        from django.db import connection
        
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT skill_id, skill_name, description, subject, created_at, updated_at
                FROM hardskill 
                WHERE skill_id = %s
            """, [skill_id])
            
            row = cursor.fetchone()
            
            if not row:
                return JsonResponse({'error': 'Hard skill not found'}, status=404)
            
            # Parse related subjects
            related_subjects = []
            if row[3]:  # subject column
                subjects = row[3].split(', ')
                for subject in subjects:
                    related_subjects.append({'subject': subject.strip()})
            
            hardskill_data = {
                'skill_id': row[0],
                'skill_name': row[1],
                'description': row[2] or "There is no description already input",
                'related_subjects': related_subjects,
                'created_at': row[4].isoformat() if row[4] else None,
                'updated_at': row[5].isoformat() if row[5] else None
            }
        
        return JsonResponse({
            'success': True,
            'hardskill': hardskill_data
        })
        
    except Exception as e:
        print(f"Error fetching hardskill detail: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ NEW - Update HardSkill API
@csrf_exempt
@require_http_methods(["PUT"])
def update_hardskill_api(request, skill_id):
    """API endpoint untuk mengupdate hardskill"""
    try:
        data = json.loads(request.body)
        skill_name = data.get('skill_name', '').strip()
        description = data.get('description', '').strip()
        related_subjects = data.get('related_subjects', [])
        
        # Validation
        if not skill_name:
            return JsonResponse({'error': 'Skill name is required'}, status=400)
        
        if len(related_subjects) < 2:
            return JsonResponse({'error': 'Please select at least 2 related subjects'}, status=400)
        
        if len(description) > 1250:
            return JsonResponse({'error': 'Description cannot exceed 1250 characters'}, status=400)
        
        # Set default description if empty
        if not description:
            description = "There is no description already input"
        
        # Convert related_subjects to comma-separated string
        subjects_str = ', '.join([subject['subject'] for subject in related_subjects])
        
        # Update hardskill
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE hardskill 
                SET skill_name = %s, description = %s, subject = %s, updated_at = NOW()
                WHERE skill_id = %s
            """, [skill_name, description, subjects_str, skill_id])
            
            if cursor.rowcount == 0:
                return JsonResponse({'error': 'Hard skill not found'}, status=404)
        
        return JsonResponse({
            'success': True,
            'message': 'Success update data'
        })
        
    except Exception as e:
        print(f"Error updating hardskill: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ FIXED BATCH-BASED APIs

@csrf_exempt
@require_http_methods(["GET"])
def get_skill_domain_batches_api(request):
    """API endpoint untuk mendapatkan daftar batch dari tabel courses"""
    try:
        from core.models import Course
        
        # ✅ Menggunakan Django ORM untuk menghindari syntax SQL yang tidak kompatibel
        courses = Course.objects.exclude(semester__isnull=True).values('semester', 'subject')
        
        batch_data_dict = {}
        
        for course in courses:
            semester_str = str(course['semester'])
            if len(semester_str) >= 4:
                batch = semester_str[:4]  # Extract first 4 digits as batch (contoh: 2017 dari 20171)
                
                if batch not in batch_data_dict:
                    batch_data_dict[batch] = {
                        'batch': batch,
                        'course_count': 0,
                        'subjects': set()
                    }
                
                batch_data_dict[batch]['course_count'] += 1
                batch_data_dict[batch]['subjects'].add(course['subject'])
        
        # Convert to list and format
        batch_list = []
        for batch, data in batch_data_dict.items():
            batch_data = {
                'batch': data['batch'],
                'course_count': data['course_count'],
                'subjects': list(data['subjects'])[:5]  # Convert set to list, limit to 5
            }
            batch_list.append(batch_data)
        
        # Sort by batch descending
        batch_list.sort(key=lambda x: x['batch'], reverse=True)
        
        return JsonResponse({
            'success': True,
            'batches': batch_list,
            'total': len(batch_list)
        })
        
    except Exception as e:
        print(f"Error fetching skill domain batches: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_skill_domain_list_by_batch_api(request, batch):
    """API endpoint untuk mendapatkan daftar hardskill berdasarkan batch"""
    try:
        # Get all hardskills with last update from created_at
        hardskills = HardSkill.objects.values(
            'skill_id',
            'skill_name',
            'created_at',
            'updated_at'
        ).order_by('-created_at')
        
        hardskill_list = []
        for skill in hardskills:
            # Format last update
            if skill['updated_at']:
                last_update = skill['updated_at'].strftime('%d %B, %Y')
            elif skill['created_at']:
                last_update = skill['created_at'].strftime('%d %B, %Y')
            else:
                last_update = 'No updates'
            
            hardskill_data = {
                'skill_id': skill['skill_id'],
                'skill_name': skill['skill_name'],
                'last_update': last_update,
                'created_at': skill['created_at'].isoformat() if skill['created_at'] else None,
                'updated_at': skill['updated_at'].isoformat() if skill['updated_at'] else None
            }
            
            hardskill_list.append(hardskill_data)
        
        return JsonResponse({
            'success': True,
            'hardskills': hardskill_list,
            'total': len(hardskill_list),
            'batch': batch
        })
        
    except Exception as e:
        print(f"Error fetching skill domain list by batch: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ FIXED - API yang paling penting untuk dropdown subject
@csrf_exempt
@require_http_methods(["GET"])
def get_courses_by_batch_api(request, batch):
    """API endpoint untuk mendapatkan daftar courses berdasarkan batch dengan format Subject - Semester"""
    try:
        from core.models import Course
        
        print(f"Fetching courses for batch: {batch}")
        
        # ✅ Menggunakan Django ORM untuk filter courses berdasarkan batch
        # Batch 2017 artinya semester yang dimulai dengan 2017 (20171, 20172, dll)
        batch_filter = f"{batch}%"
        
        # Filter courses where semester starts with batch (contoh: batch=2017, maka cari semester 20171, 20172, dst)
        courses = Course.objects.extra(
            where=["CAST(semester AS TEXT) LIKE %s"],
            params=[batch_filter]
        ).values('course_id', 'subject', 'semester').order_by('subject')
        
        course_list = []
        for course in courses:
            course_data = {
                'course_id': course['course_id'],
                'subject': course['subject'],
                'semester': course['semester']
            }
            course_list.append(course_data)
        
        print(f"Found {len(course_list)} courses for batch {batch}")
        
        return JsonResponse({
            'success': True,
            'courses': course_list,
            'total': len(course_list),
            'batch': batch
        })
        
    except Exception as e:
        print(f"Error fetching courses by batch: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def add_hardskill_by_batch_api(request, batch):
    """API endpoint untuk menambahkan hardskill baru berdasarkan batch"""
    try:
        data = json.loads(request.body)
        skill_name = data.get('skill_name', '').strip()
        description = data.get('description', '').strip()
        related_subjects = data.get('related_subjects', [])
        
        print(f"Adding hardskill for batch {batch}: {skill_name}")
        print(f"Related subjects: {related_subjects}")
        
        # Validation
        if not skill_name:
            return JsonResponse({'error': 'Skill name is required'}, status=400)
        
        if len(related_subjects) < 2:
            return JsonResponse({'error': 'Please select at least 2 related subjects'}, status=400)
        
        if len(description) > 1250:
            return JsonResponse({'error': 'Description cannot exceed 1250 characters'}, status=400)
        
        # Set default description if empty
        if not description:
            description = "There is no description already input"
        
        # Get next skill_id
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT MAX(skill_id) FROM hardskill")
            max_id = cursor.fetchone()[0]
            next_skill_id = (max_id + 1) if max_id else 10001
        
        # ✅ Convert related_subjects to comma-separated string with semester info
        subjects_str = ', '.join([f"{subject['subject']} - {subject['semester']}" for subject in related_subjects])
        
        print(f"Subjects string: {subjects_str}")
        
        # Create new hardskill
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO hardskill (skill_id, skill_name, description, subject, created_at, updated_at)
                VALUES (%s, %s, %s, %s, NOW(), NOW())
            """, [next_skill_id, skill_name, description, subjects_str])
        
        return JsonResponse({
            'success': True,
            'message': 'Success add skill domain',
            'skill_id': next_skill_id,
            'batch': batch
        })
        
    except Exception as e:
        print(f"Error adding hardskill by batch: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["PUT"])
def update_hardskill_by_batch_api(request, skill_id, batch):
    """API endpoint untuk mengupdate hardskill berdasarkan batch"""
    try:
        data = json.loads(request.body)
        skill_name = data.get('skill_name', '').strip()
        description = data.get('description', '').strip()
        related_subjects = data.get('related_subjects', [])
        
        print(f"Updating hardskill {skill_id} for batch {batch}: {skill_name}")
        print(f"Related subjects: {related_subjects}")
        
        # Validation
        if not skill_name:
            return JsonResponse({'error': 'Skill name is required'}, status=400)
        
        if len(related_subjects) < 2:
            return JsonResponse({'error': 'Please select at least 2 related subjects'}, status=400)
        
        if len(description) > 1250:
            return JsonResponse({'error': 'Description cannot exceed 1250 characters'}, status=400)
        
        # Set default description if empty
        if not description:
            description = "There is no description already input"
        
        # ✅ Convert related_subjects to comma-separated string with semester info
        subjects_str = ', '.join([f"{subject['subject']} - {subject['semester']}" for subject in related_subjects])
        
        print(f"Subjects string: {subjects_str}")
        
        # Update hardskill
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE hardskill 
                SET skill_name = %s, description = %s, subject = %s, updated_at = NOW()
                WHERE skill_id = %s
            """, [skill_name, description, subjects_str, skill_id])
            
            if cursor.rowcount == 0:
                return JsonResponse({'error': 'Hard skill not found'}, status=404)
        
        return JsonResponse({
            'success': True,
            'message': 'Success update data',
            'batch': batch
        })
        
    except Exception as e:
        print(f"Error updating hardskill by batch: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ JOB PREFERENCE APIs

# ✅ UPDATED - Get Job Preferences API
@csrf_exempt
@require_http_methods(["GET"])
def get_job_preferences_api(request):
    """API endpoint untuk mendapatkan daftar job preferences"""
    try:
        from core.models import JobPreference
        import json
        
        # Get all job preferences
        job_preferences = JobPreference.objects.values(
            'job_id',
            'job_name', 
            'major_related',
            'skill',
            'job_title_link',
            'company_name',
            'job_link',
            'job_vacancies',  # ✅ Add new field
            'updated_at'
        ).order_by('-updated_at')
        
        job_list = []
        for job in job_preferences:
            # Parse major_related and skill from JSON
            try:
                major_related = json.loads(job['major_related']) if job['major_related'] else []
                skills = json.loads(job['skill']) if job['skill'] else []
                
                # ✅ Parse job_vacancies from JSON
                job_vacancies = []
                if job['job_vacancies']:
                    try:
                        job_vacancies = json.loads(job['job_vacancies'])
                    except:
                        job_vacancies = []
                
                # ✅ Fallback to old single fields if no job_vacancies
                if not job_vacancies and (job['job_title_link'] or job['company_name'] or job['job_link']):
                    job_vacancies = [{
                        'job_title_link': job['job_title_link'] or '',
                        'company_name': job['company_name'] or '',
                        'job_link': job['job_link'] or ''
                    }]
                    
            except:
                major_related = []
                skills = []
                job_vacancies = []
            
            # Format last update
            if job['updated_at']:
                last_update = job['updated_at'].strftime('%d %B, %Y')
            else:
                last_update = 'No updates'
            
            job_data = {
                'job_id': job['job_id'],
                'job_name': job['job_name'],
                'major_related': major_related,
                'major_related_str': ', '.join(major_related[:2]) + ('...' if len(major_related) > 2 else ''),
                'skills': skills,
                'skills_str': ', '.join(skills[:2]) + ('...' if len(skills) > 2 else ''),
                'job_vacancies': job_vacancies,  # ✅ Include all vacancies
                'job_title_link': job_vacancies[0]['job_title_link'] if job_vacancies else '',
                'company_name': job_vacancies[0]['company_name'] if job_vacancies else '',
                'job_link': job_vacancies[0]['job_link'] if job_vacancies else '',
                'last_update': last_update,
                'updated_at': job['updated_at'].isoformat() if job['updated_at'] else None
            }
            
            job_list.append(job_data)
        
        return JsonResponse({
            'success': True,
            'jobs': job_list,
            'total': len(job_list)
        })
        
    except Exception as e:
        print(f"Error fetching job preferences: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ UPDATED - Get Job Preference Detail API
@csrf_exempt
@require_http_methods(["GET"])
def get_job_preference_detail_api(request, job_id):
    """API endpoint untuk mendapatkan detail job preference"""
    try:
        from core.models import JobPreference
        import json
        
        job = JobPreference.objects.get(job_id=job_id)
        
        # Parse JSON fields
        try:
            major_related = json.loads(job.major_related) if job.major_related else []
            skills = json.loads(job.skill) if job.skill else []
            
            # ✅ Parse multiple job_vacancies
            job_vacancies = []
            if job.job_vacancies:
                try:
                    job_vacancies = json.loads(job.job_vacancies)
                except:
                    job_vacancies = []
            
            # ✅ Fallback to old single fields if no job_vacancies
            if not job_vacancies and (job.job_title_link or job.company_name or job.job_link):
                job_vacancies = [{
                    'job_title_link': job.job_title_link or '',
                    'company_name': job.company_name or '',
                    'job_link': job.job_link or ''
                }]
                
        except:
            major_related = []
            skills = []
            job_vacancies = []
        
        job_data = {
            'job_id': job.job_id,
            'job_name': job.job_name,
            'major_related': major_related,
            'skills': skills,
            'job_vacancies': job_vacancies,  # ✅ Return all vacancies
            'job_title_link': job_vacancies[0]['job_title_link'] if job_vacancies else '',
            'company_name': job_vacancies[0]['company_name'] if job_vacancies else '',
            'job_link': job_vacancies[0]['job_link'] if job_vacancies else '',
            'updated_at': job.updated_at.isoformat() if job.updated_at else None
        }
        
        return JsonResponse({
            'success': True,
            'job': job_data
        })
        
    except JobPreference.DoesNotExist:
        return JsonResponse({'error': 'Job preference not found'}, status=404)
    except Exception as e:
        print(f"Error fetching job preference detail: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ UPDATED - Add Job Preference API
@csrf_exempt
@require_http_methods(["POST"])
def add_job_preference_api(request):
    """API endpoint untuk menambahkan job preference baru"""
    try:
        from core.models import JobPreference
        import json
        
        data = json.loads(request.body)
        job_name = data.get('job_name', '').strip()
        major_related = data.get('major_related', [])
        skills = data.get('skills', [])
        job_vacancies = data.get('job_vacancies', [])  # ✅ Get all vacancies
        
        print(f"Adding job preference: {job_name}")
        print(f"Job vacancies received: {job_vacancies}")
        
        # Validation
        if not job_name:
            return JsonResponse({'error': 'Job name is required'}, status=400)
        
        if not major_related or len(major_related) == 0:
            return JsonResponse({'error': 'Please select at least 1 major'}, status=400)
            
        if not skills or len(skills) == 0:
            return JsonResponse({'error': 'Please select at least 1 skill'}, status=400)
        
        # ✅ Save multiple job vacancies as JSON
        job_vacancies_json = json.dumps(job_vacancies) if job_vacancies else None
        
        # ✅ Keep backward compatibility with single fields
        first_vacancy = job_vacancies[0] if job_vacancies else {}
        job_title_link = first_vacancy.get('job_title_link', '')
        company_name = first_vacancy.get('company_name', '')
        job_link = first_vacancy.get('job_link', '')
        
        # Create new job preference
        job_preference = JobPreference.objects.create(
            job_name=job_name,
            major_related=json.dumps(major_related),
            skill=json.dumps(skills),
            job_vacancies=job_vacancies_json,  # ✅ Save all vacancies
            job_title_link=job_title_link,     # ✅ Keep for backward compatibility
            company_name=company_name,         # ✅ Keep for backward compatibility
            job_link=job_link                  # ✅ Keep for backward compatibility
        )
        
        print(f"Job preference created with {len(job_vacancies)} vacancies")
        
        return JsonResponse({
            'success': True,
            'message': 'Success add job preference',
            'job_id': job_preference.job_id
        })
        
    except Exception as e:
        print(f"Error adding job preference: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# ✅ UPDATED - Update Job Preference API
@csrf_exempt
@require_http_methods(["PUT"])
def update_job_preference_api(request, job_id):
    """API endpoint untuk mengupdate job preference"""
    try:
        from core.models import JobPreference
        import json
        
        data = json.loads(request.body)
        job_name = data.get('job_name', '').strip()
        major_related = data.get('major_related', [])
        skills = data.get('skills', [])
        job_vacancies = data.get('job_vacancies', [])  # ✅ Get all vacancies
        
        print(f"Updating job preference {job_id}: {job_name}")
        print(f"Job vacancies received: {job_vacancies}")
        
        # Validation
        if not job_name:
            return JsonResponse({'error': 'Job name is required'}, status=400)
        
        if not major_related or len(major_related) == 0:
            return JsonResponse({'error': 'Please select at least 1 major'}, status=400)
            
        if not skills or len(skills) == 0:
            return JsonResponse({'error': 'Please select at least 1 skill'}, status=400)
        
        # ✅ Save multiple job vacancies as JSON
        job_vacancies_json = json.dumps(job_vacancies) if job_vacancies else None
        
        # ✅ Keep backward compatibility with single fields
        first_vacancy = job_vacancies[0] if job_vacancies else {}
        job_title_link = first_vacancy.get('job_title_link', '')
        company_name = first_vacancy.get('company_name', '')
        job_link = first_vacancy.get('job_link', '')
        
        # Update job preference
        job = JobPreference.objects.get(job_id=job_id)
        job.job_name = job_name
        job.major_related = json.dumps(major_related)
        job.skill = json.dumps(skills)
        job.job_vacancies = job_vacancies_json  # ✅ Save all vacancies
        job.job_title_link = job_title_link     # ✅ Keep for backward compatibility
        job.company_name = company_name         # ✅ Keep for backward compatibility
        job.job_link = job_link                 # ✅ Keep for backward compatibility
        job.save()
        
        print(f"Job preference updated with {len(job_vacancies)} vacancies")
        
        return JsonResponse({
            'success': True,
            'message': 'Success update job preference'
        })
        
    except JobPreference.DoesNotExist:
        return JsonResponse({'error': 'Job preference not found'}, status=404)
    except Exception as e:
        print(f"Error updating job preference: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def company_login_api(request):
    """API endpoint untuk login perusahaan"""
    try:
        from core.models import ProfileCompany, Company
        import json
        
        # Parse request data
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        # Validate input
        if not username or not password:
            return JsonResponse({'error': 'Username and password are required'}, status=400)
        
        print(f"Company login attempt: {username}")
        
        try:
            profile = ProfileCompany.objects.get(username=username, password=password)
            company = profile.company
            
            print(f"Found company profile: {profile.username}")
            
            # Prepare response data
            response_data = {
                'id': profile.id,
                'username': profile.username,
                'company_id': company.company_id,
                'company_name': company.company_name,
                'company_email': company.company_email,
                'company_logo': company.company_logo,
                'type': 'company',
                'photo_profile': profile.photo_profile
            }
            
            return JsonResponse(response_data)
            
        except ProfileCompany.DoesNotExist:
            return JsonResponse({'error': 'Invalid username or password'}, status=401)
        except Company.DoesNotExist:
            return JsonResponse({'error': 'Company profile not found'}, status=404)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print(f"Error in company login: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def get_company_list_api(request):
    """API endpoint untuk mendapatkan daftar perusahaan"""
    try:
        from core.models import Company
        
        companies = Company.objects.all().order_by('company_name')
        company_list = []
        
        for company in companies:
            company_data = {
                'company_id': company.company_id,
                'company_name': company.company_name,
                'company_email': company.company_email,
                'company_website': company.company_website,
                'company_logo': company.company_logo
            }
            company_list.append(company_data)
        
        return JsonResponse({
            'success': True,
            'companies': company_list,
            'total': len(company_list)
        })
        
    except Exception as e:
        print(f"Error fetching companies: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def get_company_job_preferences_api(request, company_id):
    """API endpoint untuk mendapatkan daftar job preference dari perusahaan tertentu"""
    try:
        from core.models import JobPreference, Company
        import json
        
        company = Company.objects.get(company_id=company_id)
        
        # Get all job preferences
        job_preferences = JobPreference.objects.all().order_by('-updated_at')
        job_list = []
        
        for job in job_preferences:
            # Parse job vacancies
            job_vacancies = []
            if job.job_vacancies:
                try:
                    job_vacancies = json.loads(job.job_vacancies)
                except:
                    job_vacancies = []
            
            # Check if any vacancy is from this company
            company_vacancies = []
            for vacancy in job_vacancies:
                if vacancy.get('company_name', '').lower() == company.company_name.lower():
                    company_vacancies.append(vacancy)
            
            # Skip if no vacancies from this company
            if not company_vacancies:
                continue
            
            # Parse other fields
            try:
                major_related = json.loads(job.major_related) if job.major_related else []
                skills = json.loads(job.skill) if job.skill else []
            except:
                major_related = []
                skills = []
            
            # Format last update time
            last_update = "Just now"
            if job.updated_at:
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc)
                diff = now - job.updated_at
                
                if diff.days > 0:
                    last_update = f"{diff.days} days ago"
                elif diff.seconds >= 3600:
                    hours = diff.seconds // 3600
                    last_update = f"{hours} hours ago"
                elif diff.seconds >= 60:
                    minutes = diff.seconds // 60
                    last_update = f"{minutes} minutes ago"
                else:
                    last_update = f"{diff.seconds} seconds ago"
            
            job_data = {
                'job_id': job.job_id,
                'job_name': job.job_name,
                'major_related': major_related,
                'skills': skills,
                'job_vacancies': company_vacancies,
                'last_update': last_update,
                'updated_at': job.updated_at.isoformat() if job.updated_at else None
            }
            
            job_list.append(job_data)
        
        return JsonResponse({
            'success': True,
            'company': {
                'company_id': company.company_id,
                'company_name': company.company_name,
                'company_email': company.company_email,
                'company_website': company.company_website,
                'company_logo': company.company_logo
            },
            'jobs': job_list,
            'total': len(job_list)
        })
        
    except Company.DoesNotExist:
        return JsonResponse({'error': 'Company not found'}, status=404)
    except Exception as e:
        print(f"Error fetching company job preferences: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def get_top_students_for_job_api(request, job_id):
    """API endpoint untuk mendapatkan daftar mahasiswa dengan skor tertinggi untuk job preference tertentu"""
    try:
        from core.models import JobPreferenceAnalysis, JobPreference, StudentHardSkill, StudentSoftSkill, CertificateApproval
        import json
        
        # Get job preference
        job = JobPreference.objects.get(job_id=job_id)
        
        # Get all analyses for this job preference
        analyses = JobPreferenceAnalysis.objects.filter(
            job_preference_id=job_id
        ).order_by('-compatibility_score')
        
        # Prepare student list
        student_list = []
        for analysis in analyses:
            # Get student skills with certificates
            hard_skills = StudentHardSkill.objects.filter(student_id=analysis.student_id)
            soft_skills = StudentSoftSkill.objects.filter(student_id=analysis.student_id)
            
            # Get certificate approvals
            hard_skill_approvals = {}
            soft_skill_approvals = {}
            
            for skill in hard_skills:
                try:
                    approval = CertificateApproval.objects.get(
                        student_id=analysis.student_id,
                        skill_id=skill.skill_id,
                        skill_type='hard'
                    )
                    hard_skill_approvals[skill.skill_id] = approval.status
                except CertificateApproval.DoesNotExist:
                    # If no approval record exists, create one with PENDING status
                    if skill.certificate:
                        approval = CertificateApproval.objects.create(
                            student_id=analysis.student_id,
                            skill_id=skill.skill_id,
                            skill_type='hard',
                            certificate=skill.certificate,
                            certificate_title=skill.certificate_title,
                            status='PENDING'
                        )
                        hard_skill_approvals[skill.skill_id] = 'PENDING'
                    else:
                        hard_skill_approvals[skill.skill_id] = 'NO_CERTIFICATE'
            
            for skill in soft_skills:
                try:
                    approval = CertificateApproval.objects.get(
                        student_id=analysis.student_id,
                        skill_id=skill.skill_id,
                        skill_type='soft'
                    )
                    soft_skill_approvals[skill.skill_id] = approval.status
                except CertificateApproval.DoesNotExist:
                    # If no approval record exists, create one with PENDING status
                    if skill.certificate:
                        approval = CertificateApproval.objects.create(
                            student_id=analysis.student_id,
                            skill_id=skill.skill_id,
                            skill_type='soft',
                            certificate=skill.certificate,
                            certificate_title=skill.certificate_title,
                            status='PENDING'
                        )
                        soft_skill_approvals[skill.skill_id] = 'PENDING'
                    else:
                        soft_skill_approvals[skill.skill_id] = 'NO_CERTIFICATE'
            
            # Format skills with certificate status
            formatted_hard_skills = []
            for skill in hard_skills:
                skill_data = {
                    'skill_id': skill.skill_id,
                    'skill_name': skill.skill_name,
                    'certificate': skill.certificate,
                    'certificate_title': skill.certificate_title,
                    'certificate_status': hard_skill_approvals.get(skill.skill_id, 'NO_CERTIFICATE')
                }
                formatted_hard_skills.append(skill_data)
            
            formatted_soft_skills = []
            for skill in soft_skills:
                skill_data = {
                    'skill_id': skill.skill_id,
                    'skill_name': skill.skill_name,
                    'certificate': skill.certificate,
                    'certificate_title': skill.certificate_title,
                    'certificate_status': soft_skill_approvals.get(skill.skill_id, 'NO_CERTIFICATE')
                }
                formatted_soft_skills.append(skill_data)
            
            # Add student to list
            student_data = {
                'student_id': analysis.student_id,
                'student_name': analysis.student_name,
                'faculty': analysis.faculty,
                'major': analysis.major,
                'batch': analysis.batch,
                'semester': analysis.semester,
                'compatibility_score': float(analysis.compatibility_score),
                'prediction_result': analysis.prediction_result,
                'skills_score': float(analysis.skills_score),
                'grades_score': float(analysis.grades_score),
                'certificate_score': float(analysis.certificate_score),
                'hard_skills': formatted_hard_skills,
                'soft_skills': formatted_soft_skills,
                'contact_person': None  # Will be filled from Student model
            }
            
            # Get contact person from Student model
            try:
                from core.models import Student
                student = Student.objects.get(student_id=analysis.student_id)
                student_data['contact_person'] = student.cp
            except:
                pass
            
            student_list.append(student_data)
        
        # Parse job preference details
        try:
            major_related = json.loads(job.major_related) if job.major_related else []
            skills = json.loads(job.skill) if job.skill else []
        except:
            major_related = []
            skills = []
        
        return JsonResponse({
            'success': True,
            'job': {
                'job_id': job.job_id,
                'job_name': job.job_name,
                'major_related': major_related,
                'skills': skills
            },
            'students': student_list,
            'total': len(student_list)
        })
        
    except JobPreference.DoesNotExist:
        return JsonResponse({'error': 'Job preference not found'}, status=404)
    except Exception as e:
        print(f"Error fetching top students: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def student_select_company_job_api(request):
    """API endpoint untuk mahasiswa memilih perusahaan dan job preference"""
    try:
        from core.models import StudentJobPreference, Student, JobPreference, Company
        import json
        
        data = json.loads(request.body)
        student_id = data.get('student_id')
        job_id = data.get('job_id')
        company_id = data.get('company_id')
        
        # Validation
        if not student_id:
            return JsonResponse({'error': 'Student ID is required'}, status=400)
        
        if not job_id:
            return JsonResponse({'error': 'Job ID is required'}, status=400)
            
        if not company_id:
            return JsonResponse({'error': 'Company ID is required'}, status=400)
        
        # Get objects
        student = Student.objects.get(student_id=student_id)
        job = JobPreference.objects.get(job_id=job_id)
        company = Company.objects.get(company_id=company_id)
        
        # Create or update student job preference
        preference, created = StudentJobPreference.objects.get_or_create(
            student=student,
            job_preference=job,
            company=company
        )
        
        if created:
            message = 'Successfully selected job preference'
        else:
            preference.save()  # Update timestamp
            message = 'Successfully updated job preference selection'
        
        return JsonResponse({
            'success': True,
            'message': message,
            'preference_id': preference.id
        })
        
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student not found'}, status=404)
    except JobPreference.DoesNotExist:
        return JsonResponse({'error': 'Job preference not found'}, status=404)
    except Company.DoesNotExist:
        return JsonResponse({'error': 'Company not found'}, status=404)
    except Exception as e:
        print(f"Error selecting company job: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def get_student_selected_jobs_api(request, student_id):
    """API endpoint untuk mendapatkan daftar job preference yang dipilih mahasiswa"""
    try:
        from core.models import StudentJobPreference, Student
        
        # Get student
        student = Student.objects.get(student_id=student_id)
        
        # Get selected job preferences
        preferences = StudentJobPreference.objects.filter(
            student=student
        ).order_by('-updated_at')
        
        preference_list = []
        for pref in preferences:
            preference_data = {
                'preference_id': pref.id,
                'job_id': pref.job_preference.job_id,
                'job_name': pref.job_preference.job_name,
                'company_id': pref.company.company_id,
                'company_name': pref.company.company_name,
                'company_email': pref.company.company_email,
                'company_logo': pref.company.company_logo,
                'created_at': pref.created_at.isoformat() if pref.created_at else None,
                'updated_at': pref.updated_at.isoformat() if pref.updated_at else None
            }
            preference_list.append(preference_data)
        
        return JsonResponse({
            'success': True,
            'student': {
                'student_id': student.student_id,
                'student_name': student.full_name
            },
            'preferences': preference_list,
            'total': len(preference_list)
        })
        
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student not found'}, status=404)
    except Exception as e:
        print(f"Error fetching student selected jobs: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def approve_certificate_api(request):
    """API endpoint untuk admin menyetujui sertifikat"""
    try:
        from core.models import CertificateApproval, ProfileAdmin
        import json
        from datetime import datetime
        
        data = json.loads(request.body)
        certificate_id = data.get('certificate_id')
        admin_id = data.get('admin_id')
        status = data.get('status', 'APPROVED')  # Default to APPROVED
        
        # Validation
        if not certificate_id:
            return JsonResponse({'error': 'Certificate ID is required'}, status=400)
        
        if not admin_id:
            return JsonResponse({'error': 'Admin ID is required'}, status=400)
            
        if status not in ['APPROVED', 'REJECTED']:
            return JsonResponse({'error': 'Invalid status'}, status=400)
        
        # Get objects
        certificate = CertificateApproval.objects.get(id=certificate_id)
        admin = ProfileAdmin.objects.get(admin_id=admin_id)
        
        # Update certificate status
        certificate.status = status
        certificate.approved_by = admin
        certificate.approval_date = datetime.now()
        certificate.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Certificate {status.lower()}',
            'certificate': {
                'id': certificate.id,
                'student_id': certificate.student_id,
                'skill_id': certificate.skill_id,
                'skill_type': certificate.skill_type,
                'status': certificate.status,
                'approval_date': certificate.approval_date.isoformat() if certificate.approval_date else None
            }
        })
        
    except CertificateApproval.DoesNotExist:
        return JsonResponse({'error': 'Certificate not found'}, status=404)
    except ProfileAdmin.DoesNotExist:
        return JsonResponse({'error': 'Admin not found'}, status=404)
    except Exception as e:
        print(f"Error approving certificate: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def get_pending_certificates_api(request):
    """API endpoint untuk mendapatkan daftar sertifikat yang belum disetujui"""
    try:
        from core.models import CertificateApproval, Student
        
        # Get pending certificates
        certificates = CertificateApproval.objects.filter(status='PENDING').order_by('-created_at')
        
        certificate_list = []
        for cert in certificates:
            # Get student name
            student_name = ''
            try:
                student = Student.objects.get(student_id=cert.student_id)
                student_name = student.full_name
            except:
                pass
            
            certificate_data = {
                'id': cert.id,
                'student_id': cert.student_id,
                'student_name': student_name,
                'skill_id': cert.skill_id,
                'skill_type': cert.skill_type,
                'certificate': cert.certificate,
                'certificate_title': cert.certificate_title,
                'status': cert.status,
                'created_at': cert.created_at.isoformat() if cert.created_at else None
            }
            certificate_list.append(certificate_data)
        
        return JsonResponse({
            'success': True,
            'certificates': certificate_list,
            'total': len(certificate_list)
        })
        
    except Exception as e:
        print(f"Error fetching pending certificates: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_job_preference_api(request, job_id):
    """API endpoint untuk menghapus job preference"""
    try:
        from core.models import JobPreference
        
        job = JobPreference.objects.get(job_id=job_id)
        job_name = job.job_name
        job.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Job preference "{job_name}" deleted successfully'
        })
        
    except JobPreference.DoesNotExist:
        return JsonResponse({'error': 'Job preference not found'}, status=404)
    except Exception as e:
        print(f"Error deleting job preference: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_majors_for_job_api(request):
    """API endpoint untuk mendapatkan daftar majors untuk job preference"""
    try:
        # Get unique majors from faculty table
        majors = Faculty.objects.values('major_name').distinct().order_by('major_name')
        
        major_list = []
        for major in majors:
            major_data = {
                'value': major['major_name'],
                'label': major['major_name']
            }
            major_list.append(major_data)
        
        return JsonResponse({
            'success': True,
            'majors': major_list,
            'total': len(major_list)
        })
        
    except Exception as e:
        print(f"Error fetching majors for job: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_skills_for_job_api(request):
    """API endpoint untuk mendapatkan daftar skills untuk job preference"""
    try:
        # Get skills from hardskill table
        skills = HardSkill.objects.values('skill_id', 'skill_name').order_by('skill_name')
        
        skill_list = []
        for skill in skills:
            skill_data = {
                'value': skill['skill_name'],
                'label': skill['skill_name']
            }
            skill_list.append(skill_data)
        
        return JsonResponse({
            'success': True,
            'skills': skill_list,
            'total': len(skill_list)
        })
        
    except Exception as e:
        print(f"Error fetching skills for job: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)
# core/views.py - Update get_student_detail_api function

@csrf_exempt
@require_http_methods(["GET"])
def get_student_detail_api(request, student_id):
    """API endpoint untuk mendapatkan detail lengkap student dengan skills"""
    try:
        # ✅ CHANGED - Cek profile dulu, baru ambil student data
        profile = Profile.objects.get(student_id=student_id)
        
        # Kalau profile ada, pasti student ada (karena trigger)
        student = Student.objects.get(student_id=student_id)
        
        # Format batch info
        batch_str = str(student.batch)
        batch_year = batch_str[:4] if len(batch_str) >= 4 else batch_str
        semester = batch_str[-1] if len(batch_str) >= 5 else "1"
        
        # Status mapping
        status_map = {
            'A': 'Active', 'L': 'Lulus', 'D': 'Drop Out', 'C': 'Cuti',
            'ACTIVE': 'Active', 'GRADUATE': 'Graduate', 'DROPOUT': 'Dropout', 'INACTIVE': 'Inactive',
        }
        
        # Session mapping
        session_map = {
            'M': 'Morning', 'N': 'Night', 'A': 'Afternoon', 'E': 'Evening',
            'REGULAR': 'Regular', 'EXTENSION': 'Extension', 'WEEKEND': 'Weekend',
        }
        
        # ✅ Get student hard skills dengan certificate info
        hardskills_raw = StudentHardSkill.objects.filter(student_id=student_id).values(
            'skill_name', 'certificate_title', 'certificate'
        )
        
        hardskills = []
        for skill in hardskills_raw:
            skill_data = {
                'skill_name': skill['skill_name'],
                'certificate_path': skill['certificate'],  # ✅ Include file path
                'certificate_title': skill['certificate_title']
            }
            
            # ✅ FIXED - ONLY add certificate info if there's actual certificate file or custom title
            certificate_title = skill['certificate_title'] or ''
            certificate_file = skill['certificate'] or ''
            default_title = f"Certificate {skill['skill_name']}"
            
            # Check if user actually uploaded certificate or changed title
            if certificate_file or (certificate_title and certificate_title != default_title):
                skill_data['has_certificate'] = True
            else:
                skill_data['has_certificate'] = False
            
            hardskills.append(skill_data)
        
        # ✅ Get student soft skills dengan certificate info
        softskills_raw = StudentSoftSkill.objects.filter(student_id=student_id).values(
            'skill_name', 'certificate_title', 'certificate'
        )
        
        softskills = []
        for skill in softskills_raw:
            skill_data = {
                'skill_name': skill['skill_name'],
                'certificate_path': skill['certificate'],  # ✅ Include file path
                'certificate_title': skill['certificate_title']
            }
            
            # ✅ FIXED - ONLY add certificate info if there's actual certificate file or custom title
            certificate_title = skill['certificate_title'] or ''
            certificate_file = skill['certificate'] or ''
            default_title = f"Certificate {skill['skill_name']}"
            
            # Check if user actually uploaded certificate or changed title
            if certificate_file or (certificate_title and certificate_title != default_title):
                skill_data['has_certificate'] = True
            else:
                skill_data['has_certificate'] = False
            
            softskills.append(skill_data)
        
        # Prepare response data
        student_data = {
            'student_id': str(student.student_id),
            'student_name': student.full_name,
            'batch': batch_year,
            'semester': semester,
            'status': status_map.get(student.current_status, student.current_status),
            'enrolled_in': str(student.batch),
            'program_session': session_map.get(student.program_session, student.program_session),
            'faculty': getattr(student, 'faculty', '') or 'Not Set',
            'major': getattr(student, 'major', '') or 'Not Set',
            'cp': getattr(student, 'cp', '') or 'Not Set',
            'hardskills': hardskills,  # ✅ Updated structure
            'softskills': softskills,  # ✅ Updated structure
            'photo_profile': getattr(profile, 'photo_profile', '') or ''
        }
        
        return JsonResponse({
            'success': True,
            'student': student_data
        })
        
    except Profile.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=404)
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student data not found'}, status=404)
    except Exception as e:
        print(f"Error fetching student detail: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def verify_certificate_api(request, file_path):
    """API to verify if certificate file exists"""
    try:
        full_path = os.path.join(settings.MEDIA_ROOT, file_path)
        exists = os.path.exists(full_path)
        
        return JsonResponse({
            'exists': exists,
            'file_path': file_path,
            'full_path': full_path,
            'size': os.path.getsize(full_path) if exists else None
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Add this to your views.py for cleanup
@csrf_exempt
@require_http_methods(["POST"])
def cleanup_missing_certificates_api(request):
    """Clean up database records for missing certificate files"""
    try:
        hardskills = StudentHardSkill.objects.exclude(certificate__isnull=True).exclude(certificate='')
        cleaned_count = 0
        
        for skill in hardskills:
            if skill.certificate:
                full_path = os.path.join(settings.MEDIA_ROOT, skill.certificate)
                if not os.path.exists(full_path):
                    print(f"🧹 Cleaning missing file: {skill.certificate}")
                    skill.certificate = None
                    skill.save()
                    cleaned_count += 1
        
        return JsonResponse({
            'success': True,
            'cleaned_count': cleaned_count,
            'message': f'Cleaned {cleaned_count} missing certificate references'
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# core/views.py - UPDATED API
@csrf_exempt
@require_http_methods(["GET"])
def get_student_skills_with_grades_api(request, student_id):
    """API endpoint untuk mendapatkan hardskill student dengan grade HANYA untuk subject yang sudah di-enroll"""
    try:
        from django.db import connection
        
        # ✅ FIXED - Hanya ambil subject yang ada di enrollments (sudah ada gradenya)
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT
                    sh.skill_id,
                    sh.skill_name,
                    sh.certificate,
                    sh.certificate_title,
                    h.subject as related_subjects,
                    h.description
                FROM student_hardskill sh
                INNER JOIN hardskill h ON sh.skill_id = h.skill_id
                WHERE sh.student_id = %s
                ORDER BY sh.skill_name
            """, [student_id])
            
            skills_data = cursor.fetchall()
        
        if not skills_data:
            return JsonResponse({
                'success': True,
                'skills': [],
                'message': 'No hardskills found for this student'
            })
        
        skills_with_grades = []
        
        for skill_row in skills_data:
            skill_id = skill_row[0]
            skill_name = skill_row[1]
            certificate = skill_row[2]
            certificate_title = skill_row[3]
            related_subjects_str = skill_row[4] or ''
            description = skill_row[5] or 'No description available'
            
            # ✅ FIXED - Hanya tampilkan subject yang sudah di-enroll (ada gradenya)
            enrolled_subjects = []
            if related_subjects_str:
                subjects_list = [s.strip() for s in related_subjects_str.split(',')]
                
                # ✅ Get ONLY enrolled subjects with grades
                for subject_name in subjects_list:
                    # Clean subject name (remove semester info if exists)
                    clean_subject = subject_name.split(' - ')[0].strip()
                    
                    with connection.cursor() as cursor:
                        # ✅ IMPROVED - Lebih fleksibel dalam matching subject names
                        cursor.execute("""
                            SELECT grade, semester, major, curriculum
                            FROM enrollments 
                            WHERE student_id = %s 
                            AND (
                                LOWER(TRIM(subject)) = LOWER(TRIM(%s))
                                OR LOWER(TRIM(subject)) LIKE LOWER(TRIM(%s))
                                OR LOWER(TRIM(%s)) LIKE LOWER(TRIM(subject))
                            )
                            AND grade IS NOT NULL 
                            AND grade != ''
                            ORDER BY semester DESC
                            LIMIT 1
                        """, [student_id, clean_subject, f'%{clean_subject}%', f'%{clean_subject}%'])
                        
                        grade_result = cursor.fetchone()
                    
                    # ✅ ONLY add if student is enrolled (has valid grade)
                    if grade_result and grade_result[0]:
                        grade_info = {
                            'subject_name': clean_subject,
                            'grade': grade_result[0],
                            'semester': grade_result[1],
                            'major': grade_result[2],
                            'curriculum': grade_result[3],
                            'status': 'completed'
                        }
                        enrolled_subjects.append(grade_info)
            
            # ✅ ONLY include skills that have enrolled subjects
            if enrolled_subjects:
                # Check if has certificate
                default_title = f"Certificate {skill_name}"
                has_certificate = bool(
                    certificate or 
                    (certificate_title and certificate_title != default_title)
                )
                
                skill_data = {
                    'skill_id': skill_id,
                    'skill_name': skill_name,
                    'description': description,
                    'certificate_path': certificate,
                    'certificate_title': certificate_title,
                    'has_certificate': has_certificate,
                    'related_subjects': enrolled_subjects,  # ✅ Only enrolled subjects
                    'total_subjects': len(enrolled_subjects),
                    'completed_subjects': len(enrolled_subjects)  # All are completed since they have grades
                }
                
                skills_with_grades.append(skill_data)
        
        return JsonResponse({
            'success': True,
            'skills': skills_with_grades,
            'total_skills': len(skills_with_grades)
        })
        
    except Exception as e:
        print(f"Error fetching student skills with grades: {str(e)}")
        return JsonResponse({
            'success': False,
            'skills': [],
            'error': str(e)
        }, status=500)



# ✅ TAMBAHAN - API untuk mendapatkan detail grade history per subject
@csrf_exempt
@require_http_methods(["GET"])
def get_subject_grade_history_api(request, student_id, subject_name):
    """API untuk mendapatkan history grade student untuk subject tertentu"""
    try:
        from django.db import connection
        
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT grade, semester, major, curriculum, type
                FROM enrollments 
                WHERE student_id = %s 
                AND LOWER(TRIM(subject)) = LOWER(TRIM(%s))
                ORDER BY semester ASC
            """, [student_id, subject_name])
            
            grade_history = cursor.fetchall()
        
        history_data = []
        for row in grade_history:
            history_data.append({
                'grade': row[0],
                'semester': row[1],
                'major': row[2],
                'curriculum': row[3],
                'type': row[4]
            })
        
        return JsonResponse({
            'success': True,
            'subject_name': subject_name,
            'grade_history': history_data
        })
        
    except Exception as e:
        print(f"Error fetching grade history: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)
    
@csrf_exempt
@require_http_methods(["GET"])
def get_job_preferences_for_analysis_api(request):
    """API untuk mendapatkan job preferences untuk analysis"""
    try:
        from core.models import JobPreference
        import json
        
        job_preferences = JobPreference.objects.all().values(
            'job_id', 'job_name', 'major_related', 'skill'
        )
        
        job_list = []
        for job in job_preferences:
            try:
                major_related = json.loads(job['major_related']) if job['major_related'] else []
                skills = json.loads(job['skill']) if job['skill'] else []
                
                job_data = {
                    'job_id': job['job_id'],
                    'job_name': job['job_name'],
                    'major_related': major_related,
                    'skills': skills
                }
                job_list.append(job_data)
                
            except json.JSONDecodeError:
                continue
        
        return JsonResponse({
            'success': True,
            'jobs': job_list
        })
        
    except Exception as e:
        print(f"Error fetching job preferences for analysis: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

# core/views.py - UPDATE predict_job_preference_api function
@csrf_exempt
@require_http_methods(["POST"])
def predict_job_preference_api(request):
    """API untuk prediksi job preference dengan job vacancy links dan alternative recommendations"""
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        job_preference_id = data.get('job_preference_id')
        
        print(f"🎯 Predicting job preference for student {student_id}, job {job_preference_id}")
        
        # Get ML model
        try:
            ml_model_record = MLModel.objects.filter(
                model_name='job_preference_analyzer',
                is_active=True
            ).latest('training_date')
            print(f"✅ Found ML model: {ml_model_record.model_version}")
        except MLModel.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'ML model not found. Please train the model first.'
            }, status=404)

        # Check if model files exist
        model_files = {
            'model': ml_model_record.model_file_path,
            'scaler': ml_model_record.scaler_file_path,
            'encoder': getattr(ml_model_record, 'encoder_file_path', None) or ml_model_record.pca_file_path
        }

        missing_files = []
        for file_type, file_path in model_files.items():
            if not file_path or not os.path.exists(file_path):
                missing_files.append(f"{file_type}: {file_path or 'None'}")

        if missing_files:
            return JsonResponse({
                'success': False,
                'error': f'Model files not found: {missing_files}. Please retrain the model.'
            }, status=404)

        # Load models
        try:
            print("🔄 Loading ML models...")
            model = joblib.load(ml_model_record.model_file_path)
            scaler = joblib.load(ml_model_record.scaler_file_path)
            
            encoder_path = getattr(ml_model_record, 'encoder_file_path', None) or ml_model_record.pca_file_path
            if encoder_path and os.path.exists(encoder_path):
                encoder = joblib.load(encoder_path)
            else:
                encoder = None
                
            print("✅ Models loaded successfully")
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Failed to load ML models: {str(e)}'
            }, status=500)

        # Calculate features
        features = calculate_student_job_features(student_id, job_preference_id)
        if features is None:
            return JsonResponse({
                'success': False,
                'error': 'Failed to calculate student features'
            }, status=400)

        # Prepare feature array
        feature_array = np.array([[
            features['possessed_skills_count'],
            features['missing_skills_count'],
            features['skills_match_ratio'],
            features['certificates_count'],
            features['certificate_ratio'],
            features['grades_score'],
            features['gpa_value'],
            features['total_skills'],
            features['certified_skills'],
            features['required_skills_count']
        ]])

        # Scale features
        feature_array_scaled = scaler.transform(feature_array)

        # Make prediction
        prediction = model.predict(feature_array_scaled)[0]
        prediction_proba = model.predict_proba(feature_array_scaled)[0]

        # Convert prediction using encoder if available
        if encoder:
            try:
                prediction_label = encoder.inverse_transform([prediction])[0]
            except:
                prediction_label = 'high' if prediction == 1 else 'low'
        else:
            prediction_label = 'high' if prediction == 1 else 'low'
            
        # Calculate detailed scores
        scores = calculate_detailed_scores(features)

        if scores['composite_score'] >= 66:
            prediction_label = 'high'
        else:
            prediction_label = 'low'

        # Generate explanation
        explanation = generate_explanation(features, prediction, scores)
        
        # Generate recommendations
        recommendations = generate_recommendations(student_id, job_preference_id, features)
        
        # ✅ NEW - Get job vacancy links for selected job
        job_vacancy_links = get_job_vacancy_links(job_preference_id)
        
        # ✅ NEW - Get alternative job recommendations with detailed analysis
        alternative_job_analysis = get_alternative_job_recommendations(student_id, job_preference_id, model, scaler, encoder)
        
        # Add existing features
        next_semester_subjects = get_next_semester_subjects(student_id, features['missing_skills'])
        score_breakdown = calculate_score_breakdown(features, scores)

        # Prepare result
        result = {
            'compatibility_score': scores['composite_score'],
            'prediction_result': prediction_label,
            'confidence_score': float(max(prediction_proba)) * 100,
            'skills_score': scores['skills_score'],
            'grades_score': scores['grades_score'],
            'certificate_score': scores['certificate_score'],
            'gpa_bonus': scores['gpa_bonus'],
            'required_skills_count': features['required_skills_count'],
            'possessed_skills_count': features['possessed_skills_count'],
            'missing_skills': features['missing_skills'],
            'recommended_courses': recommendations['courses'],
            'recommended_certifications': recommendations['certifications'],
            'alternative_jobs': recommendations['alternative_jobs'],
            'explanation': explanation,
            'next_semester_subjects': next_semester_subjects,
            'score_breakdown': score_breakdown,
            'job_vacancy_links': job_vacancy_links,  # ✅ NEW
            'alternative_job_analysis': alternative_job_analysis  # ✅ NEW
        }

        # Save to database
        try:
            save_analysis_to_db(student_id, job_preference_id, result)
        except Exception as e:
            print(f"⚠️ Failed to save analysis: {e}")

        return JsonResponse({
            'success': True,
            'prediction': result
        })

    except Exception as e:
        print(f"❌ Prediction error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

# ✅ NEW FUNCTION - Get Job Vacancy Links
def get_job_vacancy_links(job_preference_id):
    """Get job vacancy links for selected job preference"""
    try:
        job = JobPreference.objects.get(job_id=job_preference_id)
        
        job_vacancies = []
        
        # Parse job_vacancies JSON if exists
        if job.job_vacancies:
            try:
                job_vacancies = json.loads(job.job_vacancies)
            except:
                job_vacancies = []
        
        # Fallback to old single fields if no job_vacancies
        if not job_vacancies and (job.job_title_link or job.company_name or job.job_link):
            job_vacancies = [{
                'job_title_link': job.job_title_link or '',
                'company_name': job.company_name or '',
                'job_link': job.job_link or ''
            }]
        
        # Format for frontend
        formatted_vacancies = []
        for i, vacancy in enumerate(job_vacancies):
            if vacancy.get('job_title_link') or vacancy.get('company_name') or vacancy.get('job_link'):
                formatted_vacancies.append({
                    'id': i + 1,
                    'job_title': vacancy.get('job_title_link', f"{job.job_name} Position"),
                    'company_name': vacancy.get('company_name', 'Company'),
                    'job_link': vacancy.get('job_link', '#'),
                    'is_valid': bool(vacancy.get('job_link') and vacancy.get('job_link') != '#')
                })
        
        return {
            'job_name': job.job_name,
            'total_vacancies': len(formatted_vacancies),
            'vacancies': formatted_vacancies
        }
        
    except JobPreference.DoesNotExist:
        return {
            'job_name': 'Unknown Job',
            'total_vacancies': 0,
            'vacancies': []
        }
    except Exception as e:
        print(f"Error getting job vacancy links: {e}")
        return {
            'job_name': 'Error',
            'total_vacancies': 0,
            'vacancies': []
        }

# ✅ NEW FUNCTION - Get Alternative Job Recommendations
def get_alternative_job_recommendations(student_id, current_job_id, model, scaler, encoder):
    """Get alternative job recommendations with detailed compatibility analysis"""
    try:
        print(f"🔍 Analyzing alternative jobs for student {student_id}")
        
        # Get all other job preferences
        other_jobs = JobPreference.objects.exclude(job_id=current_job_id)
        
        alternative_analyses = []
        
        for job in other_jobs:
            try:
                # Calculate features for this alternative job
                alt_features = calculate_student_job_features(student_id, job.job_id)
                if alt_features is None:
                    continue
                
                # Prepare feature array
                feature_array = np.array([[
                    alt_features['possessed_skills_count'],
                    alt_features['missing_skills_count'],
                    alt_features['skills_match_ratio'],
                    alt_features['certificates_count'],
                    alt_features['certificate_ratio'],
                    alt_features['grades_score'],
                    alt_features['gpa_value'],
                    alt_features['total_skills'],
                    alt_features['certified_skills'],
                    alt_features['required_skills_count']
                ]])
                
                # Scale and predict
                feature_array_scaled = scaler.transform(feature_array)
                prediction = model.predict(feature_array_scaled)[0]
                prediction_proba = model.predict_proba(feature_array_scaled)[0]
                
                # Convert prediction
                if encoder:
                    try:
                        prediction_label = encoder.inverse_transform([prediction])[0]
                    except:
                        prediction_label = 'high' if prediction == 1 else 'low'
                else:
                    prediction_label = 'high' if prediction == 1 else 'low'
                
                # Calculate scores
                alt_scores = calculate_detailed_scores(alt_features)
                
                # Get job vacancy links
                job_vacancies = get_job_vacancy_links(job.job_id)
                
                alternative_analyses.append({
                    'job_id': job.job_id,
                    'job_name': job.job_name,
                    'compatibility_score': alt_scores['composite_score'],
                    'prediction_result': prediction_label,
                    'confidence_score': float(max(prediction_proba)) * 100,
                    'skills_match_ratio': alt_features['skills_match_ratio'],
                    'possessed_skills_count': alt_features['possessed_skills_count'],
                    'required_skills_count': alt_features['required_skills_count'],
                    'missing_skills_count': alt_features['missing_skills_count'],
                    'missing_skills': alt_features['missing_skills'],
                    'skills_score': alt_scores['skills_score'],
                    'grades_score': alt_scores['grades_score'],
                    'certificate_score': alt_scores['certificate_score'],
                    'gpa_bonus': alt_scores['gpa_bonus'],
                    'job_vacancies': job_vacancies['vacancies'][:2],  # Top 2 vacancies
                    'total_vacancies': job_vacancies['total_vacancies']
                })
                
            except Exception as e:
                print(f"Error analyzing job {job.job_id}: {e}")
                continue
        
        # Sort by compatibility score (highest first)
        alternative_analyses.sort(key=lambda x: x['compatibility_score'], reverse=True)
        
        # Get top 3 alternatives
        top_alternatives = alternative_analyses[:3]
        
        # Generate recommendation message
        recommendation_message = ""
        if top_alternatives:
            best_alternative = top_alternatives[0]
            current_job = JobPreference.objects.get(job_id=current_job_id)
            
            if best_alternative['compatibility_score'] > 75:  # High compatibility threshold
                recommendation_message = f"💡 I suggest you consider '{best_alternative['job_name']}' as an alternative job preference. "
                recommendation_message += f"Based on your current skills, you have {best_alternative['possessed_skills_count']} out of {best_alternative['required_skills_count']} required skills "
                recommendation_message += f"({best_alternative['skills_match_ratio']*100:.1f}% match) for this position, "
                recommendation_message += f"giving you a {best_alternative['compatibility_score']:.1f}% compatibility score. "
                
                if best_alternative['missing_skills_count'] > 0:
                    recommendation_message += f"You only need to develop {best_alternative['missing_skills_count']} additional skills: {', '.join(best_alternative['missing_skills'][:3])}."
                else:
                    recommendation_message += "You already possess all the required skills!"
            else:
                recommendation_message = f"Based on your current skill profile, '{current_job.job_name}' appears to be a suitable choice. "
                recommendation_message += "Continue developing the missing skills to improve your compatibility."
        
        return {
            'has_better_alternatives': len([alt for alt in top_alternatives if alt['compatibility_score'] > 75]) > 0,
            'recommendation_message': recommendation_message,
            'top_alternatives': top_alternatives,
            'total_analyzed': len(alternative_analyses)
        }
        
    except Exception as e:
        print(f"Error getting alternative job recommendations: {e}")
        return {
            'has_better_alternatives': False,
            'recommendation_message': "Unable to analyze alternative job preferences at this time.",
            'top_alternatives': [],
            'total_analyzed': 0
        }

def calculate_student_job_features(student_id, job_preference_id):
    """Calculate features for student-job combination"""
    try:
        # Get job preference
        job = JobPreference.objects.get(job_id=job_preference_id)
        required_skills = json.loads(job.skill) if job.skill else []
        
        # Get student info
        student = Student.objects.get(student_id=student_id)
        
        # Get student skills
        student_skills = StudentHardSkill.objects.filter(student_id=student_id)
        student_skill_names = [skill.skill_name for skill in student_skills]
        
        # Skills analysis
        possessed_skills = [skill for skill in required_skills if skill in student_skill_names]
        missing_skills = [skill for skill in required_skills if skill not in student_skill_names]
        
        possessed_skills_count = len(possessed_skills)
        missing_skills_count = len(missing_skills)
        skills_match_ratio = possessed_skills_count / len(required_skills) if required_skills else 0
        
        # Certificate analysis
        certificates_count = 0
        for skill in student_skills:
            if skill.skill_name in required_skills:
                default_title = f"Certificate {skill.skill_name}"
                if skill.certificate or (skill.certificate_title and skill.certificate_title != default_title):
                    certificates_count += 1
        
        certificate_ratio = certificates_count / len(required_skills) if required_skills else 0
        
        # Grades analysis
        grades_score = calculate_grades_score_for_prediction(student_id, required_skills)
        
        # Total skills info
        total_skills = student_skills.count()
        certified_skills = sum(1 for skill in student_skills 
                             if skill.certificate or (skill.certificate_title and 
                             skill.certificate_title != f"Certificate {skill.skill_name}"))
        
        return {
            'possessed_skills_count': possessed_skills_count,
            'missing_skills_count': missing_skills_count,
            'skills_match_ratio': skills_match_ratio,
            'certificates_count': certificates_count,
            'certificate_ratio': certificate_ratio,
            'grades_score': grades_score,
            'gpa_value': float(student.gpa),
            'total_skills': total_skills,
            'certified_skills': certified_skills,
            'required_skills_count': len(required_skills),
            'missing_skills': missing_skills,
            'possessed_skills': possessed_skills
        }
        
    except Exception as e:
        print(f"Error calculating features: {str(e)}")
        return None

def calculate_detailed_scores(features):
    """Calculate detailed scoring breakdown"""
    skills_weight = 0.40
    grades_weight = 0.30
    certificate_weight = 0.20
    gpa_weight = 0.10
    
    # Calculate individual scores (0-100 range)
    skills_score = features['skills_match_ratio'] * 100
    grades_score = (features['grades_score'] / 4.0) * 100
    certificate_score = features['certificate_ratio'] * 100
    
    # GPA bonus
    gpa_value = features['gpa_value']
    if gpa_value >= 3.50:
        gpa_bonus = 15
    elif gpa_value >= 3.00:
        gpa_bonus = 10
    elif gpa_value >= 2.50:
        gpa_bonus = 5
    else:
        gpa_bonus = 0
    
    # Composite score
    composite_score = (
        skills_score * skills_weight +
        grades_score * grades_weight +
        certificate_score * certificate_weight +
        gpa_bonus * gpa_weight
    )
    
    return {
        'skills_score': skills_score,
        'grades_score': grades_score,
        'certificate_score': certificate_score,
        'gpa_bonus': gpa_bonus,
        'composite_score': min(composite_score, 100)
    }

def save_analysis_to_db(student_id, job_preference_id, result):
    """Save analysis result to database with new fields"""
    try:
        student = Student.objects.get(student_id=student_id)
        job = JobPreference.objects.get(job_id=job_preference_id)
        
        # Calculate semester from batch
        batch_str = str(student.batch)
        semester = batch_str[-1] if len(batch_str) >= 5 else "1"
        
        JobPreferenceAnalysis.objects.update_or_create(
            student_id=student_id,
            job_preference_id=job_preference_id,
            defaults={
                'student_name': student.full_name,
                'semester': int(semester),
                'batch': student.batch,
                'major': getattr(student, 'major', '') or 'Not Set',
                'faculty': getattr(student, 'faculty', '') or 'Not Set',
                'job_preference_name': job.job_name,
                'compatibility_score': Decimal(str(result['compatibility_score'])),
                'prediction_result': result['prediction_result'],
                'confidence_score': Decimal(str(result['confidence_score'])),
                'skills_score': Decimal(str(result['skills_score'])),
                'grades_score': Decimal(str(result['grades_score'])),
                'certificate_score': Decimal(str(result['certificate_score'])),
                'gpa_bonus': Decimal(str(result['gpa_bonus'])),
                'required_skills_count': result['required_skills_count'],
                'possessed_skills_count': result['possessed_skills_count'],
                'missing_skills': json.dumps(result['missing_skills']),
                'recommended_courses': json.dumps(result['recommended_courses']),
                'recommended_certifications': json.dumps(result['recommended_certifications']),
                'alternative_jobs': json.dumps(result['alternative_jobs']),
                'next_semester_subjects': json.dumps(result.get('next_semester_subjects', [])),
                'score_breakdown': json.dumps(result.get('score_breakdown', {})),
                # ✅ ADD these new fields
                'job_vacancy_links': json.dumps(result.get('job_vacancy_links', {})),
                'alternative_job_analysis': json.dumps(result.get('alternative_job_analysis', {}))
            }
        )

    except Exception as e:
        print(f"Error saving analysis: {e}")
        raise

# core/views.py - UPDATE check_ml_model_status_api function
@csrf_exempt
@require_http_methods(["GET"])
def check_ml_model_status_api(request):
    """API untuk check status ML model"""
    try:
        # Check if model exists in database
        try:
            ml_model_record = MLModel.objects.filter(
                model_name='job_preference_analyzer',
                is_active=True
            ).latest('training_date')
            
            model_info = {
                'model_id': ml_model_record.model_id,
                'model_version': ml_model_record.model_version,
                'accuracy': float(ml_model_record.accuracy),
                'training_date': ml_model_record.training_date.isoformat(),
                'model_file_path': ml_model_record.model_file_path,
                'scaler_file_path': ml_model_record.scaler_file_path,
                'encoder_file_path': getattr(ml_model_record, 'encoder_file_path', None)  # ✅ FIXED
            }
            
        except MLModel.DoesNotExist:
            return JsonResponse({
                'success': False,
                'status': 'MODEL_NOT_FOUND',
                'message': 'No ML model found. Please train the model first.',
                'instructions': 'Run: python etl_job_preference_analyze.py && python ml_job_preference.py'
            })
        
        # Check if model files exist
        model_files_status = {}
        files_to_check = {
            'model_file': ml_model_record.model_file_path,
            'scaler_file': ml_model_record.scaler_file_path,
            'encoder_file': getattr(ml_model_record, 'encoder_file_path', ml_model_record.pca_file_path)  # ✅ FIXED
        }
        
        all_files_exist = True
        for file_type, file_path in files_to_check.items():
            exists = file_path and os.path.exists(file_path)
            model_files_status[file_type] = {
                'path': file_path,
                'exists': exists,
                'size': os.path.getsize(file_path) if exists else None
            }
            if not exists:
                all_files_exist = False
        
        if all_files_exist:
            status = 'READY'
            message = 'ML model is ready for predictions'
        else:
            status = 'FILES_MISSING'
            message = 'ML model found in database but files are missing'
        
        return JsonResponse({
            'success': True,
            'status': status,
            'message': message,
            'model_info': model_info,
            'files_status': model_files_status
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'status': 'ERROR',
            'error': str(e)
        }, status=500)


def calculate_student_job_features(student_id, job_preference_id):
    """Calculate features untuk student-job combination"""
    try:
        # Get job preference
        job = JobPreference.objects.get(job_id=job_preference_id)
        required_skills = json.loads(job.skill) if job.skill else []
        
        # Get student info
        student = Student.objects.get(student_id=student_id)
        
        # Get student skills
        student_skills = StudentHardSkill.objects.filter(student_id=student_id)
        student_skill_names = [skill.skill_name for skill in student_skills]
        
        # Skills analysis
        possessed_skills = [skill for skill in required_skills if skill in student_skill_names]
        missing_skills = [skill for skill in required_skills if skill not in student_skill_names]
        
        possessed_skills_count = len(possessed_skills)
        missing_skills_count = len(missing_skills)
        skills_match_ratio = possessed_skills_count / len(required_skills) if required_skills else 0
        
        # Certificate analysis
        certificates_count = 0
        for skill in student_skills:
            if skill.skill_name in required_skills:
                default_title = f"Certificate {skill.skill_name}"
                if skill.certificate or (skill.certificate_title and skill.certificate_title != default_title):
                    certificates_count += 1
        
        certificate_ratio = certificates_count / len(required_skills) if required_skills else 0
        
        # Grades analysis
        grades_score = calculate_grades_score_for_prediction(student_id, required_skills)
        
        # Total skills info
        total_skills = student_skills.count()
        certified_skills = sum(1 for skill in student_skills 
                             if skill.certificate or (skill.certificate_title and 
                             skill.certificate_title != f"Certificate {skill.skill_name}"))
        
        return {
            'possessed_skills_count': possessed_skills_count,
            'missing_skills_count': missing_skills_count,
            'skills_match_ratio': skills_match_ratio,
            'certificates_count': certificates_count,
            'certificate_ratio': certificate_ratio,
            'grades_score': grades_score,
            'gpa_value': float(student.gpa),
            'total_skills': total_skills,
            'certified_skills': certified_skills,
            'required_skills_count': len(required_skills),
            'missing_skills': missing_skills,
            'possessed_skills': possessed_skills
        }
        
    except Exception as e:
        print(f"Error calculating features: {str(e)}")
        return None

def calculate_grades_score_for_prediction(student_id, required_skills):
    """Calculate grades score untuk required skills"""
    total_score = 0
    relevant_subjects = 0
    
    # Get hardskills that match required skills
    matching_hardskills = HardSkill.objects.filter(skill_name__in=required_skills)
    
    for hardskill in matching_hardskills:
        if hardskill.subject:
            subjects = [s.strip() for s in hardskill.subject.split(',')]
            
            for subject_name in subjects:
                clean_subject = subject_name.split(' - ')[0].strip()
                
                with connection.cursor() as cursor:
                    cursor.execute("""
                        SELECT grade FROM enrollments 
                        WHERE student_id = %s 
                        AND LOWER(TRIM(subject)) LIKE LOWER(TRIM(%s))
                        AND grade IS NOT NULL 
                        ORDER BY 
                            CASE grade 
                                WHEN 'A' THEN 1 WHEN 'A-' THEN 2
                                WHEN 'B+' THEN 3 WHEN 'B' THEN 4 WHEN 'B-' THEN 5
                                WHEN 'C+' THEN 6 WHEN 'C' THEN 7 WHEN 'C-' THEN 8
                                ELSE 9
                            END
                        LIMIT 1
                    """, [student_id, f'%{clean_subject}%'])
                    
                    grade_result = cursor.fetchone()
                
                if grade_result:
                    grade = grade_result[0]
                    grade_score = grade_to_numerical_score(grade)
                    
                    if grade_score > 0:
                        total_score += grade_score
                        relevant_subjects += 1
    
    return total_score / relevant_subjects if relevant_subjects > 0 else 0

def grade_to_numerical_score(grade):
    """Convert grade to numerical score"""
    grade_mapping = {
        'A': 4.0, 'A-': 3.7,
        'B+': 3.3, 'B': 3.0, 'B-': 2.7,
        'C+': 2.3, 'C': 2.0, 'C-': 1.7,
        'D+': 1.3, 'D': 1.0,
        'E': 0, 'F': 0
    }
    return grade_mapping.get(grade, 0)

def calculate_detailed_scores(features):
    """Calculate detailed scoring breakdown"""
    # Weights for scoring (dapat disesuaikan)
    skills_weight = 0.40
    grades_weight = 0.30
    certificate_weight = 0.20
    gpa_weight = 0.10
    
    # Calculate individual scores (0-100 range)
    skills_score = features['skills_match_ratio'] * 100
    grades_score = (features['grades_score'] / 4.0) * 100
    certificate_score = features['certificate_ratio'] * 100
    
    # GPA bonus
    gpa_value = features['gpa_value']
    if gpa_value >= 3.50:
        gpa_bonus = 15
    elif gpa_value >= 3.00:
        gpa_bonus = 10
    elif gpa_value >= 2.50:
        gpa_bonus = 5
    else:
        gpa_bonus = 0
    
    # Composite score
    composite_score = (
        skills_score * skills_weight +
        grades_score * grades_weight +
        certificate_score * certificate_weight +
        gpa_bonus * gpa_weight
    )
    
    return {
        'skills_score': skills_score,
        'grades_score': grades_score,
        'certificate_score': certificate_score,
        'gpa_bonus': gpa_bonus,
        'composite_score': min(composite_score, 100)  # Cap at 100
    }

def generate_explanation(features, prediction, scores):
    """Generate explanation for the prediction"""
    explanation_parts = []
    
    # Skills analysis
    skills_ratio = features['skills_match_ratio']
    if skills_ratio >= 0.8:
        explanation_parts.append(f"You possess {features['possessed_skills_count']} out of {features['required_skills_count']} required skills ({skills_ratio*100:.1f}%), which is excellent.")
    elif skills_ratio >= 0.6:
        explanation_parts.append(f"You possess {features['possessed_skills_count']} out of {features['required_skills_count']} required skills ({skills_ratio*100:.1f}%), which is good but has room for improvement.")
    else:
        explanation_parts.append(f"You possess only {features['possessed_skills_count']} out of {features['required_skills_count']} required skills ({skills_ratio*100:.1f}%), indicating significant skill gaps.")
    
    # Grades analysis
    if scores['grades_score'] >= 80:
        explanation_parts.append("Your academic performance in related subjects is excellent.")
    elif scores['grades_score'] >= 60:
        explanation_parts.append("Your academic performance in related subjects is satisfactory.")
    else:
        explanation_parts.append("Your academic performance in related subjects needs improvement.")
    
    # Certificate analysis
    if features['certificates_count'] > 0:
        explanation_parts.append(f"You have {features['certificates_count']} relevant certifications, which strengthens your profile.")
    else:
        explanation_parts.append("You currently have no certifications for the required skills.")
    
    # Final recommendation
    if prediction == 1:
        explanation_parts.append("Overall, you have a strong match for this position and should consider applying.")
    else:
        explanation_parts.append("Overall, you may want to develop additional skills before applying for this position.")
    
    return " ".join(explanation_parts)

def generate_recommendations(student_id, job_preference_id, features):
    """Generate recommendations untuk student"""
    courses = []
    certifications = []
    alternative_jobs = []
    
    # Recommend courses for missing skills
    missing_skills = features['missing_skills']
    for skill in missing_skills[:3]:  # Top 3 missing skills
        # Find courses related to this skill
        hardskill = HardSkill.objects.filter(skill_name=skill).first()
        if hardskill and hardskill.subject:
            subjects = [s.strip().split(' - ')[0] for s in hardskill.subject.split(',')]
            courses.extend(subjects[:1])  # Add first related course
    
    # Recommend certifications for possessed skills without certificates
    possessed_skills = features['possessed_skills']
    for skill in possessed_skills:
        # Check if student already has certificate for this skill
        student_skill = StudentHardSkill.objects.filter(
            student_id=student_id, 
            skill_name=skill
        ).first()
        
        if student_skill:
            default_title = f"Certificate {skill}"
            if not student_skill.certificate and (not student_skill.certificate_title or 
                                                student_skill.certificate_title == default_title):
                certifications.append(f"{skill} Certification")
    
    # Find alternative jobs based on possessed skills
    try:
        # Get jobs that match student's possessed skills
        all_jobs = JobPreference.objects.exclude(job_id=job_preference_id)
        
        for job in all_jobs[:3]:  # Top 3 alternatives
            job_skills = json.loads(job.skill) if job.skill else []
            match_count = sum(1 for skill in job_skills if skill in possessed_skills)
            
            if match_count > 0:
                match_ratio = match_count / len(job_skills) if job_skills else 0
                if match_ratio >= 0.5:  # At least 50% match
                    alternative_jobs.append(job.job_name)
                    
    except Exception as e:
        print(f"Error generating alternative jobs: {e}")
    
    return {
        'courses': courses[:5],  # Top 5 courses
        'certifications': certifications[:5],  # Top 5 certifications
        'alternative_jobs': alternative_jobs[:3]  # Top 3 alternative jobs
    }

def get_next_semester_subjects(student_id, missing_skills):
    """Generate next semester subject suggestions based on missing skills"""
    try:
        from django.db import connection
        
        suggestions = []
        
        # Get student's current semester
        student = Student.objects.get(student_id=student_id)
        current_batch = str(student.batch)
        current_semester = int(current_batch[-1]) if len(current_batch) >= 5 else 1
        next_semester = current_semester + 1
        
        # Find subjects related to missing skills for next semester
        for skill in missing_skills[:5]:  # Top 5 missing skills
            hardskill = HardSkill.objects.filter(skill_name=skill).first()
            if hardskill and hardskill.subject:
                subjects = [s.strip() for s in hardskill.subject.split(',')]
                
                for subject_info in subjects:
                    subject_name = subject_info.split(' - ')[0].strip()
                    
                    # Check if this subject is available in next semester
                    with connection.cursor() as cursor:
                        cursor.execute("""
                            SELECT DISTINCT c.subject, c.semester, c.major
                            FROM courses c
                            WHERE LOWER(c.subject) LIKE LOWER(%s)
                            AND c.semester LIKE %s
                            LIMIT 1
                        """, [f'%{subject_name}%', f'%{next_semester}'])
                        
                        result = cursor.fetchone()
                        
                        if result:
                            # Check student's current grade in this subject
                            cursor.execute("""
                                SELECT grade FROM enrollments 
                                WHERE student_id = %s 
                                AND LOWER(TRIM(subject)) LIKE LOWER(%s)
                                ORDER BY semester DESC
                                LIMIT 1
                            """, [student_id, f'%{subject_name}%'])
                            
                            grade_result = cursor.fetchone()
                            current_grade = grade_result[0] if grade_result else None
                            
                            suggestion = {
                                'subject_name': result[0],
                                'semester': result[1],
                                'major': result[2],
                                'related_skill': skill,
                                'current_grade': current_grade,
                                'target_grade': 'A',
                                'importance': 'High' if not current_grade or current_grade in ['C', 'C-', 'D', 'D+'] else 'Medium'
                            }
                            
                            # Avoid duplicates
                            if not any(s['subject_name'] == suggestion['subject_name'] for s in suggestions):
                                suggestions.append(suggestion)
        
        return suggestions[:6]  # Return top 6 suggestions
        
    except Exception as e:
        print(f"Error generating next semester subjects: {e}")
        return []

def calculate_score_breakdown(features, scores):
    """Calculate detailed score breakdown with formulas"""
    breakdown = {
        'skills_calculation': {
            'possessed_skills': features['possessed_skills_count'],
            'required_skills': features['required_skills_count'],
            'formula': f"{features['possessed_skills_count']} ÷ {features['required_skills_count']} × 100",
            'result': features['skills_match_ratio'] * 100,
            'weight': '40%'
        },
        'grades_calculation': {
            'average_grade_score': features['grades_score'],
            'max_grade_score': 4.0,
            'formula': f"{features['grades_score']:.2f} ÷ 4.0 × 100",
            'result': (features['grades_score'] / 4.0) * 100,
            'weight': '30%'
        },
        'certificate_calculation': {
            'certificates_count': features['certificates_count'],
            'required_skills': features['required_skills_count'],
            'formula': f"{features['certificates_count']} ÷ {features['required_skills_count']} × 100",
            'result': features['certificate_ratio'] * 100,
            'weight': '20%'
        },
        'gpa_calculation': {
            'current_gpa': features['gpa_value'],
            'bonus_points': scores['gpa_bonus'],
            'formula': f"GPA {features['gpa_value']:.2f} → Bonus +{scores['gpa_bonus']:.1f}",
            'result': scores['gpa_bonus'],
            'weight': '10%'
        },
        'final_calculation': {
            'formula': f"({scores['skills_score']:.1f} × 0.4) + ({scores['grades_score']:.1f} × 0.3) + ({scores['certificate_score']:.1f} × 0.2) + ({scores['gpa_bonus']:.1f} × 0.1)",
            'result': scores['composite_score']
        }
    }
    
    return breakdown

@csrf_exempt
@require_http_methods(["GET"])
def get_job_preference_history_api(request, student_id):
    """API untuk mendapatkan history analisis job preference - ENHANCED VERSION"""
    try:
        print(f"📋 Fetching history for student {student_id}")
        
        # Verify student exists
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Student with ID {student_id} not found'
            }, status=404)

        # Get history
        history_records = JobPreferenceAnalysis.objects.filter(
            student_id=student_id
        ).order_by('-created_at')

        # Format history data
        history_data = []
        for record in history_records:
            try:
                # ✅ Parse all JSON fields safely
                missing_skills = json.loads(record.missing_skills) if record.missing_skills else []
                recommended_courses = json.loads(record.recommended_courses) if record.recommended_courses else []
                recommended_certifications = json.loads(record.recommended_certifications) if record.recommended_certifications else []
                alternative_jobs = json.loads(record.alternative_jobs) if record.alternative_jobs else []
                next_semester_subjects = json.loads(record.next_semester_subjects) if record.next_semester_subjects else []
                score_breakdown = json.loads(record.score_breakdown) if record.score_breakdown else {}
                
                # ✅ Parse new fields
                job_vacancy_links = json.loads(record.job_vacancy_links) if record.job_vacancy_links else {}
                alternative_job_analysis = json.loads(record.alternative_job_analysis) if record.alternative_job_analysis else {}
                
                history_item = {
                    'analysis_id': record.analysis_id,
                    'job_preference_name': record.job_preference_name,
                    'compatibility_score': float(record.compatibility_score),
                    'prediction_result': record.prediction_result,
                    'confidence_score': float(record.confidence_score),
                    'skills_score': float(record.skills_score),
                    'grades_score': float(record.grades_score),
                    'certificate_score': float(record.certificate_score),
                    'gpa_bonus': float(record.gpa_bonus),
                    'required_skills_count': record.required_skills_count,
                    'possessed_skills_count': record.possessed_skills_count,
                    'missing_skills': missing_skills,
                    'recommended_courses': recommended_courses,
                    'recommended_certifications': recommended_certifications,
                    'alternative_jobs': alternative_jobs,
                    'next_semester_subjects': next_semester_subjects,
                    'score_breakdown': score_breakdown,
                    # ✅ ADD new fields
                    'job_vacancy_links': job_vacancy_links,
                    'alternative_job_analysis': alternative_job_analysis,
                    'last_update': record.last_update.strftime('%Y-%m-%d %H:%M:%S'),
                    'created_at': record.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                history_data.append(history_item)
            except Exception as e:
                print(f"⚠️ Error processing record {record.analysis_id}: {e}")
                continue

        print(f"✅ Found {len(history_data)} history records")

        return JsonResponse({
            'success': True,
            'history': history_data,
            'count': len(history_data)
        })

    except Exception as e:
        print(f"❌ Error fetching history: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Failed to fetch history: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def save_job_preference_analysis_api(request):
    """API untuk menyimpan hasil analisis job preference - FIXED VERSION"""
    try:
        data = json.loads(request.body)
        student_id = data.get('student_id')
        job_preference_id = data.get('job_preference_id')
        analysis_result = data.get('analysis_result')
        
        print(f"💾 Saving analysis for student {student_id}, job {job_preference_id}")
        
        # Validate required data
        if not all([student_id, job_preference_id, analysis_result]):
            return JsonResponse({
                'success': False,
                'error': 'Missing required data: student_id, job_preference_id, or analysis_result'
            }, status=400)

        # Get student and job info with error handling
        try:
            student = Student.objects.get(student_id=student_id)
            job = JobPreference.objects.get(job_id=job_preference_id)
        except Student.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Student with ID {student_id} not found'
            }, status=404)
        except JobPreference.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Job preference with ID {job_preference_id} not found'
            }, status=404)

        # Calculate semester from batch (safe conversion)
        try:
            batch_str = str(student.batch)
            semester = int(batch_str[-1]) if len(batch_str) >= 5 else 1
        except (ValueError, TypeError):
            semester = 1

        # Prepare analysis data with safe conversions
        analysis_data = {
            'student_name': student.full_name,
            'semester': semester,
            'batch': student.batch,
            'major': getattr(student, 'major', '') or 'Not Set',
            'faculty': getattr(student, 'faculty', '') or 'Not Set',
            'job_preference_name': job.job_name,
            'compatibility_score': Decimal(str(analysis_result.get('compatibility_score', 0))),
            'prediction_result': analysis_result.get('prediction_result', 'low'),
            'confidence_score': Decimal(str(analysis_result.get('confidence_score', 0))),
            'skills_score': Decimal(str(analysis_result.get('skills_score', 0))),
            'grades_score': Decimal(str(analysis_result.get('grades_score', 0))),
            'certificate_score': Decimal(str(analysis_result.get('certificate_score', 0))),
            'gpa_bonus': Decimal(str(analysis_result.get('gpa_bonus', 0))),
            'required_skills_count': analysis_result.get('required_skills_count', 0),
            'possessed_skills_count': analysis_result.get('possessed_skills_count', 0),
            'missing_skills': json.dumps(analysis_result.get('missing_skills', [])),
            'recommended_courses': json.dumps(analysis_result.get('recommended_courses', [])),
            'recommended_certifications': json.dumps(analysis_result.get('recommended_certifications', [])),
            'alternative_jobs': json.dumps(analysis_result.get('alternative_jobs', []))
        }

        # Save analysis with update_or_create
        analysis, created = JobPreferenceAnalysis.objects.update_or_create(
            student_id=student_id,
            job_preference_id=job_preference_id,
            defaults=analysis_data
        )

        action = "created" if created else "updated"
        print(f"✅ Analysis {action} successfully: ID {analysis.analysis_id}")

        return JsonResponse({
            'success': True,
            'message': f'Analysis {action} successfully',
            'analysis_id': analysis.analysis_id,
            'created': created,
            'job_prediction_completed': True  # ✅ ADD THIS for frontend update
        })

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        print(f"❌ Error saving analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': f'Failed to save analysis: {str(e)}'
        }, status=500)


def save_models(self, metrics):
    """Save models and metadata with proper encoder handling"""
    print("📄 Saving models...")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    model_path = os.path.join(self.model_dir, f'job_preference_model_{timestamp}.pkl')
    scaler_path = os.path.join(self.model_dir, f'job_preference_scaler_{timestamp}.pkl')
    encoder_path = os.path.join(self.model_dir, f'job_preference_encoder_{timestamp}.pkl')
    
    # Save all models
    joblib.dump(self.model, model_path)
    joblib.dump(self.scaler, scaler_path)
    joblib.dump(self.label_encoder, encoder_path)  # ✅ SAVE ENCODER
    
    print(f"📁 Models saved:")
    print(f"   Model: {model_path}")
    print(f"   Scaler: {scaler_path}")
    print(f"   Encoder: {encoder_path}")
    
    # ✅ FIXED - Save to database with proper encoder_file_path
    try:
        MLModel.objects.filter(model_name='job_preference_analyzer', is_active=True).update(is_active=False)
        
        MLModel.objects.create(
            model_name='job_preference_analyzer',
            model_version=timestamp,
            model_type='RandomForestClassifier',
            accuracy=metrics['test_accuracy'],
            precision_score=metrics['precision'],
            recall_score=metrics['recall'],
            f1_score=metrics['f1_score'],
            model_file_path=model_path,
            scaler_file_path=scaler_path,
            pca_file_path=encoder_path,         # Keep for backward compatibility
            encoder_file_path=encoder_path,     # ✅ NEW FIELD - PROPERLY SET
            training_samples=400,
            feature_count=len(self.feature_names),
            is_active=True
        )
        print("✅ Saved to database with encoder")
    except Exception as e:
        print(f"⚠️ Database save failed: {e}")
    
    return {'timestamp': timestamp, 'model_path': model_path}

@csrf_exempt
@require_http_methods(["GET"])
def get_job_preference_stats_api(request):
    """API untuk mendapatkan statistik job preference"""
    try:
        # Get total number of job preferences
        total_jobs = JobPreference.objects.count()
        
        # Get total number of analyses
        total_analyses = JobPreferenceAnalysis.objects.count()
        
        # Get unique students who have performed analyses
        unique_students = JobPreferenceAnalysis.objects.values('student_id').distinct().count()
        
        # Get success rate (high predictions vs total)
        high_predictions = JobPreferenceAnalysis.objects.filter(prediction_result='high').count()
        success_rate = (high_predictions / total_analyses * 100) if total_analyses > 0 else 0
        
        # Get top job preferences by analysis count
        top_jobs = JobPreferenceAnalysis.objects.values('job_preference_name').annotate(
            analysis_count=Count('analysis_id')
        ).order_by('-analysis_count')[:5]
        
        # Get recent analyses
        recent_analyses = JobPreferenceAnalysis.objects.select_related().order_by('-created_at')[:10]
        recent_data = []
        for analysis in recent_analyses:
            recent_data.append({
                'student_name': analysis.student_name,
                'job_name': analysis.job_preference_name,
                'compatibility_score': float(analysis.compatibility_score),
                'prediction_result': analysis.prediction_result,
                'created_at': analysis.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return JsonResponse({
            'success': True,
            'stats': {
                'total_jobs': total_jobs,
                'total_analyses': total_analyses,
                'unique_students': unique_students,
                'success_rate': round(success_rate, 2),
                'top_jobs': list(top_jobs),
                'recent_analyses': recent_data
            }
        })
        
    except Exception as e:
        print(f"❌ Error fetching stats: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Failed to fetch stats: {str(e)}'
        }, status=500)

# Add these functions to your core/views.py file

# ✅ ADD MISSING FUNCTION - get_student_data_api 
@csrf_exempt
@require_http_methods(["GET"])
def get_student_data_api(request, student_id):
    """API untuk mendapatkan data student - wrapper function"""
    return student_data_api(request, student_id)

@csrf_exempt
@require_http_methods(["GET"])
def get_job_preference_stats_api(request):
    """API untuk mendapatkan statistik job preference"""
    try:
        # Get total number of job preferences
        total_jobs = JobPreference.objects.count()
        
        # Get total number of analyses
        total_analyses = JobPreferenceAnalysis.objects.count()
        
        # Get unique students who have performed analyses
        unique_students = JobPreferenceAnalysis.objects.values('student_id').distinct().count()
        
        # Get success rate (high predictions vs total)
        high_predictions = JobPreferenceAnalysis.objects.filter(prediction_result='high').count()
        success_rate = (high_predictions / total_analyses * 100) if total_analyses > 0 else 0
        
        # Get top job preferences by analysis count
        top_jobs = JobPreferenceAnalysis.objects.values('job_preference_name').annotate(
            analysis_count=Count('analysis_id')
        ).order_by('-analysis_count')[:5]
        
        # Get recent analyses
        recent_analyses = JobPreferenceAnalysis.objects.select_related().order_by('-created_at')[:10]
        recent_data = []
        for analysis in recent_analyses:
            recent_data.append({
                'student_name': analysis.student_name,
                'job_name': analysis.job_preference_name,
                'compatibility_score': float(analysis.compatibility_score),
                'prediction_result': analysis.prediction_result,
                'created_at': analysis.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return JsonResponse({
            'success': True,
            'stats': {
                'total_jobs': total_jobs,
                'total_analyses': total_analyses,
                'unique_students': unique_students,
                'success_rate': round(success_rate, 2),
                'top_jobs': list(top_jobs),
                'recent_analyses': recent_data
            }
        })
        
    except Exception as e:
        print(f"❌ Error fetching stats: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'Failed to fetch stats: {str(e)}'
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_admin_dashboard_stats_api(request):
    """API untuk mendapatkan statistik dashboard admin dengan data asli dari database - FIXED TIMEZONE"""
    try:
        from django.db import connection
        from django.utils import timezone
        
        # ✅ 1. Total Students (dari tabel students yang memiliki profile)
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(DISTINCT s.student_id) 
                FROM students s 
                INNER JOIN profile p ON s.student_id = p.student_id
            """)
            total_students = cursor.fetchone()[0] or 0

        # ✅ 2. Completed Profiles (students yang sudah lengkap faculty, major, cp)
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(DISTINCT s.student_id) 
                FROM students s 
                INNER JOIN profile p ON s.student_id = p.student_id
                WHERE s.faculty IS NOT NULL 
                AND s.faculty != '' 
                AND s.major IS NOT NULL 
                AND s.major != ''
                AND s.cp IS NOT NULL 
                AND s.cp != ''
            """)
            completed_profiles = cursor.fetchone()[0] or 0

        # ✅ 3. Skills Submitted (students yang sudah submit hardskill atau softskill)
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(DISTINCT student_id) 
                FROM (
                    SELECT student_id FROM student_hardskill
                    UNION
                    SELECT student_id FROM student_softskill
                ) as skills_students
            """)
            skills_submitted = cursor.fetchone()[0] or 0

        # ✅ 4. Job Predictions (students yang sudah melakukan analisis job preference)
        job_predictions = JobPreferenceAnalysis.objects.values('student_id').distinct().count()

        # ✅ 5. Prediction Analysis Stats (untuk pie chart)
        high_predictions = JobPreferenceAnalysis.objects.filter(prediction_result='high').count()
        low_predictions = JobPreferenceAnalysis.objects.filter(prediction_result='low').count()
        total_predictions = JobPreferenceAnalysis.objects.count()

        # ✅ 6. Skills Distribution (top 5 hardskills)
        top_hardskills = StudentHardSkill.objects.values('skill_name').annotate(
            count=Count('student_id', distinct=True)
        ).order_by('-count')[:5]

        # ✅ 7. Faculty Distribution
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT s.faculty, COUNT(DISTINCT s.student_id) as student_count
                FROM students s 
                INNER JOIN profile p ON s.student_id = p.student_id
                WHERE s.faculty IS NOT NULL AND s.faculty != ''
                GROUP BY s.faculty
                ORDER BY student_count DESC
            """)
            faculty_distribution = [
                {'faculty': row[0], 'count': row[1]} 
                for row in cursor.fetchall()
            ]

        # ✅ 8. Recent Activities - FIXED: Separate timezone handling
        recent_activities = []
        
        # Get recent predictions with timezone conversion
        recent_predictions = JobPreferenceAnalysis.objects.order_by('-created_at')[:5]
        for pred in recent_predictions:
            # ✅ FIXED: Convert to timezone-aware immediately
            timestamp = pred.created_at
            if timestamp.tzinfo is None:
                timestamp = timezone.make_aware(timestamp)
            
            recent_activities.append({
                'type': 'prediction',
                'message': f"{pred.student_name} analyzed {pred.job_preference_name}",
                'timestamp': timestamp,  # Already timezone-aware
                'status': pred.prediction_result
            })

        # Get recent hardskills with timezone conversion
        recent_hardskills = StudentHardSkill.objects.order_by('-created_at')[:3]
        for skill in recent_hardskills:
            # ✅ FIXED: Convert to timezone-aware immediately
            timestamp = skill.created_at
            if timestamp.tzinfo is None:
                timestamp = timezone.make_aware(timestamp)
            
            recent_activities.append({
                'type': 'skill',
                'message': f"{skill.full_name} added {skill.skill_name}",
                'timestamp': timestamp,  # Already timezone-aware
                'status': 'success'
            })

        # ✅ FIXED: Sort with all timezone-aware timestamps
        try:
            recent_activities.sort(key=lambda x: x['timestamp'], reverse=True)
            recent_activities = recent_activities[:10]
        except Exception as sort_error:
            print(f"⚠️ Sort error: {sort_error}")
            # Fallback: don't sort if there's still an issue
            recent_activities = recent_activities[:10]

        # ✅ 9. Today's Stats
        today = timezone.now().date()
        
        today_predictions = JobPreferenceAnalysis.objects.filter(
            created_at__date=today
        ).count()
        
        today_skills = StudentHardSkill.objects.filter(
            created_at__date=today
        ).count() + StudentSoftSkill.objects.filter(
            created_at__date=today
        ).count()

        # ✅ 10. Format activities for response - SAFE
        formatted_activities = []
        for activity in recent_activities:
            try:
                timestamp = activity['timestamp']
                # Ensure timezone-aware
                if timestamp.tzinfo is None:
                    timestamp = timezone.make_aware(timestamp)
                
                formatted_activities.append({
                    'type': activity['type'],
                    'message': activity['message'],
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'time_ago': get_time_ago_safe(timestamp),
                    'status': activity['status']
                })
            except Exception as format_error:
                print(f"⚠️ Format error for activity: {format_error}")
                continue

        return JsonResponse({
            'success': True,
            'stats': {
                'totalStudents': total_students,
                'completedProfiles': completed_profiles,
                'skillsSubmitted': skills_submitted,
                'jobPredictions': job_predictions,
                'predictionStats': {
                    'high': high_predictions,
                    'low': low_predictions,
                    'total': total_predictions,
                    'high_percentage': round((high_predictions / total_predictions * 100) if total_predictions > 0 else 0, 1),
                    'low_percentage': round((low_predictions / total_predictions * 100) if total_predictions > 0 else 0, 1)
                },
                'topSkills': list(top_hardskills),
                'facultyDistribution': faculty_distribution,
                'recentActivities': formatted_activities,
                'todayStats': {
                    'predictions': today_predictions,
                    'skills': today_skills,
                    'new_registrations': 0,
                    'profile_updates': 0
                }
            }
        })

    except Exception as e:
        print(f"❌ Error fetching admin dashboard stats: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

def get_time_ago_safe(timestamp):
    """Helper function untuk menghitung waktu yang lalu - SAFE VERSION"""
    try:
        from django.utils import timezone
        
        # Ensure timezone-aware
        now = timezone.now()
        if timestamp.tzinfo is None:
            timestamp = timezone.make_aware(timestamp)
        
        diff = now - timestamp
        
        if diff.days > 0:
            return f"{diff.days} days ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hours ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minutes ago"
        else:
            return "Just now"
            
    except Exception as e:
        print(f"⚠️ Time calculation error: {e}")
        return "Unknown time"

