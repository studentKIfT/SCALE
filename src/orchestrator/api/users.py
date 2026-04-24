from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy.exc import IntegrityError
import re
from src.orchestrator.api import bcrypt
from src.orchestrator.api.schemas import get_user_schemas
from src.orchestrator.db import user_db_interactor

users_ns = Namespace('users', description='User account management')

schemas = get_user_schemas(users_ns)


# ============================================================================
# USER ACCOUNT ENDPOINTS
# ============================================================================

@users_ns.route('me')
class Account(Resource):
    @users_ns.doc('get_current_user', 
                  security='Bearer',
                  description='Get current user profile. Requires JWT token in Authorization header.')
    @users_ns.response(200, 'Current user information', schemas['account_response'])
    @users_ns.response(401, 'Not authenticated', schemas['error_response'])
    @jwt_required()
    def get(self):
        """Get current authenticated user information"""
        # Get user ID from JWT token
        user_id = get_jwt_identity()
        user = user_db_interactor.get_query(uuid=user_id)
        
        if not user:
            users_ns.abort(404, 'User not found')
        
        # Get preferences
        preferences = user_db_interactor.get_preferences(user.user_id)
        preferences_dict = {
            'theme': preferences.theme if preferences else None,
            'llm_model': preferences.llm_model if preferences else None,
            'settings_json': preferences.settings_json if preferences else None,
            'updated_at': preferences.updated_at.isoformat() if preferences and preferences.updated_at else None
        }

        user_response = {
            "id": str(user.user_id),
            "username": user.username,
            "email": user.email,
            "role": user.role,
        }
        
        return {
            'account': user_response,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "preferences": preferences_dict
        }, 200


@users_ns.route('me/update')
class AccountUpdate(Resource):
    @users_ns.doc('update_current_user', security='Bearer')
    @users_ns.expect(schemas['account_update_request'], validate=False)
    @users_ns.response(200, 'Profile updated successfully', schemas['account_update_response'])
    @users_ns.response(409, 'Email or username already in use', schemas['error_response'])
    @users_ns.response(401, 'Not authenticated', schemas['error_response'])
    @jwt_required()  
    def put(self):
        """Update current user account settings"""
        # Get user ID from JWT token
        user_id = get_jwt_identity()
        user = user_db_interactor.get_query(uuid=user_id)
        
        if not user:
            users_ns.abort(404, 'User not found')
        
        data = request.get_json()
        
        if not data:
            users_ns.abort(400, 'No data provided')

        updates = {}

        # Validate email
        if "email" in data:
            if data["email"] != user.email:
                if user_db_interactor.get_query(email=data["email"]):
                    users_ns.abort(409, 'Email already in use')
                updates["email"] = data["email"]

        # Validate username
        if "username" in data:
            if data["username"] != user.username:
                if user_db_interactor.get_query(username=data["username"]):
                    users_ns.abort(409, 'Username already in use')
                updates["username"] = data["username"]

        # Validate and hash password
        if "password" in data:
            password = data['password']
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
                users_ns.abort(400, f"Password must contain: {', '.join(errors)}")
            updates["password_hash"] = bcrypt.generate_password_hash(password).decode('utf-8')

        if updates:
            try:
                user_db_interactor.update_user_data(user_id=user.user_id, **updates)
            except IntegrityError:              
                users_ns.abort(409, "Email or username already in use")

        updated = user_db_interactor.get_query(uuid=user.user_id)
        return {
            "message": "Profile updated successfully",
            "user": {
                "id": str(updated.user_id),
                "username": updated.username,
                "email": updated.email,
                "role": updated.role
            }
        }, 200


# ============================================================================
# ADMIN ENDPOINTS
# ============================================================================

@users_ns.route('admin/list')
class AdminList(Resource):
    @users_ns.doc('list_admins', security='BearerDev')
    @users_ns.response(200, 'List of admin users')
    @users_ns.response(403, 'Admin access required')
    @jwt_required()
    def get(self):
        """List all users with admin role (admin only)."""
        claims = get_jwt()
        if claims.get('role') != 'admin':
            users_ns.abort(403, 'Admin access required')
        admins = user_db_interactor.list_admins()
        return {
            'admins': [
                {
                    'id': str(u.user_id),
                    'username': u.username,
                    'email': u.email,
                }
                for u in admins
            ]
        }, 200


@users_ns.route('admin/promote')
class AdminPromote(Resource):
    @users_ns.doc('promote_user_to_admin', security='BearerDev')
    @users_ns.expect(schemas['admin_promote_request'], validate=False)
    @users_ns.response(200, 'User promoted to admin', schemas['success_message'])
    @users_ns.response(400, 'Missing identifier', schemas['error_response'])
    @users_ns.response(403, 'Admin access required', schemas['error_response'])
    @jwt_required()
    def post(self):
        """Promote a user to admin role by email or username (admin only)."""
        claims = get_jwt()
        if claims.get('role') != 'admin':
            users_ns.abort(403, 'Admin access required')

        data = request.get_json()
        if not data:
            users_ns.abort(400, 'No data provided')

        email = data.get('email')
        username = data.get('username')

        if not email and not username:
            users_ns.abort(400, 'Provide email or username')

        target = None
        if email:
            target = user_db_interactor.get_query(email=email)
        if not target and username:
            target = user_db_interactor.get_query(username=username)

        if not target:
            users_ns.abort(400, 'User not found')

        user_db_interactor.set_admin(target.user_id)
        return {'message': f'User {target.username} promoted to admin'}, 200

@users_ns.route('admin/strip')
class AdminPromote(Resource):
    @users_ns.doc('promote_user_to_admin', security='BearerDev')
    @users_ns.expect(schemas['admin_promote_request'], validate=False)
    @users_ns.response(200, 'User stripped from admin rights', schemas['success_message'])
    @users_ns.response(400, 'Missing identifier', schemas['error_response'])
    @users_ns.response(403, 'Admin access required', schemas['error_response'])
    @jwt_required()
    def post(self):
        """Strip a user from admin role by email or username (admin only)."""
        claims = get_jwt()
        if claims.get('role') != 'admin':
            users_ns.abort(403, 'Admin access required')

        data = request.get_json()
        if not data:
            users_ns.abort(400, 'No data provided')

        email = data.get('email')
        username = data.get('username')

        if not email and not username:
            users_ns.abort(400, 'Provide email or username')

        target = None
        if email:
            target = user_db_interactor.get_query(email=email)
        if not target and username:
            target = user_db_interactor.get_query(username=username)

        if not target:
            users_ns.abort(400, 'User not found')

        if str(target.user_id) == get_jwt_identity():
            users_ns.abort(403, 'You cannot strip your own admin rights')

        user_db_interactor.strip_admin(target.user_id)
        return {'message': f'User {target.username} stripped from admin role'}, 200

