from django.core.management.base import BaseCommand
from core.models import Student, Profile, ProfileAdmin, Faculty, HardSkill, SoftSkill, Bureau
from datetime import date
import os

class Command(BaseCommand):
    help = 'Create sample data for testing - Student ID 2001 and other required data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force create data even if it exists',
        )

    def handle(self, *args, **options):
        force_create = options['force']
        
        self.stdout.write(self.style.SUCCESS('Starting to create sample data...'))
        
        try:
            # Create Bureau data
            bureau1, created = Bureau.objects.get_or_create(
                bureau_id='PU001',
                defaults={'bureau_name': 'Internship and Career Center'}
            )
            if created:
                self.stdout.write(f'✅ Created Bureau: {bureau1.bureau_name}')
            else:
                self.stdout.write(f'ℹ️ Bureau already exists: {bureau1.bureau_name}')
                
            bureau2, created = Bureau.objects.get_or_create(
                bureau_id='PU002',
                defaults={'bureau_name': 'Lecturer of Computing'}
            )
            if created:
                self.stdout.write(f'✅ Created Bureau: {bureau2.bureau_name}')
                
            # Create Faculty data
            faculty1, created = Faculty.objects.get_or_create(
                faculty_id=1,
                defaults={
                    'faculty_name': '003 - Computer Science',
                    'major_id': 242,
                    'major_name': '242 - Information System',
                    'batch': 2024
                }
            )
            if created:
                self.stdout.write(f'✅ Created Faculty: {faculty1.faculty_name} - {faculty1.major_name}')
                
            faculty2, created = Faculty.objects.get_or_create(
                faculty_id=2,
                defaults={
                    'faculty_name': '003 - Computer Science',
                    'major_id': 241,
                    'major_name': '241 - Computer Science',
                    'batch': 2024
                }
            )
            if created:
                self.stdout.write(f'✅ Created Faculty: {faculty2.faculty_name} - {faculty2.major_name}')
                
            faculty3, created = Faculty.objects.get_or_create(
                faculty_id=3,
                defaults={
                    'faculty_name': '002 - Engineering',
                    'major_id': 243,
                    'major_name': '243 - Software Engineering',
                    'batch': 2024
                }
            )
            if created:
                self.stdout.write(f'✅ Created Faculty: {faculty3.faculty_name} - {faculty3.major_name}')
                
            # Create Student 2001 (yang error di log)
            student2001, created = Student.objects.get_or_create(
                student_id=2001,
                defaults={
                    'full_name': 'John Doe',
                    'batch': 20241,
                    'current_status': 'A',
                    'transfer': False,
                    'program_session': 'M',
                    'sem_start_date': date(2024, 9, 1),
                    'sem_end_date': date(2025, 1, 31),
                    'year_start': 2024,
                    'year_end': 2028,
                    'gpa': 3.75,
                    'faculty': '003 - Computer Science',
                    'major': '242 - Information System',
                    'cp': 'Software Engineering'
                }
            )
            if created:
                self.stdout.write(f'✅ Created Student: {student2001.full_name} (ID: {student2001.student_id})')
            else:
                if force_create:
                    student2001.full_name = 'John Doe'
                    student2001.faculty = '003 - Computer Science'
                    student2001.major = '242 - Information System' 
                    student2001.cp = 'Software Engineering'
                    student2001.save()
                    self.stdout.write(f'🔄 Updated Student: {student2001.full_name} (ID: {student2001.student_id})')
                else:
                    self.stdout.write(f'ℹ️ Student already exists: {student2001.full_name} (ID: {student2001.student_id})')
            
            # Create more sample students
            students_data = [
                {
                    'student_id': 2002,
                    'full_name': 'Jane Smith',
                    'batch': 20241,
                    'faculty': '003 - Computer Science',
                    'major': '241 - Computer Science',
                    'cp': 'Data Science'
                },
                {
                    'student_id': 2003,
                    'full_name': 'Bob Johnson',
                    'batch': 20232,
                    'faculty': '002 - Engineering',
                    'major': '243 - Software Engineering',
                    'cp': 'Mobile Development'
                }
            ]
            
            for student_data in students_data:
                student, created = Student.objects.get_or_create(
                    student_id=student_data['student_id'],
                    defaults={
                        'full_name': student_data['full_name'],
                        'batch': student_data['batch'],
                        'current_status': 'A',
                        'transfer': False,
                        'program_session': 'M',
                        'sem_start_date': date(2024, 9, 1),
                        'sem_end_date': date(2025, 1, 31),
                        'year_start': 2024,
                        'year_end': 2028,
                        'gpa': 3.50,
                        'faculty': student_data['faculty'],
                        'major': student_data['major'],
                        'cp': student_data['cp']
                    }
                )
                if created:
                    self.stdout.write(f'✅ Created Student: {student.full_name} (ID: {student.student_id})')
            
            # Create Profile for student 2001
            profile2001, created = Profile.objects.get_or_create(
                student_id=2001,
                defaults={
                    'username': 'student2001',
                    'password': 'password123',
                    'photo_profile': ''
                }
            )
            if created:
                self.stdout.write(f'✅ Created Profile: {profile2001.username} for Student ID 2001')
            else:
                self.stdout.write(f'ℹ️ Profile already exists: {profile2001.username}')
                
            # Create profiles for other students
            profiles_data = [
                {'student_id': 2002, 'username': 'student2002', 'password': 'password123'},
                {'student_id': 2003, 'username': 'student2003', 'password': 'password123'}
            ]
            
            for profile_data in profiles_data:
                profile, created = Profile.objects.get_or_create(
                    student_id=profile_data['student_id'],
                    defaults={
                        'username': profile_data['username'],
                        'password': profile_data['password'],
                        'photo_profile': ''
                    }
                )
                if created:
                    self.stdout.write(f'✅ Created Profile: {profile.username}')
            
            # Create Admin Profile
            admin_profile, created = ProfileAdmin.objects.get_or_create(
                admin_id=1,
                defaults={
                    'username': 'admin',
                    'password': '12345678',
                    'bureau': 'PU001',
                    'photo_profile': ''
                }
            )
            if created:
                self.stdout.write(f'✅ Created Admin Profile: {admin_profile.username}')
            else:
                self.stdout.write(f'ℹ️ Admin Profile already exists: {admin_profile.username}')
            
            # Create Sample Hard Skills
            hard_skills_data = [
                (1, 'Python Programming'),
                (2, 'JavaScript'),
                (3, 'React.js'),
                (4, 'Django Framework'),
                (5, 'SQL Database'),
                (6, 'Java Programming'),
                (7, 'Node.js'),
                (8, 'Machine Learning'),
                (9, 'Data Analysis'),
                (10, 'Web Development')
            ]
            
            for skill_id, skill_name in hard_skills_data:
                skill, created = HardSkill.objects.get_or_create(
                    skill_id=skill_id,
                    defaults={'skill_name': skill_name}
                )
                if created:
                    self.stdout.write(f'✅ Created Hard Skill: {skill.skill_name}')
            
            # Create Sample Soft Skills
            soft_skills_data = [
                'Communication',
                'Leadership', 
                'Teamwork',
                'Problem Solving',
                'Time Management',
                'Critical Thinking',
                'Adaptability',
                'Creativity',
                'Project Management',
                'Public Speaking'
            ]
            
            for idx, skill_name in enumerate(soft_skills_data, 1):
                skill, created = SoftSkill.objects.get_or_create(
                    skill_name=skill_name,
                    defaults={'skill_id': idx}
                )
                if created:
                    self.stdout.write(f'✅ Created Soft Skill: {skill.skill_name}')
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'\n🎉 Successfully created sample data!\n'
                    f'📚 You can now:\n'
                    f'   • Login as Student: username="student2001", password="password123"\n'
                    f'   • Login as Admin: username="admin", password="12345678"\n'
                    f'   • Access student data API: /api/student-data/2001/\n'
                    f'   • Test all functionalities without 404 errors'
                )
            )
            
        except Exception as e:
            self.stderr.write(
                self.style.ERROR(f'❌ Error creating sample data: {str(e)}')
            )
            raise e
