import json
from flask import request, make_response, Response
from flask_restx import Namespace, Resource, reqparse
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    get_jwt,
    verify_jwt_in_request,
    decode_token,
    create_access_token
)
from src.orchestrator.api.schemas import get_chat_schemas
from src.orchestrator.db import chat_db_interactor
from src.service_manager import main_flow_control
from datetime import timedelta
import uuid
import os

chats_ns = Namespace('chats', description='Chat session and message operations')
schemas = get_chat_schemas(chats_ns)


# ============================================================================
# QUERY PARSERS
# ============================================================================

history_parser = reqparse.RequestParser()
history_parser.add_argument('limit', type=int, required=False, default=5,
                            help='Number of messages to load per request')
history_parser.add_argument('before_id', type=str, required=False,
                            help='Message UUID to load history before (cursor for pagination)')


# ============================================================================
# GUEST TOKEN HELPERS
# ============================================================================

GUEST_COOKIE_NAME = 'guest_access_token'
GUEST_TOKEN_TTL   = timedelta(hours=24)


def _mint_guest_token(response: Response) -> str:
    """
    Generate a fresh guest identity and JWT, then set it as an HttpOnly cookie
    on the provided response object.

    The cookie is intentionally named 'guest_access_token' (not 'access_token')
    so it can coexist with a real user's access cookie during the claim flow —
    login sets 'access_token', this sets 'guest_access_token', so neither
    overwrites the other.

    Returns the new guest identity string (e.g. "guest_<uuid>").
    """
    guest_id = f"guest_{uuid.uuid4()}"
    token = create_access_token(
        identity=guest_id,
        additional_claims={'role': 'guest', 'is_guest': True},
        expires_delta=GUEST_TOKEN_TTL
    )
    response.set_cookie(
        GUEST_COOKIE_NAME,
        token,
        httponly=True,
        samesite='Lax',
        secure=os.environ.get('FLASK_ENV') == 'production',
        max_age=int(GUEST_TOKEN_TTL.total_seconds())
    )
    return guest_id


def _read_guest_cookie() -> tuple[str, bool]:
    """
    Attempt to read and validate the guest_access_token cookie.

    Returns (guest_identity, True) on success.
    Returns (None, False) if the cookie is absent, invalid, or expired.
    """
    token_str = request.cookies.get(GUEST_COOKIE_NAME)
    if not token_str:
        return None, False
    try:
        claims = decode_token(token_str)
        if not claims.get('is_guest'):
            return None, False
        return claims['sub'], True
    except Exception:
        return None, False


# ============================================================================
# IDENTITY RESOLUTION
# ============================================================================

def get_current_identity() -> tuple[str, bool]:
    """
    Resolve caller identity from cookies for ALL routes except ChatList.post.

    Priority:
      1. 'access_token' cookie   → real authenticated user
      2. 'guest_access_token' cookie → guest session

    Aborts with 401 if neither cookie is present or valid.
    Returns: (identity: str, is_guest: bool)
    """
    # Try real user cookie first
    try:
        verify_jwt_in_request(locations=['cookies'])
        claims = get_jwt()
        # A guest cookie should never be named 'access_token', but guard anyway
        if not claims.get('is_guest', False):
            return get_jwt_identity(), False
    except Exception:
        pass

    # Try guest cookie
    guest_identity, found = _read_guest_cookie()
    if found:
        return guest_identity, True

    chats_ns.abort(401, 'Authentication required — no valid session cookie found')


def ensure_identity(response: Response) -> tuple[str, bool]:
    """
    Like get_current_identity() but used ONLY in ChatList.post (chat creation).

    If no valid cookie exists at all (brand new visitor), this mints a fresh
    guest token and writes it onto `response` before returning, so the cookie
    is delivered to the browser alongside the created chat.

    Returns: (identity: str, is_guest: bool)
    """
    # Try real user cookie
    try:
        verify_jwt_in_request(locations=['cookies'])
        claims = get_jwt()
        if not claims.get('is_guest', False):
            return get_jwt_identity(), False
    except Exception:
        pass

    # Try existing guest cookie
    guest_identity, found = _read_guest_cookie()
    if found:
        return guest_identity, True

    # No session at all — mint a guest token on the fly and set it on the response
    guest_identity = _mint_guest_token(response)
    return guest_identity, True


