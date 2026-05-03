from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, RadioField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from app.models import User
import re

class RegistrationForm(FlaskForm):
    user_type = SelectField('用户类型', choices=[('student', '学生'), ('teacher', '老师')], validators=[DataRequired()], default='student')
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('注册')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('该邮箱已被注册，请使用其他邮箱或找回密码')

    def validate_password(self, password):
        # 密码复杂度检查
        if len(password.data) < 8:
            raise ValidationError('密码长度至少为8个字符')
        if not re.search(r'[A-Z]', password.data):
            raise ValidationError('密码必须包含至少一个大写字母')
        if not re.search(r'[a-z]', password.data):
            raise ValidationError('密码必须包含至少一个小写字母')
        if not re.search(r'[0-9]', password.data):
            raise ValidationError('密码必须包含至少一个数字')

class LoginForm(FlaskForm):
    user_type = SelectField('用户类型', choices=[('student', '学生'), ('teacher', '老师'), ('admin', '管理员')], validators=[DataRequired()], default='student')
    login_type = RadioField('登录方式', choices=[('email', '邮箱'), ('username', '用户名')], validators=[DataRequired()], default='email')
    email = StringField('邮箱/用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')

class QuestionForm(FlaskForm):
    answer = RadioField('选择答案', choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')])
    fill_answer = StringField('填空答案')
    essay_answer = StringField('简答答案')
    submit = SubmitField('提交答案')


class SimpleForm(FlaskForm):
    """用于CSRF保护的空表单"""
    pass