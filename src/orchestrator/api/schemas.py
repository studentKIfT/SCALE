from flask_restx import fields, Namespace

def get_user_schemas(namespace: Namespace):
    """
    Define all user-related request/response models.
    Takes a namespace as parameter to bind models to it.
    """
    
    # Request models
    register_request = namespace.model('RegisterRequest', {
        'username': fields.String(required=True, description='User full name', example='John Doe'),
        'email': fields.String(required=True, description='User email address', example='john@example.com'),
        'password': fields.String(required=True, description='User password', example='SecurePass123!')
    })

    login_request = namespace.model('LoginRequest', {
        'login': fields.String(required=True, description='Username or email', example='john@example.com'),
        'password': fields.String(required=True, description='User password', example='SecurePass123!')
    })

    account_update_request = namespace.model('AccountUpdateRequest', {
        'email': fields.String(description='New email address', example='newemail@example.com'),
        'username': fields.String(description='New username', example='newusername'),
        'password': fields.String(description='New password', example='khbd2iu3g986guriGiub!')
    })

    email_verification_request = namespace.model('ResendVerification', {
        'email': fields.String(description='Email address to be verificated', example='john@example.com')
    })

    password_reset_request = namespace.model('ResetPassword', {
        'login': fields.String(description='Login credential', example='john@example.com')
    })

    new_password_request = namespace.model('VerifyReset', {
        'email':    fields.String(required=True, description='Email the code was sent to', example='john@example.com'),
        'code':     fields.String(required=True, description='6-digit reset code', example='482910'),
        'password': fields.String(required=True, description='New password', example='aklsdjb1kblk97AShbdds!')
    })

    verify_code_request = namespace.model('VerifyCode', {
        'email': fields.String(required=True, description='Email the code was sent to', example='john@example.com'),
        'code':  fields.String(required=True, description='6-digit verification code', example='391047'),
    })

    # Response models
    user_response = namespace.model('UserResponse', {
        'id': fields.String(description='User ID (UUID)'),
        'username': fields.String(description='Username'),
        'email': fields.String(description='Email address'),
        'role': fields.String(description='User role', enum=['user', 'admin', 'developer'], example='user'),
    })

    login_response = namespace.model('LoginResponse', {
        'message': fields.String(description='Success message', example='Login successful'),
        'user': fields.Nested(user_response)
    })


    preferences_model = namespace.model('UserPreferences', {
        'theme': fields.String(description='UI theme preference', example='dark'),
        'llm_model': fields.String(description='Preferred LLM model', example='gpt-4'),
        'settings_json': fields.Raw(description='Additional settings as JSON', example={'notifications': True}),
        'updated_at': fields.String(description='Updated preferences timestamp')
    })

    account_response = namespace.model('AccountResponse', {
        'account': fields.Nested(user_response, description='User account'),
        'created_at': fields.String(description='Account creation timestamp'),
        'preferences': fields.Nested(preferences_model, description='User preferences')
    })

    account_update_response = namespace.model('AccountUpdateResponse', {
        'message': fields.String(description='Success message', example='Profile updated'),
        'email': fields.String(description='Updated email address'),
        'username': fields.String(description='Updated username'),
        'password': fields.String(description='Updated password')
    })

    refresh_response = namespace.model('RefreshTokenResponse', {
        'access_token': fields.String(
            required=True,
            description='New JWT access token (valid for 1 hour)',
            example='eyJh.new_signature'
        ),
        'token_type': fields.String(
            required=True,
            description='Token type (always "Bearer")',
            example='Bearer'
        )
    })

    # Common models
    error_response = namespace.model('ErrorResponse', {
        'error': fields.String(description='Error type', example='Missing credentials'),
        'message': fields.String(description='Detailed error message', example='Please provide both email and password')
    })

    success_message = namespace.model('SuccessMessage', {
        'message': fields.String(description='Success message')
    })

    admin_promote_request = namespace.model('AdminPromoteRequest', {
        'email': fields.String(description='Email of the user to promote',
                               example='user@example.com'),
        'username': fields.String(description='Username of the user to promote',
                                  example='johndoe'),
    })

    return {
        'register_request': register_request,
        'login_request': login_request,
        'account_update_request': account_update_request,
        'email_verification_request': email_verification_request,
        'password_reset_request': password_reset_request,
        'new_password_request': new_password_request,
        'verify_code_request': verify_code_request,
        'user_response': user_response,
        'login_response': login_response,
        'account_response': account_response,
        'account_update_response': account_update_response,
        'refresh_response': refresh_response,
        'error_response': error_response,
        'success_message': success_message,
        'admin_promote_request': admin_promote_request,
    }


