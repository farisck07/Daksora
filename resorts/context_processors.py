from .accounts import get_profile, inbox

def notification_count(request):
    if request.user.is_authenticated:
        profile=get_profile(request.user)
        return {'account_profile':profile,'account_theme':profile.theme_preference,'unread_notifications_count':inbox(request.user,profile).filter(is_read=False).count()}
    return {'unread_notifications_count':0,'account_theme':'system'}