# ============================================================================
# OWNERSHIP GUARD
# ============================================================================

def get_chat_or_403(session_id: str, identity: str, is_guest: bool):
    """
    Fetch a chat session and verify the caller owns it.

    Real users  → matched by chat.user.user_id via the SQLAlchemy relationship.
    Guest users → matched by chat.guest_session_id.

    Aborts with 404 if not found, 403 if owned by someone else.
    """
    chat = chat_db_interactor.get_session_by_id(session_id)
    if not chat:
        chats_ns.abort(404, f'Chat session {session_id} not found')

    if is_guest:
        from src.orchestrator.db.user_interactor import UserRepository
        if chat.guest_session_id is None or str(chat.guest_session_id) != str(UserRepository._to_uuid(identity)):
            chats_ns.abort(403, 'You do not have access to this chat session')
    else:
        if chat.user_id is None or str(chat.user_id) != str(identity):
            chats_ns.abort(403, 'You do not have access to this chat session')

    return chat


# ============================================================================
# SERIALIZATION HELPERS
# ============================================================================

def _serialize_chat(chat, message_count: int = 0) -> dict:
    """Serialize a ChatSession to a dict matching chat_session_response schema."""
    return {
        'session_id': str(chat.session_id),
        'title': chat.title,
        'created_at': chat.created_at.isoformat(),
        'updated_at': chat.updated_at.isoformat(),
        'message_count': message_count,
        'is_anonymous': chat.is_anonymous
    }


def _serialize_message(m) -> dict:
    """
    Serialize a ChatMessage to the history item format.

    """
    spice = m.spice_outputs[-1] if m.spice_outputs else None

    artifacts = [
        ia.artifact
        for interaction in m.interactions
        for ia in interaction.artifacts
    ]

    return {
        'message_id': str(m.message_id),
        'role': m.role,
        'text': m.user_text,
        'created_at': m.created_at.isoformat(),
        'spice': {
            'spice_id': str(spice.spice_id),
            'spice_text': spice.spice_text,
            'status': spice.status,
            'created_at': spice.created_at.isoformat()
        } if spice else None,
        'artifacts': [
            {
                'artifact_id': str(a.artifact_id),
                'artifact_type': a.artifact_type,
                'mime_type': a.mime_type,
                'storage_uri': f"/files/artifacts/{a.artifact_id}",
                'size_bytes': a.size_bytes,
                'created_at': a.created_at.isoformat()
            }
            for a in artifacts
        ]
    }


def _serialize_message_with_response(m) -> list[dict]:
    """
    Serialize a ChatMessage and split user message + assistant response into separate items.
    
    For history loading, if a user message has SPICE outputs, return them as a separate
    assistant message so the UI renders them as distinct conversation turns.
    
    Returns:
        List of message dicts:
        - [user_message] if no SPICE outputs
        - [user_message, assistant_message] if SPICE outputs exist
    """
    result = []
    
    # Always include the user message
    user_msg = {
        'message_id': str(m.message_id),
        'role': 'user',
        'text': m.user_text,
        'created_at': m.created_at.isoformat(),
    }
    result.append(user_msg)
    
    # If there's a SPICE output, create a separate assistant message
    spice = m.spice_outputs[-1] if m.spice_outputs else None
    if spice:
        artifacts = [
            ia.artifact
            for interaction in m.interactions
            for ia in interaction.artifacts
        ]
        
        assistant_msg = {
            'message_id': f"{m.message_id}_response",  # Derived ID for assistant response
            'role': 'assistant',
            'text': spice.spice_text,  # The generated SPICE code
            'created_at': spice.created_at.isoformat(),
            'spice': {
                'spice_id': str(spice.spice_id),
                'spice_text': spice.spice_text,
                'status': spice.status,
                'created_at': spice.created_at.isoformat()
            },
            'artifacts': [
                {
                    'artifact_id': str(a.artifact_id),
                    'artifact_type': a.artifact_type,
                    'mime_type': a.mime_type,
                    'storage_uri': f"/files/artifacts/{a.artifact_id}",
                    'size_bytes': a.size_bytes,
                    'created_at': a.created_at.isoformat()
                }
                for a in artifacts
            ]
        }
        result.append(assistant_msg)
    
    return result


