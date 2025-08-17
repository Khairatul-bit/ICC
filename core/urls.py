from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # New API endpoints for student skills management
    # Authentication APIs
    path('api/login', views.login_api, name='student_login'),
    path('api/admin/login', views.admin_login_api, name='admin_login'),
    path('api/student-data/<int:student_id>/', views.student_data_api, name='student_data_api'),
    path('api/majors/<str:faculty_name>/', views.get_majors_by_faculty, name='get_majors_by_faculty'),
    path('api/hardskills/', views.get_hardskills_api, name='get_hardskills_api'),
    path('api/softskills/', views.get_softskills_api, name='get_softskills_api'),
    path('api/student-hardskill/', views.save_student_hardskill_api, name='save_student_hardskill_api'),
    path('api/student-softskill/', views.save_student_softskill_api, name='save_student_softskill_api'),
    path('api/student-skills/<int:student_id>/', views.get_student_skills_api, name='get_student_skills_api'),
    path('api/student-progress/<int:student_id>/', views.get_student_progress_api, name='student_progress_api'),
    path('api/update-profile/', views.update_profile_api, name='update_profile_api'),
    path('api/bureaus/', views.get_bureaus_api, name='get_bureaus_api'),
    path('api/bureau/<str:bureau_id>/', views.get_bureau_name_api, name='get_bureau_name_api'),
    path('api/admin-profile/<int:admin_id>/', views.get_admin_profile_api, name='get_admin_profile_api'),
    path('api/update-admin-profile/', views.update_admin_profile_api, name='update_admin_profile_api'),
    path('api/faculties/', views.get_faculties_api, name='get_faculties_api'),
    path('api/students-by-major/', views.get_students_by_major_api, name='get_students_by_major_api'),
    path('api/delete-student/<int:student_id>/', views.delete_student_api, name='delete_student_api'),
    path('api/skill-domain-stats/', views.get_skill_domain_stats_api, name='get_skill_domain_stats_api'),
    path('api/job-preference-stats/', views.get_job_preference_stats_api, name='get_job_preference_stats_api'),
    path('api/skill-domain-batches/', views.get_skill_domain_batches_api, name='get_skill_domain_batches_api'),
    path('api/skill-domain-list/<str:batch>/', views.get_skill_domain_list_by_batch_api, name='get_skill_domain_list_by_batch_api'),
    path('api/courses-by-batch/<str:batch>/', views.get_courses_by_batch_api, name='get_courses_by_batch_api'),
    path('api/add-hardskill/<str:batch>/', views.add_hardskill_by_batch_api, name='add_hardskill_by_batch_api'),
    path('api/update-hardskill/<int:skill_id>/<str:batch>/', views.update_hardskill_by_batch_api, name='update_hardskill_by_batch_api'),
    path('api/skill-domain-list/', views.get_skill_domain_list_api, name='get_skill_domain_list_api'),
    path('api/delete-hardskill/<int:skill_id>/', views.delete_hardskill_api, name='delete_hardskill_api'),
    path('api/courses-subjects/', views.get_courses_subjects_api, name='get_courses_subjects_api'),
    path('api/add-hardskill/', views.add_hardskill_api, name='add_hardskill_api'),
    path('api/get-hardskill/<int:skill_id>/', views.get_hardskill_detail_api, name='get_hardskill_detail_api'),
    path('api/update-hardskill/<int:skill_id>/', views.update_hardskill_api, name='update_hardskill_api'),
    path('api/job-preferences/', views.get_job_preferences_api, name='get_job_preferences_api'),
    path('api/job-preference/<int:job_id>/', views.get_job_preference_detail_api, name='get_job_preference_detail_api'),
    path('api/add-job-preference/', views.add_job_preference_api, name='add_job_preference_api'),
    path('api/update-job-preference/<int:job_id>/', views.update_job_preference_api, name='update_job_preference_api'),
    path('api/delete-job-preference/<int:job_id>/', views.delete_job_preference_api, name='delete_job_preference_api'),
    path('api/majors-for-job/', views.get_majors_for_job_api, name='get_majors_for_job_api'),
    path('api/skills-for-job/', views.get_skills_for_job_api, name='get_skills_for_job_api'),
    path('api/debug-student/<int:student_id>/', views.debug_student_api, name='debug_student_api'),
    path('api/student-detail/<int:student_id>/', views.get_student_detail_api, name='get_student_detail_api'),
    path('api/monitor-student/<int:student_id>/', views.monitor_student_api, name='monitor_student_api'),
    path('api/student-skills-grades/<int:student_id>/', views.get_student_skills_with_grades_api, name='get_student_skills_with_grades_api'),
    path('api/subject-grade-history/<int:student_id>/<str:subject_name>/', views.get_subject_grade_history_api, name='get_subject_grade_history_api'),
    path('api/job-preferences-for-analysis/', views.get_job_preferences_for_analysis_api, name='get_job_preferences_for_analysis_api'),
    path('api/predict-job-preference/', views.predict_job_preference_api, name='predict_job_preference_api'),
    path('api/job-preference-history/<int:student_id>/', views.get_job_preference_history_api, name='get_job_preference_history_api'),
    path('api/check-ml-model-status/', views.check_ml_model_status_api, name='check_ml_model_status_api'),
    path('api/admin-dashboard-stats/', views.get_admin_dashboard_stats_api, name='get_admin_dashboard_stats_api'),
    # History API
    path('api/job-preference-history/<str:student_id>/', 
         views.get_job_preference_history_api, 
         name='get_job_preference_history_api'),
    
    # Stats API
    path('api/job-preference-stats/', 
         views.get_job_preference_stats_api, 
         name='get_job_preference_stats_api'),
    
    # Save analysis API
    path('api/save-job-preference-analysis/', 
         views.save_job_preference_analysis_api, 
         name='save_job_preference_analysis_api'),
    
    # Student data API (FIXED - use existing function)
    path('api/student-data/<str:student_id>/', 
         views.student_data_api,  # Use existing function name
         name='student_data_api'),
         
    # Alternative endpoint name for compatibility
    path('api/get-student-data/<str:student_id>/', 
         views.get_student_data_api,  # New wrapper function
         name='get_student_data_api'),
        path('api/student-hardskill/delete/', views.delete_student_hardskill_api, name='delete_student_hardskill'),
    path('api/student-softskill/delete/', views.delete_student_softskill_api, name='delete_student_softskill'),
    
    # Company API endpoints
    path('api/company/login', views.company_login_api, name='company_login'),
    path('api/companies/', views.get_company_list_api, name='get_company_list'),
    path('api/company/jobs/<int:company_id>/', views.get_company_job_preferences_api, name='get_company_job_preferences'),
    path('api/job/top-students/<int:job_id>/', views.get_top_students_for_job_api, name='get_top_students_for_job'),
    path('api/company/job/create/', views.add_job_preference_api, name='company_job_create'),
    path('api/company/job/update/<int:job_id>/', views.update_job_preference_api, name='company_job_update'),
    path('api/company/job/<int:job_id>/', views.get_job_preference_detail_api, name='company_job_detail'),
    
    # Student job selection API endpoints
    path('api/student/select-job/', views.student_select_company_job_api, name='student_select_company_job'),
    path('api/student/selected-jobs/<int:student_id>/', views.get_student_selected_jobs_api, name='get_student_selected_jobs'),
    
    # Certificate approval API endpoints
    path('api/certificate/approve/', views.approve_certificate_api, name='approve_certificate'),
    path('api/certificates/pending/', views.get_pending_certificates_api, name='get_pending_certificates'),
    
    # Alias endpoints for compatibility with frontend
    path('api/majors/', views.get_majors_for_job_api, name='get_majors_alias'),
    path('api/skills/', views.get_skills_for_job_api, name='get_skills_alias'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
