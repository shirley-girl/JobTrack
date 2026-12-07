from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.paginator import Paginator
from django.db.models import Q
from .models import JobApplication, ApplicationHistory
from .forms import JobApplicationForm
from django.http import JsonResponse
# Create your views here..

@login_required
def application_list(request):
    applications = JobApplication.objects.filter(
        user=request.user)
    # Search by company, job title or location
    search_query = request.GET.get('q', '').strip()

    if search_query:
        applications = applications.filter(
            Q(company_name__icontains=search_query) |
            Q(job_title__icontains=search_query) |
            Q(location__icontains=search_query)
        )
        # Get the actual choices defined on the model fields
    status_choices = JobApplication._meta.get_field('status').choices

    employment_choices = JobApplication._meta.get_field(
        'employment_type'
    ).choices

    valid_statuses = dict(status_choices)
    valid_employment_types = dict(employment_choices)

    # Filter by status
    status_filter = request.GET.get('status', '')

    if status_filter in valid_statuses:
        applications = applications.filter(status=status_filter)

    # Filter by employment type
    employment_filter = request.GET.get('employment_type', '')

    if employment_filter in valid_employment_types:
        applications = applications.filter(
            employment_type=employment_filter
        )
     # Sort applications newest first
    applications = applications.order_by('-created_at')

    # Pagination: 6 applications per page
    paginator = Paginator(applications, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'applications': page_obj.object_list,
        'search_query': search_query,
        'status_filter': status_filter,
        'employment_filter': employment_filter,
        'status_choices': status_choices,
        'employment_choices': employment_choices,
    }

    return render(
        request, 
        'applications/application_list.html', 
        {'applications': applications})



def application_detail(request, pk):
    application = get_object_or_404(
        JobApplication,
        pk=pk,
        user=request.user)
    history =application.history.all().order_by('changed_at')

    status_labels = dict(
        JobApplication._meta.get_field('status').choices
    )
    return render( request, 'applications/application_detail.html',{
        'application': application,
        'history':history,
        'status_labels' : status_labels
    })
@login_required
def application_create(request):
    if request.method == 'POST':
        form = JobApplicationForm(request.POST, request.FILES)

        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            
             # Record the initial application status
            ApplicationHistory.objects.create(

                application=application,
                old_status='',
                new_status=application.status,
                notes='Application created.'
            )

            messages.success(request, 'Application added successfully.')
            return redirect('application_detail', pk=application.pk)

    else:
        form = JobApplicationForm()

    return render(request, 'applications/application_form.html', {
        'form': form,
        'page_title': 'Add Job Application'
    })

@login_required
def application_update(request, pk):
    application = get_object_or_404(
        JobApplication,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        old_status = application.status

        form = JobApplicationForm(
            request.POST,
            request.FILES,
            instance=application
        )

        if form.is_valid():
            updated_application = form.save()

            # Record history only when the status changes
            if old_status != updated_application.status:
                ApplicationHistory.objects.create(
                    application=application,
                    old_status=old_status,
                    new_status=updated_application.status
                )
            messages.success(request, 'Application updated successfully.')
            return redirect('application_detail', pk=application.pk)

    else:
        form = JobApplicationForm(instance=application)

    return render(request, 'applications/application_form.html', {
        'form': form,
        'application': application,
        'page_title': 'Edit Job Application'
    })


@login_required
def application_delete(request, pk):
    application = get_object_or_404(
        JobApplication,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        application.delete()

        messages.success(request, 'Application deleted successfully.')
        return redirect('application_list')

    return render(request, 'applications/application_confirm_delete.html', {
        'application': application
    })

#creating kanban

@login_required
def application_kanban(request):
    # Retrieve only the logged-in user's applications.
    applications = JobApplication.objects.filter(
        user=request.user
    ).order_by('-updated_at')

    # Retrieve available statuses from the model.
    status_choices = JobApplication._meta.get_field('status').choices

    # Create an empty group for each status.
    application_groups = {
        status_value: []
        for status_value, status_label in status_choices
    }

    # Group applications according to their status.
    for application in applications:
        application_groups[application.status].append(application)

    # Prepare the columns for the template.
    kanban_columns = []

    for status_value, status_label in status_choices:
        kanban_columns.append({
            'value': status_value,
            'label': status_label,
            'applications': application_groups[status_value],
        })

    context = {
        'kanban_columns': kanban_columns,
        'status_choices': status_choices,
    }

    return render(
        request,
        'applications/application_kanban.html',
        context
    )


@login_required
def update_application_status(request, pk):
    if request.method != 'POST':
        return JsonResponse(
            {
                'success': False,
                'message': 'Invalid request method.'
            },
            status=405
        )

    # Ensure the application belongs to the logged-in user.
    application = get_object_or_404(
        JobApplication,
        pk=pk,
        user=request.user
    )

    new_status = request.POST.get('status')

    # Validate the submitted status.
    valid_statuses = dict(
        JobApplication._meta.get_field('status').choices
    )

    if new_status not in valid_statuses:
        return JsonResponse(
            {
                'success': False,
                'message': 'Invalid application status.'
            },
            status=400
        )

    old_status = application.status

    # Do not create history records for unchanged statuses.
    if old_status == new_status:
        return JsonResponse({
            'success': True,
            'message': 'Application status is unchanged.',
            'status': valid_statuses[new_status],
        })

    # Save the status update and history together.
    with transaction.atomic():
        application.status = new_status
        application.save(update_fields=['status', 'updated_at'])

        ApplicationHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            notes=(
                f"Status changed from {valid_statuses[old_status]} "
                f"to {valid_statuses[new_status]}."
            )
        )

    return JsonResponse({
        'success': True,
        'message': 'Application status updated successfully.',
        'status': valid_statuses[new_status],
    })