# ============================================================================
# ROUTES: CHAT SESSIONS
# ============================================================================

@chats_ns.route('')
class ChatList(Resource):

    @chats_ns.doc('list_chats',
                  description='Real users get their saved chats. '
                              'Guests get only their current-session chats.')
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    @chats_ns.marshal_with(schemas['chat_list_response'])
    def get(self):
        """List all chats for the current caller (real user or guest)"""
        identity, is_guest = get_current_identity()

        chats = (
            chat_db_interactor.get_active_sessions(guest_session_id=identity)
            if is_guest else
            chat_db_interactor.get_active_sessions(user_id=identity)
        )

        counts = chat_db_interactor.get_message_counts([c.session_id for c in chats])
        return {
            'chats': [_serialize_chat(c, counts.get(c.session_id, 0)) for c in chats],
            'total': len(chats)
        }, 200

    @chats_ns.doc('create_chat')
    @chats_ns.expect(schemas['chat_create_request'])
    @chats_ns.response(201, 'Chat created', schemas['chat_session_response'])
    @chats_ns.response(400, 'Bad request', schemas['error_response'])
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    def post(self):
        """
        Create a new chat session.

        If the caller has no session cookie at all, a guest token is
        automatically minted and returned as 'guest_access_token' cookie
        alongside the response. The frontend does not need to call a separate
        guest-session endpoint first.

        Note: marshal_with is intentionally omitted here — we must return a
        full Response object to attach the guest cookie, so we serialize
        manually via _serialize_chat().
        """
        data = request.get_json()
        if not data:
            chats_ns.abort(400, 'No data provided')

        # Build the response object early so ensure_identity can attach a
        # guest cookie to it if this is a brand new visitor
        response = make_response()
        identity, is_guest = ensure_identity(response)

        if is_guest:
            chat = chat_db_interactor.create_session(
                title=data.get('title', 'New Chat'),
                guest_session_id=identity,
            )
        else:
            chat = chat_db_interactor.create_session(
                title=data.get('title', 'New Chat'),
                user_id=identity,
            )

        chat_data = _serialize_chat(chat)
        chat_data['message_count'] = 0     # Brand new session always has 0

        response.status_code = 201
        response.data = json.dumps(chat_data)
        response.content_type = 'application/json'
        return response


# ============================================================================
# ROUTES: SINGLE CHAT SESSION
# ============================================================================

@chats_ns.route('<string:session_id>')
@chats_ns.param('session_id', 'The chat session UUID')
class ChatSessionResource(Resource):

    @chats_ns.doc('delete_chat')
    @chats_ns.response(403, 'Forbidden', schemas['error_response'])
    @chats_ns.response(404, 'Chat not found', schemas['error_response'])
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    @chats_ns.marshal_with(schemas['success_response'])
    def delete(self, session_id):
        """Delete an entire chat session and all its messages and artifacts"""
        identity, is_guest = get_current_identity()
        get_chat_or_403(session_id, identity, is_guest)

        chat_db_interactor.soft_delete_session(session_id)
        chat_db_interactor.hard_delete_session(session_id=session_id)
        return {'message': f'Chat {session_id} deleted successfully'}, 200



# ============================================================================
# GUEST SESSION CLEANUP
# ============================================================================

