"""Pre-admission readiness failures shared by local and HTTP receivers."""
from artifacts.errors import ArtifactStoreUnavailable
from mathproof.maths_ai_http import MathsAIAPIError


class ReadinessError(ValueError):
    def __init__(self, message, *, category='configuration', retryable=False):
        super().__init__(message)
        self.category = category
        self.retryable = retryable

    def as_dict(self):
        # The unauthenticated health route exposes classification only.
        return {'category': self.category, 'retryable': self.retryable}

    @classmethod
    def provider(cls, config, cause):
        category = getattr(cause, 'code', None) or 'provider-contract'
        retryable = False
        if isinstance(cause, MathsAIAPIError):
            if cause.code is None and cause.status_code is not None:
                category = f'HTTP_{cause.status_code}'
            retryable = (cause.status_code in (408, 425, 429) or 500 <= (cause.status_code or 0) < 600
                         or category in {'FORMAL_DEPLOYMENT_UNAVAILABLE', 'FORMAL_TRANSPORT_TIMEOUT',
                                         'FORMAL_TRANSPORT_ERROR'})
            # Checkpoint refusal retains its original admission code. Its cause
            # distinguishes an unreachable worker from malformed provenance.
            if category == 'MCTS_IDENTITY_UNAVAILABLE' and cause.__cause__ is not None:
                return cls.provider(config, cause.__cause__)
        elif isinstance(cause, (ConnectionError, TimeoutError)):
            category, retryable = 'FORMAL_TRANSPORT_ERROR', True
        pair = f"{config.deployment_id or 'default'} / {config.profile or 'default'}"
        return cls(f"Formal deployment readiness ({pair}): {cause}", category=category, retryable=retryable)

    @classmethod
    def storage(cls, label, cause):
        # A database exception may include a private DSN. Expose only its type.
        retryable = isinstance(cause, (ConnectionError, TimeoutError, ArtifactStoreUnavailable))
        return cls(f"{label}: {type(cause).__name__}.", category='storage-unavailable' if retryable else 'storage-configuration',
                   retryable=retryable)
