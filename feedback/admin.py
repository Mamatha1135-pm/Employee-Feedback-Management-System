from django.contrib import admin
from .models import FeedbackCategory, Feedback, VoiceFeedback, SentimentResult, FeedbackReview, FeedbackResponse

@admin.register(FeedbackCategory)
class FeedbackCategoryAdmin(admin.ModelAdmin):
    list_display = ('category_name', 'description', 'status', 'created_date')
    search_fields = ('category_name',)
    list_filter = ('status',)

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'employee', 'category', 'department', 'sentiment', 'status', 'is_anonymous', 'submitted_date')
    search_fields = ('employee__email', 'title', 'feedback_text')
    list_filter = ('sentiment', 'status', 'input_type', 'is_anonymous', 'department', 'category')
    readonly_fields = ('submitted_date', 'updated_date', 'sentiment_score')

admin.site.register(VoiceFeedback)
admin.site.register(SentimentResult)
admin.site.register(FeedbackReview)
admin.site.register(FeedbackResponse)
