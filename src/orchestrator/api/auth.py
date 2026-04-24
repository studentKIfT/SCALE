from flask import request, make_response
import re
from flask_restx import Namespace, Resource
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    jwt_required,
    get_jwt_identity
)
from src.orchestrator.api import bcrypt
from src.orchestrator.api.schemas import get_user_schemas
from src.orchestrator.db import user_db_interactor
from src.orchestrator.service.email_service import send_verification_email, send_reset_password_email

auth_ns = Namespace('auth', description='User authentication')

schemas = get_user_schemas(auth_ns)

_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


# ============================================================================
# VALIDATION HELPERS
# ============================================================================

def validate_new_credentials(*, email=None, username=None, password=None):
    """Validate user credentials before registration"""
    
    if email:
        if not _EMAIL_RE.match(email):
            auth_ns.abort(400, "Invalid email address format")
        
        is_email_taken = user_db_interactor.get_query(email=email)
        if is_email_taken or (username and user_db_interactor.get_query(username=username)):
            auth_ns.abort(409, f"{email if is_email_taken and email else username} is already taken")

    if not password:
        return
    
    errors = []
    if len(password) < 8:
        errors.append("at least 8 characters")
    if not re.search(r'[A-Z]', password):
        errors.append("one uppercase letter")
    if not re.search(r'[a-z]', password):
        errors.append("one lowercase letter")
    if not re.search(r'\d', password):
        errors.append("one digit")
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        errors.append("one special character")
    
    if errors:
        auth_ns.abort(400, f"Password must contain: {', '.join(errors)}")


# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@auth_ns.route('register')
class Register(Resource):
    @auth_ns.doc('register_user', security=None)  # No auth required
    @auth_ns.expect(schemas['register_request'], validate=False)
    @auth_ns.response(201, 'Verification email sent', schemas['success_message'])
    @auth_ns.response(400, 'Validation error', schemas['error_response'])
    @auth_ns.response(409, 'User already exists', schemas['error_response'])
    def post(self):
        """Register a new user — sends a verification email before activating the account"""
        data = request.get_json()

        if not data:
            auth_ns.abort(400, 'No data provided')

        # Validate credentials
        validate_new_credentials(
            email=data.get("email"),
            username=data.get("username"),
            password=data.get("password")
        )

        # Hash password and create user (not yet activated)
        password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")
        user = user_db_interactor.create_user(
            email=data["email"],
            username=data["username"],
            password_hash=password_hash
        )

        # Generate verification token and send email
        token = user_db_interactor.create_verification_token(user.user_id)
        try:
            send_verification_email(user.email, token)
        except Exception as e:
            print(f"[mail] Failed to send verification email: {e}")

        return make_response(
            {"message": "Registration successful. Please check your email to verify your account."},
            201
        )


@auth_ns.route('verify-email')
class VerifyEmail(Resource):
    @auth_ns.doc('verify_email', security=None)
    @auth_ns.expect(schemas['verify_code_request'], validate=False)
    @auth_ns.response(200, 'Account activated', schemas['success_message'])
    @auth_ns.response(400, 'Invalid or expired code', schemas['error_response'])
    def post(self):
        """Activate an account using the 6-digit code sent to the user's email"""
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        code  = (data.get("code")  or "").strip()
        if not email or not code:
            auth_ns.abort(400, "email and code are required")

        user = user_db_interactor.consume_verification_token(email, code)
        if user is None:
            auth_ns.abort(400, "Invalid or expired verification code")

        user_db_interactor.activate_user(user.user_id)

        user_db_interactor.update_last_login(user.user_id)
        
        # Generate JWT tokens
        access_token = create_access_token(
            identity=str(user.user_id),
            additional_claims={'role': user.role}
        )
        refresh_token = create_refresh_token(identity=str(user.user_id))
        
        response = make_response({
            "message": "Email verified. Your account is now active.",
            "user": {
                "id": str(user.user_id),
                "username": user.username,
                "email": user.email,
                "role": user.role
            }
        }, 200)
        set_access_cookies(response, access_token)
        set_refresh_cookies(response, refresh_token)

        from src.orchestrator.db import chat_db_interactor
        from src.orchestrator.api.chats import _read_guest_cookie

        # Read and validate the guest cookie
        guest_identity, found = _read_guest_cookie()
        if not found:
            return response
        
        chats = chat_db_interactor.get_active_sessions(guest_session_id=guest_identity)
        if not chats:
            return response
        
        for chat in chats:
            if not chat.is_anonymous:
                auth_ns.abort(400, 'This chat is already owned by a registered user')
            from src.orchestrator.db.user_interactor import UserRepository
            if str(chat.guest_session_id) != str(UserRepository._to_uuid(guest_identity)):
                auth_ns.abort(403, 'Guest cookie does not match the owner of this chat')

        
            chat_db_interactor.claim_chat(chat.session_id, user_id=user.user_id)
        import os
        response.delete_cookie(
            'guest_access_token',
            samesite='Lax',
            secure=os.environ.get('FLASK_ENV') == 'production'
        )

        return response