def get_kb_schemas(namespace: Namespace):
    """
    Define all knowledge-base request/response models.
    Takes a namespace as parameter to bind models to it.
    """

    kb_document_register_request = namespace.model('KbDocumentRegisterRequest', {
        'name': fields.String(required=True, description='Document name', example='power-electronics.pdf'),
        'source_type': fields.String(required=True, description='Source type: PDF, MD or TXT', example='PDF'),
        'sha256': fields.String(description='SHA-256 hash (optional for local files)',
                                example='a3f1...'),
    })

    kb_document_delete_request = namespace.model('KbDocumentDeleteRequest', {
        'document_id': fields.String(required=True, description='UUID of the document to delete',
                                     example='550e8400-e29b-41d4-a716-446655440000'),
    })

    kb_document_status_request = namespace.model('KbDocumentStatusRequest', {
        'status': fields.String(required=True,
                                description='New status: PENDING, ACTIVE or DEPRECATED',
                                example='ACTIVE'),
    })

    kb_document_response = namespace.model('KbDocumentResponse', {
        'document_id': fields.String(description='Document UUID'),
        'name': fields.String(description='Document name'),
        'source_type': fields.String(description='Source type'),
        'storage_uri': fields.String(description='Storage URI'),
        'status': fields.String(description='Document status'),
        'sha256': fields.String(description='SHA-256 hash'),
        'uploaded_by': fields.String(description='Uploader user UUID'),
        'created_at': fields.String(description='Creation timestamp'),
    })

    kb_document_list_response = namespace.model('KbDocumentListResponse', {
        'documents': fields.List(fields.Nested(kb_document_response)),
        'total': fields.Integer(description='Total number of documents'),
    })

    kb_chunk_response = namespace.model('KbChunkResponse', {
        'chunk_id': fields.String(description='Chunk UUID'),
        'document_id': fields.String(description='Parent document UUID'),
        'chunk_index': fields.Integer(description='Chunk position index'),
        'chunk_text': fields.String(description='Chunk text content'),
        'metadata_json': fields.Raw(description='Additional metadata'),
        'created_at': fields.String(description='Creation timestamp'),
    })

    kb_chunk_list_response = namespace.model('KbChunkListResponse', {
        'document_id': fields.String(description='Document UUID'),
        'chunks': fields.List(fields.Nested(kb_chunk_response)),
        'total': fields.Integer(description='Total number of chunks'),
    })

    kb_job_create_request = namespace.model('KbJobCreateRequest', {
        'job_type': fields.String(required=True, description='Job type: INGEST or SYNC', example='INGEST'),
    })

    kb_job_fail_request = namespace.model('KbJobFailRequest', {
        'error': fields.String(required=True, description='Error description',
                               example='Embedding service unreachable'),
    })

    kb_job_response = namespace.model('KbJobResponse', {
        'job_id': fields.String(description='Job UUID'),
        'job_type': fields.String(description='Job type'),
        'status': fields.String(description='Job status'),
        'triggered_by': fields.String(description='User UUID who triggered the job'),
        'started_at': fields.String(description='Start timestamp'),
        'finished_at': fields.String(description='Finish timestamp'),
        'error_text': fields.String(description='Error message if failed'),
    })

    kb_sync_error = namespace.model('KbSyncError', {
        'document_id': fields.String(description='Document UUID that failed'),
        'error': fields.String(description='Error description'),
    })

    kb_sync_response = namespace.model('KbSyncResponse', {
        'job_id': fields.String(description='Index job UUID'),
        'ingested': fields.Integer(description='Documents successfully chunked and marked ACTIVE'),
        'failed': fields.Integer(description='Documents that could not be processed'),
        'deprecated_removed': fields.Integer(description='DEPRECATED documents permanently deleted'),
        'errors': fields.List(fields.Nested(kb_sync_error),
                              description='Per-document error details for failed ingestions'),
    })

    kb_error_response = namespace.model('KbErrorResponse', {
        'message': fields.String(description='Error message'),
    })

    kb_success_response = namespace.model('KbSuccessResponse', {
        'message': fields.String(description='Success message'),
    })

    return {
        'kb_document_register_request': kb_document_register_request,
        'kb_document_delete_request': kb_document_delete_request,
        'kb_document_status_request': kb_document_status_request,
        'kb_document_response': kb_document_response,
        'kb_document_list_response': kb_document_list_response,
        'kb_chunk_response': kb_chunk_response,
        'kb_chunk_list_response': kb_chunk_list_response,
        'kb_job_create_request': kb_job_create_request,
        'kb_job_fail_request': kb_job_fail_request,
        'kb_job_response': kb_job_response,
        'kb_sync_response': kb_sync_response,
        'error_response': kb_error_response,
        'success_response': kb_success_response,
    }


