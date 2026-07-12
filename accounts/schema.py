from drf_spectacular.extensions import OpenApiAuthenticationExtension


class GuestTokenAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.GuestTokenAuthentication"
    name = "BearerAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "Opaque learner token",
            "description": "Server-issued anonymous or account learner token.",
        }
