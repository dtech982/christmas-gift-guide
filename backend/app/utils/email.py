import logging
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

# Only import SendGrid if API key is configured
sendgrid_available = bool(settings.SENDGRID_API_KEY)
if sendgrid_available:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail, Email, To, Content, HtmlContent
    sg = SendGridAPIClient(settings.SENDGRID_API_KEY)

def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None
) -> bool:
    """
    Send email via SendGrid
    Returns: True if successful, False otherwise
    """
    if not sendgrid_available:
        logger.warning(f"SendGrid not configured. Would send email to {to_email}: {subject}")
        return False
    
    try:
        from_email = from_email or settings.SENDGRID_FROM_EMAIL
        from_name = from_name or settings.SENDGRID_FROM_NAME
        
        message = Mail(
            from_email=Email(from_email, from_name),
            to_emails=To(to_email),
            subject=subject,
            html_content=HtmlContent(html_content)
        )
        
        response = sg.send(message)
        
        if response.status_code in [200, 201, 202]:
            logger.info(f"Email sent to {to_email}")
            return True
        else:
            logger.error(f"SendGrid error {response.status_code}: {response.body}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False

# ============================================================================
# EMAIL TEMPLATES
# ============================================================================

def get_email_verification_template(verification_link: str) -> str:
    """HTML template for email verification"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #e74c3c; padding-bottom: 20px; margin-bottom: 20px; }}
            .content {{ line-height: 1.6; color: #333; }}
            .button {{ display: inline-block; background-color: #e74c3c; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎄 Christmas Gift Guide</h1>
            </div>
            <div class="content">
                <h2>Verify Your Email</h2>
                <p>Welcome to the Christmas Gift Guide! To complete your account setup, please verify your email address by clicking the button below:</p>
                
                <p><a href="{verification_link}" class="button">Verify Email</a></p>
                
                <p>Or copy and paste this link into your browser:</p>
                <p><code>{verification_link}</code></p>
                
                <p><strong>Link expires in 1 hour.</strong></p>
                
                <p>If you didn't create this account, you can safely ignore this email.</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_twofa_verification_template(twofa_link: str, recipient_name: str) -> str:
    """HTML template for 2FA verification"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #27ae60; padding-bottom: 20px; margin-bottom: 20px; }}
            .warning {{ background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 20px 0; }}
            .content {{ line-height: 1.6; color: #333; }}
            .button {{ display: inline-block; background-color: #27ae60; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎁 Confirm Your Gift Assignment</h1>
            </div>
            <div class="content">
                <p>You've selected <strong>{recipient_name}</strong> to receive a gift from you.</p>
                
                <p>To confirm and view their shipping address, click the button below:</p>
                
                <p><a href="{twofa_link}" class="button">Confirm & View Address</a></p>
                
                <div class="warning">
                    <strong>⚠️ Security Note:</strong> Only click this link if you made this selection. If you didn't, simply ignore this email—no further action is needed.
                </div>
                
                <p>This link expires in 15 minutes and can only be used once.</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
                <p>Christmas Gift Guide – Secure Gift Coordination</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_member_approval_template(session_name: str, login_link: str) -> str:
    """HTML template for member approval notification"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #27ae60; padding-bottom: 20px; margin-bottom: 20px; }}
            .content {{ line-height: 1.6; color: #333; }}
            .button {{ display: inline-block; background-color: #27ae60; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>✅ You're Approved!</h1>
            </div>
            <div class="content">
                <p>Great news! The organizer has approved your membership in the <strong>{session_name}</strong> gift group.</p>
                
                <p>You can now:</p>
                <ul>
                    <li>View other members' gift preferences and responses</li>
                    <li>Select who you want to send a gift to</li>
                    <li>Access their shipping address for delivery</li>
                </ul>
                
                <p><a href="{login_link}" class="button">Log In Now</a></p>
                
                <p>Happy gifting! 🎁</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_member_denial_template(session_name: str, reason: Optional[str] = None) -> str:
    """HTML template for member denial notification"""
    reason_text = f"<p><strong>Reason:</strong> {reason}</p>" if reason else ""
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #e74c3c; padding-bottom: 20px; margin-bottom: 20px; }}
            .content {{ line-height: 1.6; color: #333; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Access Request Update</h1>
            </div>
            <div class="content">
                <p>Your request to join the <strong>{session_name}</strong> gift group was not approved by the organizer.</p>
                
                {reason_text}
                
                <p>If you believe this is a mistake, please contact the organizer directly.</p>
                
                <p>You may try joining a different session if you receive a new session code from another group.</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_address_deletion_warning_template(deletion_date: str) -> str:
    """HTML template for address deletion warning"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #f39c12; padding-bottom: 20px; margin-bottom: 20px; }}
            .warning {{ background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 20px 0; }}
            .content {{ line-height: 1.6; color: #333; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>⏰ Reminder: Addresses Delete Soon</h1>
            </div>
            <div class="warning">
                <strong>All shipping addresses will be permanently deleted on {deletion_date} at 12:00 AM UTC.</strong>
            </div>
            <div class="content">
                <p>This is a reminder that your shipping address and all others in your gift group session will be securely deleted for privacy protection.</p>
                
                <p><strong>If you're still sending gifts:</strong> Log in to your account and copy any addresses you still need before they're deleted.</p>
                
                <p><strong>What happens:</strong></p>
                <ul>
                    <li>✓ Questionnaire responses remain (for future reference)</li>
                    <li>✗ Shipping addresses are permanently deleted (encrypted erasure)</li>
                    <li>✗ Access logs from this session are deleted</li>
                </ul>
                
                <p>You can create a new session if needed for future gift exchanges.</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_organizer_new_member_notification_template(member_email: str, joined_at: str) -> str:
    """HTML template for organizer notification of new member"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
            .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; }}
            .header {{ border-bottom: 2px solid #3498db; padding-bottom: 20px; margin-bottom: 20px; }}
            .content {{ line-height: 1.6; color: #333; }}
            .footer {{ border-top: 1px solid #eee; padding-top: 20px; margin-top: 30px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>👤 New Member Request</h1>
            </div>
            <div class="content">
                <p>A new member has requested to join your session and is waiting for your approval:</p>
                
                <p><strong>Email:</strong> {member_email}<br>
                <strong>Joined:</strong> {joined_at}</p>
                
                <p>Log in to your organizer dashboard to approve or deny this request.</p>
                
                <p>Remember: Members can only see other members' questionnaires and interact with the group after you approve them.</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply to this address.</p>
            </div>
        </div>
    </body>
    </html>
    """

# ============================================================================
# SEND SPECIFIC EMAILS
# ============================================================================

def send_email_verification(to_email: str, verification_link: str) -> bool:
    """Send email verification email"""
    if not settings.ENABLE_EMAIL_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=to_email,
        subject="Verify Your Email – Christmas Gift Guide",
        html_content=get_email_verification_template(verification_link)
    )

def send_2fa_email(to_email: str, twofa_link: str, recipient_name: str) -> bool:
    """Send 2FA verification email"""
    if not settings.ENABLE_EMAIL_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=to_email,
        subject="Confirm Your Gift Assignment – Christmas Gift Guide",
        html_content=get_twofa_verification_template(twofa_link, recipient_name)
    )

def send_member_approval_email(to_email: str, session_name: str, login_link: str) -> bool:
    """Send member approval email"""
    if not settings.ENABLE_EMAIL_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=to_email,
        subject="You're Approved – Christmas Gift Guide",
        html_content=get_member_approval_template(session_name, login_link)
    )

def send_member_denial_email(to_email: str, session_name: str, reason: Optional[str] = None) -> bool:
    """Send member denial email"""
    if not settings.ENABLE_EMAIL_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=to_email,
        subject="Access Request Update – Christmas Gift Guide",
        html_content=get_member_denial_template(session_name, reason)
    )

def send_address_deletion_warning(to_email: str, deletion_date: str) -> bool:
    """Send address deletion warning email"""
    if not settings.ENABLE_EMAIL_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=to_email,
        subject="Reminder: Addresses Delete on " + deletion_date + " – Christmas Gift Guide",
        html_content=get_address_deletion_warning_template(deletion_date)
    )

def send_organizer_notification(organizer_email: str, member_email: str, joined_at: str) -> bool:
    """Send organizer notification of new member"""
    if not settings.ENABLE_ORGANIZER_NOTIFICATIONS:
        return True
    
    return send_email(
        to_email=organizer_email,
        subject="New Member Request – Christmas Gift Guide",
        html_content=get_organizer_new_member_notification_template(member_email, joined_at)
    )