@auth_ns.route('resend-verification')
class ResendVerification(Resource):
    @auth_ns.doc('resend_verification', security=None)
    @auth_ns.expect(schemas['email_verification_request'], validate=False)
    @auth_ns.response(200, 'Verification email resent', schemas['success_message'])
    @auth_ns.response(400, 'Missing email', schemas['error_response'])
    def post(self):
        """Resend a verification email to an unactivated account"""
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        if not email:
            auth_ns.abort(400, "email is required")

        user = user_db_interactor.get_query(email=email)
        if user and not user.is_activated:
            token = user_db_interactor.create_verification_token(user.user_id)
            try:
                send_verification_email(user.email, token)
            except Exception:
                pass

        return {"message": "If that address belongs to an unactivated account, a new verification email has been sent."}, 200 #always success to avoid email enumeration


@auth_ns.route('login')
class Login(Resource):
    @auth_ns.doc('login_user', security=None)  # No auth required
    @auth_ns.expect(schemas['login_request'], validate=False)
    @auth_ns.response(200, 'Login successful', schemas['login_response'])
    @auth_ns.response(400, 'Missing credentials', schemas['error_response'])
    @auth_ns.response(401, 'Invalid credentials', schemas['error_response'])
    @auth_ns.response(403, 'Account not activated', schemas['error_response'])
    def post(self):
        """Authenticate user and return JWT tokens"""
        data = request.get_json()
        login = data.get("login")
        password = data.get("password")

        if not login or not password:
            auth_ns.abort(400, "Missing credentials")

        # Fetch user from DB
        user = user_db_interactor.get_query(email=login)
        if not user:
            user = user_db_interactor.get_query(username=login)
            if not user:
                auth_ns.abort(401, "No user with such email or username exists")
        
        # Validate password
        if not bcrypt.check_password_hash(user.password_hash, password):
            auth_ns.abort(401, "Invalid password")

        # Require activation before issuing tokens
        if not user.is_activated:
            return {"message": "Account not activated. Please verify your email address.", "email": user.email}, 403

        # Update last login
        user_db_interactor.update_last_login(user.user_id)
        
        # Generate JWT tokens
        access_token = create_access_token(
            identity=str(user.user_id),
            additional_claims={'role': user.role}
        )
        refresh_token = create_refresh_token(identity=str(user.user_id))
        
        response = make_response({
            "message": "Login successful",
            "user": {
                "id": str(user.user_id),
                "username": user.username,
                "email": user.email,
                "role": user.role
            }
        }, 200)

        set_access_cookies(response, access_token)
        set_refresh_cookies(response, refresh_token)
        return response


@auth_ns.route('refresh')
class RefreshToken(Resource):
    @auth_ns.doc('refresh_token', security='Bearer')
    @auth_ns.response(200, 'Token refreshed', schemas['refresh_response'])
    @auth_ns.response(401, 'Invalid refresh token', schemas['error_response'])
    @jwt_required(refresh=True)
    def post(self):
        """Get a new access token using refresh token"""        
        identity = get_jwt_identity()
        user = user_db_interactor.get_query(uuid=identity)
        access_token = create_access_token(
            identity=identity,
            additional_claims={'role': user.role}
        )
        response = make_response({'message': 'Token refreshed'}, 200)
        set_access_cookies(response, access_token)   
        return response

@auth_ns.route('reset-password')
class ResetPassword(Resource):
    @auth_ns.doc('reset_token', security=None)
    @auth_ns.expect(schemas['password_reset_request'], validate=False)
    @auth_ns.response(200, 'Reset token sent', schemas['success_message'])
    @auth_ns.response(401, 'Email or username not found', schemas['error_response'])
    def post(self):
        data = request.get_json()
        if not data:
            auth_ns.abort(401, "No data provided")
        login = data.get('login', '')
        user = user_db_interactor.get_query(email=login)
        if not user:
            user = user_db_interactor.get_query(username=login)
        if not user:
            auth_ns.abort(400, "No account with such an email/username found")

        token = user_db_interactor.create_reset_token(user.user_id)
        try:
            send_reset_password_email(user.email, token)
        except Exception as e:
            print(f"[mail] Failed to send verification email: {e}")

        return make_response(
            {"message": "Please check your email to reset your password."},
            201
        )
    
@auth_ns.route('verify-reset-token')
class VerifyReset(Resource):
    @auth_ns.doc('verify_reset_token', security=None)
    @auth_ns.expect(schemas['new_password_request'])
    @auth_ns.response(200, 'Password reset successfully', schemas['success_message'])
    @auth_ns.response(400, 'Invalid or expired code', schemas['error_response'])
    def post(self):
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        code  = (data.get("code")  or "").strip()
        if not email or not code:
            auth_ns.abort(400, "email and code are required")
        if not data.get("password"):
            auth_ns.abort(400, "New password needed")

        validate_new_credentials(password=data['password'])
        password_hash = bcrypt.generate_password_hash(password=data['password']).decode('utf-8')

        user = user_db_interactor.consume_reset_token(email, code)
        if user is None:
            auth_ns.abort(400, "Invalid or expired reset code")

        user_db_interactor.update_user_data(user.user_id, password_hash=password_hash)
        return make_response(
            {"message": "Password reset successfully."},
            201
        )

@auth_ns.route('logout')
class Logout(Resource):
    @auth_ns.doc('logout_user', security='Bearer')
    @auth_ns.response(200, 'Logout successful', schemas['success_message'])
    @auth_ns.response(401, 'Not authenticated', schemas['error_response'])
    @jwt_required()
    def post(self):
        """Logout — clears JWT cookies server-side"""


        response = make_response(
            {"message": "Logged out successfully"}, 200
        )
        unset_jwt_cookies(response)
        return response