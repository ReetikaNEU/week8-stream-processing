"""Mailbox ownership checks using verified authorizer claims."""


def mailbox_access_allowed(event, recipient):
    if not isinstance(recipient, str) or not recipient.strip():
        return False

    context = event.get("requestContext") or {}
    authorizer = context.get("authorizer") or {}
    claims = authorizer.get("claims") or {}

    email = claims.get("email")
    verified = claims.get("email_verified")

    if not isinstance(email, str):
        return False

    if verified not in (True, "true"):
        return False

    return email.strip().casefold() == recipient.strip().casefold()
