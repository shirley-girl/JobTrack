
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.utils import timezone
from applications.models import JobApplication

@login_required
def dashboard(request):
    # Get only the applications belonging to the logged-in user.
    applications = JobApplication.objects.filter(user=request.user)

    # Summary statistics.
    total_applications = applications.count()

    interview_count = applications.filter(
        status='INTERVIEW'
    ).count()

    offer_count = applications.filter(
        status='OFFER'
    ).count()

    active_statuses = [
        'SAVED',
        'APPLIED',
        'SHORTLISTED',
        'INTERVIEW',
        'ASSESSMENT',
    ]

    active_count = applications.filter(
        status__in=active_statuses
    ).count()

    # Count applications grouped by status.
    status_choices = JobApplication._meta.get_field('status').choices

    status_counts = {
        item['status']: item['total']
        for item in applications.values('status').annotate(
            total=Count('id')
        )
    }

    # Prepare status data for the dashboard.
    application_statuses = []

    for status_value, status_label in status_choices:
        count = status_counts.get(status_value, 0)

        percentage = (
            round((count / total_applications) * 100)
            if total_applications else 0
        )

        application_statuses.append({
            'label': status_label,
            'count': count,
            'percentage': percentage,
        })

    # Find upcoming application deadlines.
    today = timezone.localdate()

    upcoming_deadlines = applications.filter(
        deadline__gte=today,
        status__in=active_statuses
    ).order_by('deadline')[:5]

    # Get the five most recently added applications.
    recent_applications = applications.order_by(
        '-created_at'
    )[:5]

    context = {
        'total_applications': total_applications,
        'interview_count': interview_count,
        'offer_count': offer_count,
        'active_count': active_count,
        'application_statuses': application_statuses,
        'upcoming_deadlines': upcoming_deadlines,
        'recent_applications': recent_applications,
    }

    return render(request, 'dashboard/dashboard.html', context)

def home(request):
    return render(request, 'home.html')