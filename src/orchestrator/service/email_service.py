from flask_mail import Mail, Message
from flask import current_app

mail = Mail()


def send_verification_email(to_email: str, code: str) -> None:
    msg = Message(
        subject="Verify your email - SCALE",
        recipients=[to_email],
        body=(
            f"Your email verification code is:\n\n"
            f"{code}\n\n"
            f"Enter this code on the verification page. It expires in 15 minutes.\n"
            f"If you did not register, ignore this email."
        ),
        html=(
            f"<p>Your email verification code is:</p>"
            f"<h2 style='letter-spacing:4px'>{code}</h2>"
            f"<p>Enter this code on the verification page. It expires in 15 minutes.</p>"
            f"<p>If you did not register, ignore this email.</p>"
        ),
    )
    mail.send(msg)


def send_reset_password_email(to_email: str, code: str) -> None:
    msg = Message(
        subject="Reset your password - SCALE",
        recipients=[to_email],
        body=(
            f"Your password reset code is:\n\n"
            f"{code}\n\n"
            f"Enter this code on the reset page. It expires in 15 minutes.\n"
            f"If you did not request a password reset, ignore this email."
        ),
        html=(
            f"<p>Your password reset code is:</p>"
            f"<h2 style='letter-spacing:4px'>{code}</h2>"
            f"<p>Enter this code on the reset page. It expires in 15 minutes.</p>"
            f"<p>If you did not request a password reset, ignore this email.</p>"
        ),
    )
    mail.send(msg)