from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    path('milestones/<int:milestone_id>/release/', views.release_milestone, name='release_milestone'),
    path('milestones/<int:milestone_id>/stripe/<str:method>/', views.stripe_checkout, name='stripe_checkout'),
    path('stripe/return/', views.stripe_return, name='stripe_return'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
]