@chats_ns.route('guest-session')
class GuestSessionResource(Resource):

    @chats_ns.doc('clear_guest_session',
                  description='Call this after all guest chats have been claimed '
                              'to remove the guest_access_token cookie.')
    @chats_ns.response(200, 'Guest session cleared', schemas['success_response'])
    def delete(self):
        """Clear the guest_access_token cookie once all chats have been claimed"""
        guest_identity, found = _read_guest_cookie()
        response = make_response({'message': 'Guest session cleared'}, 200)
        if not found:
            response.delete_cookie(
                GUEST_COOKIE_NAME,
                samesite='Lax',
                secure=os.environ.get('FLASK_ENV') == 'production'
            )
            return response
        
        chats = chat_db_interactor.get_all_guest_sessions(guest_identity)
        for chat in chats:
            if not chat.is_anonymous:
                chats_ns.abort(400, 'This chat is already owned by a registered user')
            from src.orchestrator.db.user_interactor import UserRepository
            if str(chat.guest_session_id) != str(UserRepository._to_uuid(guest_identity)):
                chats_ns.abort(403, 'Guest cookie does not match the owner of this chat')
            chat_db_interactor.hard_delete_session(chat.session_id)

        response.delete_cookie(
            GUEST_COOKIE_NAME,
            samesite='Lax',
            secure=os.environ.get('FLASK_ENV') == 'production'
        )
        return response


# ============================================================================
# ROUTES: CHAT HISTORY (PAGINATION)
# ============================================================================

@chats_ns.route('<string:session_id>')
@chats_ns.param('session_id', 'The chat session UUID')
class ChatHistoryResource(Resource):

    @chats_ns.doc('get_chat_history')
    @chats_ns.expect(history_parser)
    @chats_ns.response(403, 'Forbidden', schemas['error_response'])
    @chats_ns.response(404, 'Chat not found', schemas['error_response'])
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    @chats_ns.marshal_with(schemas['chat_history_response'])
    def get(self, session_id):
        """
        Get paginated chat history

        - First call: omit before_id to get the latest limit messages.
        - Subsequent calls: pass any message_id (user or assistant response) from the previous batch as before_id.
        - has_more tells the frontend whether older messages exist.
        
        Notes:
        - If before_id is a derived response ID (ends with _response), we extract the base message ID.
        - Pagination is based on the original DB messages, not the flattened UI messages.
        """
        identity, is_guest = get_current_identity()
        chat = get_chat_or_403(session_id, identity, is_guest)

        args = history_parser.parse_args()
        limit = args.get('limit')
        before_id = args.get('before_id')
        

        if before_id and before_id.endswith('_response'):
            before_id = before_id[:-len('_response')]


        messages = chat_db_interactor.get_history(session_id, limit + 1, before_id)

        has_more = len(messages) > limit
        if has_more:
            messages = messages[:-1]

        messages = list(reversed(messages))     


        flattened_history = []
        for m in messages:
            flattened_history.extend(_serialize_message_with_response(m))

        return {
            'session_id': session_id,
            'title': chat.title,
            'has_more': has_more,
            'history': flattened_history
        }, 200
    
    @chats_ns.doc('send_message')
    @chats_ns.expect(schemas['message_send_request'])
    @chats_ns.response(403, 'Forbidden', schemas['error_response'])
    @chats_ns.response(404, 'Chat not found', schemas['error_response'])
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    @chats_ns.marshal_with(schemas['interaction_response'], code=201)
    def post(self, session_id):
        """Send a new message and receive the AI response"""
        identity, is_guest = get_current_identity()
        get_chat_or_403(session_id, identity, is_guest)

        data = request.get_json()
        if not data or not data.get('text'):
            chats_ns.abort(400, 'Message text is required')
        refinement_id = data.get('refinement')



        user_message = chat_db_interactor.create_message(
            session_id=session_id,
            role='user',
            text=data['text']
        )

        prompt = data['text']
        if refinement_id:
            prior_spice = chat_db_interactor.get_spice_by_interaction_id(refinement_id)
            if prior_spice:
                prompt = (
                    f"Previous SPICE netlist to refine:\n{prior_spice}\n\n"
                    f"Refinement instructions: {data['text']}"
                )
                
        report = main_flow_control.attempt_generation(
            prompt,
            session_id=session_id,
            message_id=user_message.message_id,
            provider=data.get('provider'),
            model_override=data.get('model') or None
        )
        return report.as_interaction_response(), 201



    @chats_ns.doc('delete_message')
    @chats_ns.response(403, 'Forbidden', schemas['error_response'])
    @chats_ns.response(404, 'Chat or message not found', schemas['error_response'])
    @chats_ns.response(401, 'Not authenticated', schemas['error_response'])
    @chats_ns.marshal_with(schemas['success_response'])
    def delete(self, session_id, message_id):
        """Delete a specific message and its outputs (works for guests too)"""
        identity, is_guest = get_current_identity()
        get_chat_or_403(session_id, identity, is_guest)

        message = chat_db_interactor.get_message_by_id(message_id)
        if not message:
            chats_ns.abort(404, f'Message {message_id} not found')
        if str(message.session_id) != str(session_id):
            chats_ns.abort(403, 'Message does not belong to this chat session')

        chat_db_interactor.delete_message(message_id)
        return {'message': f'Message {message_id} deleted successfully'}, 200


