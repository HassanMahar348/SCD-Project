import re

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, ValidationError


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._]+$")


class LoginForm(FlaskForm):
    identifier = StringField("Username or email", validators=[DataRequired(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class RegistrationForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    display_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=80)])
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=30)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    submit = SubmitField("Sign up")

    def validate_username(self, field):
        if not USERNAME_PATTERN.fullmatch(field.data or ""):
            raise ValidationError("Usernames may contain letters, numbers, periods, and underscores.")

    def validate_password(self, field):
        password = field.data or ""
        if not (
            any(character.islower() for character in password)
            and any(character.isupper() for character in password)
            and any(character.isdigit() for character in password)
        ):
            raise ValidationError("Password must contain uppercase, lowercase, and numeric characters.")