def get_chat_schemas(namespace: Namespace):
    """
    Define all chat-related request/response models.
    Takes a namespace as parameter to bind models to it.
    """
    
    # ============================================================================
    # CHAT SESSION SCHEMAS
    # ============================================================================
    
    # Request: Create new chat session
    chat_create_request = namespace.model('ChatCreateRequest', {
        'title': fields.String(description='Chat title', example='New Circuit Design')
    })
    
    # Request: Update chat session
    chat_update_request = namespace.model('ChatUpdateRequest', {
        'title': fields.String(description='New chat title', example='Buck Converter Design')
    })

    # Response: Basic chat session info
    chat_session_response = namespace.model('ChatSessionResponse', {
        'session_id': fields.String(description='Chat session UUID', example='550e8400-e29b-41d4-a716-446655440000'),
        'title': fields.String(description='Chat title', example='Buck Converter Design'),
        'created_at': fields.String(description='Creation timestamp', example='2024-02-16T10:30:00Z'),
        'updated_at': fields.String(description='Last update timestamp', example='2024-02-16T10:30:00Z'),
        'message_count': fields.Integer(description='Number of messages in chat', example=5),
        'is_anonymous': fields.Boolean(description='True if this is a guest/anonymous chat', example=False)
    })
    
    # Response: List of chat sessions
    chat_list_response = namespace.model('ChatListResponse', {
        'chats': fields.List(fields.Nested(chat_session_response)),
        'total': fields.Integer(description='Total number of chats', example=10)
    })
    
    
    # ============================================================================
    # MESSAGE SCHEMAS
    # ============================================================================
    
    # Request: Send new message
    message_send_request = namespace.model('MessageSendRequest', {
        'provider': fields.String(description='LLM provider name', example='ollama'),
        'model': fields.String(description='Model name within the provider (required for Ollama)', example='qwen2.5-coder:7b'),
        'refinement': fields.String(description="UUID of the refinement interaction", example='UUID'),
        'text': fields.String(required=True, description='User message/prompt',
                             example='Design a buck converter with 12V input and 5V output')
    })
    
    # Response: Single message
    message_response = namespace.model('MessageResponse', {
        'message_id': fields.String(description='Message UUID'),
        'role': fields.String(description='Message role', enum=['user', 'model'], example='user'),
        'text': fields.String(description='Message text'),
        'created_at': fields.String(description='Creation timestamp', example='2024-02-16T10:30:00Z'),
        'has_spice': fields.Boolean(description='Whether message has generated spice output', example=True)
    })
    
    
    # ============================================================================
    # SPICE OUTPUT SCHEMAS
    # ============================================================================
    
    # Response: Spice output (generated netlist)
    spice_output_response = namespace.model('SpiceOutputResponse', {
        'spice_id': fields.String(description='Spice output UUID'),
        'spice_text': fields.String(description='Generated SPICE netlist code'),
        'status': fields.String(description='Generation status', 
                               enum=['GENERATED', 'FAILED'], 
                               example='GENERATED'),
        'created_at': fields.String(description='Generation timestamp')
    })
    
    
    # ============================================================================
    # ARTIFACT SCHEMAS (Diagrams, Files)
    # ============================================================================
    
    # Response: System artifact (diagram, schematic, etc.)
    artifact_response = namespace.model('ArtifactResponse', {
        'artifact_id': fields.String(description='Artifact UUID'),
        'artifact_type': fields.String(description='Type of artifact', 
                                      enum=['SCHEMATIC', 'DIAGRAM', 'PLOT', 'DOCUMENT'],
                                      example='SCHEMATIC'),
        'mime_type': fields.String(description='MIME type', example='image/png'),
        'storage_uri': fields.String(description='Storage location/URL', 
                                    example='/artifacts/550e8400.png'),
        'size_bytes': fields.Integer(description='File size in bytes', example=125840),
        'created_at': fields.String(description='Creation timestamp')
    })
    
    
    # ============================================================================
    # INTERACTION SCHEMAS (Complete interaction with all outputs)
    # ============================================================================
    
    # Response: Complete interaction (message + spice + artifacts)
    interaction_response = namespace.model('InteractionResponse', {
        'interaction_id': fields.String(description='Interaction UUID'),
        'message': fields.Nested(message_response, description='User message'),
        'llm_response': fields.String(description='LLM statistics'),
        'spice_output': fields.Nested(spice_output_response, allow_null=True,
                                     description='Generated SPICE netlist'),
        'artifacts': fields.List(fields.Nested(artifact_response), 
                                description='Generated diagrams/files'),
        'created_at': fields.String(description='Interaction timestamp')
    })
    
    
    # ============================================================================
    # CHAT DETAIL SCHEMA (Session with messages and interactions)
    # ============================================================================
    
    # Response: Complete chat session with all data
    chat_detail_response = namespace.model('ChatDetailResponse', {
        'session_id': fields.String(description='Chat session UUID'),
        'title': fields.String(description='Chat title'),
        'created_at': fields.String(description='Creation timestamp'),
        'updated_at': fields.String(description='Last update timestamp'),
        'messages': fields.List(fields.Nested(message_response), 
                               description='All messages in chronological order'),
        'interactions': fields.List(fields.Nested(interaction_response),
                                   description='All interactions with outputs')
    })
    
    
    # ============================================================================
    # HISTORY/TIMELINE SCHEMA (Flattened view for UI)
    # ============================================================================
    
    # Response: Message with its outputs (flattened for UI)
    message_with_outputs_response = namespace.model('MessageWithOutputsResponse', {
        'message_id': fields.String(description='Message UUID'),
        'role': fields.String(description='user or model', enum=['user', 'model']),
        'text': fields.String(description='Message text'),
        'created_at': fields.String(description='Timestamp'),
        'spice': fields.Nested(spice_output_response, allow_null=True,
                              description='Generated spice (if any)'),
        'artifacts': fields.List(fields.Nested(artifact_response), allow_null=True,
                                description='Generated files (if any)')
    })
    
    # Response: Chat history (timeline view)
    chat_history_response = namespace.model('ChatHistoryResponse', {
        'session_id': fields.String(description='Chat session UUID'),
        'title': fields.String(description='Chat title'),
        'has_more': fields.Boolean(description='Whether older messages exist beyond this page', example=False),
        'history': fields.List(fields.Nested(message_with_outputs_response),
                              description='Chronological conversation history')
    })
    
    
    # ============================================================================
    # COMMON SCHEMAS
    # ============================================================================
    
    # Success message
    success_response = namespace.model('SuccessResponse', {
        'message': fields.String(description='Success message', example='Chat deleted successfully')
    })
    
    # Error response (can reuse from user schemas or define here)
    error_response = namespace.model('ErrorResponse', {
        'error': fields.String(description='Error type', example='Not found'),
        'message': fields.String(description='Detailed error message', 
                                example='Chat session not found')
    })
    
    
    # ============================================================================
    # RETURN ALL SCHEMAS
    # ============================================================================
    
    return {
        # Chat session
        'chat_create_request': chat_create_request,
        'chat_update_request': chat_update_request,
        'chat_session_response': chat_session_response,
        'chat_list_response': chat_list_response,
        'chat_detail_response': chat_detail_response,
        'chat_history_response': chat_history_response,
        
        # Messages
        'message_send_request': message_send_request,
        'message_response': message_response,
        'message_with_outputs_response': message_with_outputs_response,
        
        # Spice & Validation
        'spice_output_response': spice_output_response,
        
        # Artifacts
        'artifact_response': artifact_response,
        
        # Interactions
        'interaction_response': interaction_response,
        
        # Common
        'success_response': success_response,
        'error_response': error_response
    }