# ============================================================================
# ROUTES: LLM PROVIDERS
# ============================================================================

@chats_ns.route('providers')
class LLMProviders(Resource):

    @chats_ns.doc('list_providers', security=None)
    @chats_ns.response(200, 'List of available LLM providers')
    def get(self):
        """Return LLM providers that have a valid API key (or base URL) configured."""
        from sqlalchemy import select
        from src.orchestrator.db.session import db_session
        from src.orchestrator.db.models.models import LlmApiKey

        # Read from DB so the list is consistent across all gunicorn workers
        # and reflects keys added/deleted via the admin UI without a restart.
        # 'anthropic' is stored in the DB but exposed to the UI as 'claude'.
        _DB_TO_UI = {
            'openai':     'openai',
            'perplexity': 'perplexity',
            'gemini':     'gemini',
            'anthropic':  'claude',
        }
        with db_session() as session:
            stored = {r.provider for r in session.execute(select(LlmApiKey)).scalars()}

        available = [ui for db, ui in _DB_TO_UI.items() if db in stored]

        # Ollama uses a local server — always include it when a base URL is set
        if os.getenv('OLLAMA_BASE_URL', '').strip():
            available.append('ollama')
        return {'providers': available}, 200


@chats_ns.route('providers/<string:provider>/models')
class LLMProviderModels(Resource):

    @chats_ns.doc('list_provider_models', security=None)
    @chats_ns.response(200, 'List of available models for the provider')
    @chats_ns.response(404, 'Provider not found or not configured')
    def get(self, provider):
        """Return available models for a specific provider.
        For Ollama, queries the local server. For other providers, returns the default model."""
        from src.llm_services.generation_llm.providers.ollama_provider import OllamaProvider

        _DEFAULT_MODELS = {
            'openai':     ['gpt-4.1-mini'],
            'perplexity': ['sonar'],
            'gemini':     ['gemini-2.0-flash'],
            'claude':     ['claude-haiku-4-5-20251001'],
            'anthropic':  ['claude-haiku-4-5-20251001'],
        }

        if provider == 'ollama':
            if not os.getenv('OLLAMA_BASE_URL', '').strip():
                chats_ns.abort(404, 'Ollama is not configured')
            try:
                models = OllamaProvider().list_models()
            except Exception as exc:
                return {'models': [], 'error': str(exc)}, 200
            return {'models': models}, 200

        if provider not in _DEFAULT_MODELS:
            chats_ns.abort(404, f'Unknown provider: {provider}')
        return {'models': _DEFAULT_MODELS[provider]}, 200
