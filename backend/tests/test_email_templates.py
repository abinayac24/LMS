from app.modules.notifications.email import OutgoingEmail, build_message
from app.modules.notifications.smtp_config import SmtpConfig
from app.modules.notifications.templates import credentials_email


def _settings() -> SmtpConfig:
    return SmtpConfig(
        host="smtp.example.test",
        port=587,
        security="starttls",
        username=None,
        password=None,
        from_address="no-reply@example.test",
        from_name="Uni",
        timeout=5,
    )


def test_credentials_email_escapes_html_and_explains_the_change() -> None:
    mail = credentials_email(
        to="a@x.test",
        full_name="<script>alert(1)</script>",
        institution="Uni & Co",
        login_url="https://uni.example/login",
        password="Abc123<xyz>",
    )
    assert mail.html and "<script>" not in mail.html
    assert "Uni &amp; Co" in mail.html and "Abc123&lt;xyz&gt;" in mail.html
    assert "temporary" in mail.text.lower() and "https://uni.example/login" in mail.text


def test_headers_cannot_be_injected_through_names() -> None:
    message = build_message(
        _settings(),
        OutgoingEmail(to="a@x.test", subject="Hi\r\nBcc: evil@x.test", text="body"),
    )
    assert "\n" not in message["Subject"] and message["Bcc"] is None
