from flask import Flask, request, make_response, render_template
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_restx import Api
from flask_jwt_extended import JWTManager, decode_token
import os
from datetime import timedelta
from src.service_manager import main_flow_control
from src.llm_services import ai_controller

app_temp = Flask(__name__)
app_temp.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'flask-secret-key')
app_temp.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200 MB

if os.environ.get('FLASK_ENV') == 'production':
    app_temp.config['JWT_TOKEN_LOCATION'] = ['cookies']
else:
    # Allows Swagger UI's Authorize button to work during development
    app_temp.config['JWT_TOKEN_LOCATION'] = ['cookies']


app_temp.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key')
app_temp.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app_temp.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)

app_temp.config['JWT_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'
app_temp.config['JWT_COOKIE_SAMESITE'] = 'Lax'
app_temp.config['JWT_COOKIE_CSRF_PROTECT'] = False
                                                    
app_temp.config['JWT_ACCESS_COOKIE_NAME'] = 'access_token'
app_temp.config['JWT_REFRESH_COOKIE_NAME'] = 'refresh_token'

# Flask-Mail config
app_temp.config['MAIL_SERVER']   = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app_temp.config['MAIL_PORT']     = int(os.environ.get('MAIL_PORT', 587))
app_temp.config['MAIL_USE_TLS']  = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
app_temp.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', '')
app_temp.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', '')
app_temp.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME', 'noreply@scale.app')
app_temp.config['FRONTEND_URL']  = os.environ.get('FRONTEND_URL', 'http://localhost:5000')
app_temp.config['RESET_PASSWORD_PATH'] = os.environ.get('RESET_PASSWORD_PATH', '')
app_temp.config['VERIFY_EMAIL_PATH'] = os.environ.get('VERIFY_EMAIL_PATH', '')

bcrypt = Bcrypt(app_temp)
login_manager = LoginManager(app_temp)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

CORS(app_temp, 
     supports_credentials=True,
     origins=['http://localhost:5000', 'http://localhost:3000'],
     allow_headers=['Content-Type', 'Authorization'],
     expose_headers=['Set-Cookie'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

jwt = JWTManager(app_temp)

_SWAGGER_PREFIXES = ('/api/docs', '/api/swagger.json', '/api/swagger-ui')

@app_temp.before_request
def _protect_swagger():
    if not any(request.path.startswith(p) for p in _SWAGGER_PREFIXES):
        return
    token = request.cookies.get('access_token')
    authorized = False
    if token:
        try:
            claims = decode_token(token)
            authorized = claims.get('role') == 'admin'
        except Exception:
            pass
    if not authorized:
        return make_response(render_template('403.html'), 403)

# Create Flask-RESTX API with Swagger documentation
api = Api(
    app_temp,
    version='1.0',
    title='Orchestrator API',
    description='''
        Authentication is handled via **HttpOnly cookies** set automatically by the server.

        **For real users** — `access_token` cookie is set on `/auth/login` or `/auth/register`.  
        **For guests** — `guest_access_token` cookie is set automatically on first `POST /chats`.  
        **Token refresh** — call `POST /auth/refresh` while the `refresh_token` cookie is present.  
        **Logout** — call `POST /auth/logout` to clear all cookies server-side.

        > Swagger UI cannot send cookies directly. For manual testing here, use the
        > **Authorize** button and paste an access token as `Bearer <token>` — this requires
        > `"headers"` to be temporarily added to `JWT_TOKEN_LOCATION` in dev config only.
    ''',
    doc='/api/docs',
    authorizations={
        'CookieAuth': {
            'type': 'apiKey',
            'in': 'cookie',
            'name': 'access_token',             # Real user cookie
            'description': 'HttpOnly cookie set automatically on login/register. '
                           'Browser sends it on every request — no manual action needed.'
        },
        'GuestCookieAuth': {
            'type': 'apiKey',
            'in': 'cookie',
            'name': 'guest_access_token',       # Guest cookie
            'description': 'HttpOnly cookie set automatically on first chat creation. '
                           'Valid for 24 hours, not refreshable.'
        },
        'BearerDev': {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': '[DEV ONLY] Paste a token as "Bearer <token>" to test '
                           'endpoints manually in Swagger UI, since Swagger cannot '
                           'send HttpOnly cookies. Remove "headers" from '
                           'JWT_TOKEN_LOCATION in production.'
        }
    },
    security=[                                  
        {'CookieAuth': []},                     
        {'GuestCookieAuth': []},
        {'BearerDev': []}
    ]
)

# Import namespace from users.py and add it to the API
from src.orchestrator.api.auth import auth_ns
from src.orchestrator.api.users import users_ns
from src.orchestrator.api.chats import chats_ns
from src.orchestrator.api.knowledge import kb_ns
from src.orchestrator.api.uploads import uploads_ns
from src.orchestrator.api.settings import settings_ns
from src.orchestrator.service.email_service import mail
api.add_namespace(auth_ns, path='/auth/')
api.add_namespace(users_ns, path='/users/')
api.add_namespace(chats_ns, path='/sessions/')
api.add_namespace(kb_ns, path='/kb/')
api.add_namespace(uploads_ns, path='/files/')
api.add_namespace(settings_ns, path='/admin/settings/')
mail.init_app(app_temp)




from src.orchestrator.db import user_db_interactor

@login_manager.user_loader
def load_user(user_id):
    if not user_id:
        return None
    return user_db_interactor.get_query(uuid=user_id)

@login_manager.unauthorized_handler
def unauthorized():
    """Return JSON instead of redirecting for API calls"""
    return {
        'error': 'Authentication required',
        'message': 'Please login to access this endpoint'
    }, 401

@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    """Load user from DB — returns None for unactivated accounts, blocking access."""
    identity = jwt_data["sub"]
    user = user_db_interactor.get_query(uuid=identity)
    if user is not None and not user.is_activated:
        return None
    return user

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    """Handle expired tokens - triggers frontend refresh"""
    return {'error': 'Token expired', 'message': 'Please refresh your token'}, 401

@jwt.unauthorized_loader
def unauthorized_callback(error):
    """Handle missing tokens"""
    return {'error': 'Authorization required'}, 401


def seed_default_admin() -> None:
    """Create the default admin account on startup if it does not already exist."""
    username = os.environ.get('DEFAULT_ADMIN_USERNAME')
    email    = os.environ.get('DEFAULT_ADMIN_EMAIL')
    password = os.environ.get('DEFAULT_ADMIN_PASSWORD')

    if not username or not email or not password:
        return  # env vars not configured

    if user_db_interactor.get_query(email=email):
        return  # account already exists

    password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    user = user_db_interactor.create_user(
        email=email,
        username=username,
        password_hash=password_hash,
        role='admin',
    )
    user_db_interactor.activate_user(user.user_id)
    print(f"[seed] Default admin created: {user.username} ({user.email})")

def load_default_rag_documentation() -> None:
    user = user_db_interactor.get_query(username=os.environ.get('DEFAULT_ADMIN_USERNAME'))
    
    doc_id = main_flow_control.ingest_document_from_knowledgebase('ngspice-45-manual.pdf', user_id=user.user_id)
    ai_controller.reindex()

if not user_db_interactor.get_query(username=os.environ.get('DEFAULT_ADMIN_USERNAME')):
    with app_temp.app_context():
        try:
            seed_default_admin()
        except Exception as exc:
            print(f"[seed] Warning: could not seed default admin — {exc}")

        try:
            load_default_rag_documentation()
        except Exception as exc:
            print(f"[load] Warning: could not load the default database — {exc}")

app = app_temp


