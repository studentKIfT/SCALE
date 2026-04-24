from __future__ import annotations

import logging
import os

from flask_jwt_extended import jwt_required, get_jwt
from flask_restx import Namespace, Resource
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.orchestrator.db.session import db_session, db_transaction
from src.orchestrator.db.models.models import LlmApiKey

log = logging.getLogger(__name__)

settings_ns = Namespace('settings', description='Admin settings management')

_PROVIDERS = [
    {'provider': 'openai',     'label': 'OpenAI',     'env_var': 'OPENAI_API_KEY'},
    {'provider': 'anthropic',  'label': 'Anthropic',  'env_var': 'ANTHROPIC_API_KEY'},
    {'provider': 'gemini',     'label': 'Gemini',     'env_var': 'GEMINI_API_KEY'},
    {'provider': 'perplexity', 'label': 'Perplexity', 'env_var': 'PERPLEXITY_API_KEY'},
]
_PROVIDER_MAP = {p['provider']: p for p in _PROVIDERS}


def _require_admin():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        settings_ns.abort(403, 'Admin access required')


def _mask_key(key: str) -> str:
    if len(key) <= 8:
        return '****'
    return key[:4] + '...' + key[-4:]


def _load_db_keys() -> dict[str, str]:
    """Return {provider: api_key} for all rows in llm_api_key."""
    with db_session() as session:
        rows = session.execute(select(LlmApiKey)).scalars().all()
        return {r.provider: r.api_key for r in rows}


def _entry(provider_info: dict, db_keys: dict) -> dict:
    raw = db_keys.get(provider_info['provider'], '')
    has_key = bool(raw)
    return {
        'provider': provider_info['provider'],
        'label': provider_info['label'],
        'env_var': provider_info['env_var'],
        'has_key': has_key,
        'key_preview': _mask_key(raw) if has_key else None,
    }


# ── GET / DELETE (bulk) ───────────────────────────────────────────────────────

@settings_ns.route('/api-keys')
class ApiKeyList(Resource):

    @jwt_required()
    def get(self):
        """List all LLM provider API key statuses (admin only)."""
        _require_admin()
        db_keys = _load_db_keys()
        return {'api_keys': [_entry(p, db_keys) for p in _PROVIDERS]}, 200

    @jwt_required()
    def delete(self):
        """Bulk-delete API keys (admin only). Body: {providers: [...]}"""
        _require_admin()
        from flask import request
        data = request.get_json(silent=True) or {}
        targets = data.get('providers', [])
        if not targets:
            settings_ns.abort(400, 'providers list is required')

        try:
            deleted = []
            with db_transaction() as session:
                for provider in targets:
                    info = _PROVIDER_MAP.get(provider)
                    if not info:
                        continue
                    row = session.get(LlmApiKey, provider)
                    if row:
                        session.delete(row)
                    os.environ.pop(info['env_var'], None)
                    deleted.append(provider)
                    _bust_provider_cache(provider)
            return {'deleted': len(deleted)}, 200
        except Exception as exc:
            log.exception('Unexpected error in bulk DELETE /admin/settings/api-keys')
            settings_ns.abort(500, f'Server error: {exc}')


# ── PUT / DELETE (single) ─────────────────────────────────────────────────────

@settings_ns.route('/api-keys/<string:provider>')
class ApiKeyItem(Resource):

    @jwt_required()
    def put(self, provider):
        """Set or update an API key (admin only). Body: {api_key: "..."}"""
        _require_admin()
        info = _PROVIDER_MAP.get(provider)
        if not info:
            settings_ns.abort(404, f'Unknown provider: {provider}')

        from flask import request
        data = request.get_json(silent=True) or {}
        api_key = (data.get('api_key') or '').strip()
        if not api_key:
            settings_ns.abort(400, 'api_key is required')

        validation_error = _validate_api_key(provider, api_key)
        if validation_error:
            settings_ns.abort(400, f"The key entered isn't an API key for the provider {info['label']}")

        try:
            stmt = (
                pg_insert(LlmApiKey)
                .values(provider=provider, api_key=api_key)
                .on_conflict_do_update(
                    index_elements=['provider'],
                    set_={'api_key': api_key},
                )
            )
            with db_transaction() as session:
                session.execute(stmt)
            os.environ[info['env_var']] = api_key
            _bust_provider_cache(provider)
            db_keys = _load_db_keys()
            return _entry(info, db_keys), 200
        except Exception as exc:
            log.exception('Unexpected error in PUT /admin/settings/api-keys/%s', provider)
            settings_ns.abort(500, f'Server error: {exc}')

    @jwt_required()
    def delete(self, provider):
        """Delete an API key (admin only)."""
        _require_admin()
        info = _PROVIDER_MAP.get(provider)
        if not info:
            settings_ns.abort(404, f'Unknown provider: {provider}')

        try:
            with db_transaction() as session:
                row = session.get(LlmApiKey, provider)
                if row:
                    session.delete(row)
            os.environ.pop(info['env_var'], None)
            _bust_provider_cache(provider)
            return {'message': f'{provider} API key deleted'}, 200
        except Exception as exc:
            log.exception('Unexpected error in DELETE /admin/settings/api-keys/%s', provider)
            settings_ns.abort(500, f'Server error: {exc}')


# ── API key validation ────────────────────────────────────────────────────────

_PROBE_MODEL = {
    'openai':     'gpt-4.1-mini',
    'anthropic':  'claude-haiku-4-5-20251001',
    'gemini':     'gemini-2.0-flash',
    'perplexity': 'sonar',
}


def _validate_api_key(provider: str, api_key: str) -> str | None:
    """
    Instantiate the provider with the given key and fire a minimal probe call.
    Returns None on success, or an error message string on failure.
    """
    try:
        if provider == 'openai':
            from src.llm_services.generation_llm.providers.openai_provider import OpenAIProvider
            p = OpenAIProvider(api_key=api_key)
        elif provider == 'anthropic':
            from src.llm_services.generation_llm.providers.claude_provider import ClaudeProvider
            p = ClaudeProvider(api_key=api_key)
        elif provider == 'gemini':
            from src.llm_services.generation_llm.providers.gemini_provider import GeminiProvider
            p = GeminiProvider(api_key=api_key)
        elif provider == 'perplexity':
            from src.llm_services.generation_llm.providers.perplexity_provider import PerplexityProvider
            p = PerplexityProvider(api_key=api_key)
        else:
            return None  # unknown provider — skip validation

        p.generate_text(
            model=_PROBE_MODEL[provider],
            instructions='You are a test assistant.',
            user_input='Reply with the single word OK.',
            temperature=0.0,
            max_output_tokens=32,
        )
        return None
    except Exception as exc:
        return str(exc)


# ── Cache invalidation ────────────────────────────────────────────────────────

def _bust_provider_cache(provider: str) -> None:
    """Remove the provider from GenerationService's instance cache."""
    try:
        from src.llm_services import ai_controller
        ai_controller.clear_provider_cache(provider)
        if provider == 'anthropic':
            ai_controller.clear_provider_cache('claude')
    except Exception:
        pass
