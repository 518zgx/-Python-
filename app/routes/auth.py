"""
认证路由模块
处理用户注册、登录、登出等身份认证功能

作者：zgx
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, current_user, logout_user, login_required
from app import db
from app.models import User
from app.forms import LoginForm, RegistrationForm, SimpleForm
from passlib.hash import pbkdf2_sha256
import secrets
import datetime
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# 邮件配置（需要根据实际情况修改）
SMTP_SERVER = 'smtp.qq.com'
SMTP_PORT = 587
SMTP_USER = 'your_qq_email@qq.com'
SMTP_PASSWORD = 'your_qq_email_password'


bp = Blueprint('auth', __name__)


@bp.route('/check_email', methods=['POST'])
def check_email():
    """
    检查邮箱是否已被注册
    """
    data = request.get_json()
    email = data.get('email', '')
    
    if not email:
        return jsonify({'exists': False, 'message': '请输入邮箱地址'})
    
    user = User.query.filter_by(email=email).first()
    
    if user:
        return jsonify({'exists': True, 'message': '该邮箱已被注册'})
    
    return jsonify({'exists': False, 'message': '该邮箱可以注册'})


@bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    用户注册路由

    GET请求：渲染注册页面
    POST请求：处理注册表单提交，创建新用户

    业务逻辑：
    1. 检查用户是否已登录（已登录则跳转到首页）
    2. 验证表单数据（用户名唯一性、邮箱格式、密码匹配）
    3. 使用pbkdf2_sha256算法对密码进行哈希加密存储
    4. 创建用户记录并重定向到登录页面
    """
    # 已登录用户访问注册页面时，跳转到首页
    if current_user.is_authenticated:
        return redirect(url_for('exam.home'))

    form = RegistrationForm()
    if form.validate_on_submit():
        # 密码加密：使用pbkdf2_sha256算法，这是目前推荐的密码哈希方案
        # 可以有效防止彩虹表攻击和暴力破解
        hashed_password = pbkdf2_sha256.hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=hashed_password,
            role=form.user_type.data
        )
        db.session.add(user)
        db.session.commit()
        flash('您的账号已创建成功，请登录！', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html', title='注册', form=form)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    用户登录路由

    支持两种登录方式：邮箱登录和用户名登录
    使用WTForms的RadioField让用户选择登录方式

    GET请求：渲染登录页面（支持自动登录参数 ?username=xxx&password=xxx）
    POST请求：验证用户凭据并登录

    安全措施：
    - 使用passlib库验证密码哈希
    - 使用Flask-Login的remember_me功能实现会话保持
    """
    if current_user.is_authenticated:
        return redirect(url_for('exam.home'))

    username = request.args.get('username')
    password = request.args.get('password')

    if username and password:
        user = User.query.filter_by(username=username).first()
        if user and pbkdf2_sha256.verify(password, user.password):
            login_user(user, remember=True)
            return redirect(url_for('exam.home'))

    form = LoginForm()
    if form.validate_on_submit():
        if form.login_type.data == 'email':
            user = User.query.filter_by(email=form.email.data).first()
        else:
            user = User.query.filter_by(username=form.email.data).first()

        if user and pbkdf2_sha256.verify(form.password.data, user.password) and user.role == form.user_type.data:
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('exam.home'))
        else:
            flash('登录失败，请检查用户名/邮箱、密码和用户类型', 'danger')

    return render_template('login.html', title='登录', form=form)


@bp.route('/logout')
def logout():
    """
    用户登出路由

    使用Flask-Login的logout_user()函数清除用户会话
    登出后重定向到登录页面
    """
    logout_user()
    return redirect(url_for('auth.login'))


@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """
    用户个人资料管理路由

    允许用户修改自己的个人信息，如用户名、邮箱等
    """
    form = SimpleForm()

    # 处理表单提交
    if request.method == 'POST':
        new_username = request.form['username']
        new_email = request.form['email']

        # 检查用户名是否被他人占用
        if new_username != current_user.username:
            existing = User.query.filter_by(username=new_username).first()
            if existing:
                flash('用户名已被其他用户使用', 'danger')
                return redirect(url_for('auth.profile'))

        # 检查邮箱是否被他人占用
        if new_email != current_user.email:
            existing = User.query.filter_by(email=new_email).first()
            if existing:
                flash('邮箱已被其他用户注册', 'danger')
                return redirect(url_for('auth.profile'))

        current_user.username = new_username
        current_user.email = new_email
        db.session.commit()
        flash('个人资料更新成功！', 'success')
        return redirect(url_for('auth.profile'))

    return render_template('profile.html', title='个人资料', form=form)


def send_reset_email(user):
    """
    发送密码重置邮件

    参数:
        user: User对象
    """
    # 生成重置令牌
    token = secrets.token_urlsafe(32)
    user.reset_token = token
    user.reset_token_expiry = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=1)
    db.session.commit()
    
    # 构建重置链接
    reset_url = url_for('auth.reset_password', token=token, _external=True)
    
    # 邮件内容
    subject = '密码重置请求'
    body = f'''您好，{user.username}：\n\n您请求重置您的账户密码。请点击以下链接重置密码：\n\n{reset_url}\n\n此链接将在1小时后过期。\n\n如果您没有请求重置密码，请忽略此邮件。\n\n此致，\n在线考试系统团队\n'''
    
    # 发送邮件
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = user.email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f'发送邮件失败: {e}')
        return False


@bp.route('/reset_password', methods=['GET', 'POST'])
def reset_password_request():
    """
    密码重置请求路由

    GET请求：渲染密码重置请求页面
    POST请求：处理表单提交，发送重置邮件
    """
    if current_user.is_authenticated:
        return redirect(url_for('exam.home'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if user:
            if send_reset_email(user):
                flash('重置密码的链接已发送到您的邮箱，请检查收件箱', 'info')
                return redirect(url_for('auth.login'))
            else:
                flash('发送邮件失败，请稍后再试', 'danger')
        else:
            flash('该邮箱地址未注册', 'danger')
    
    return render_template('reset_password_request.html', title='重置密码')


@bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """
    重置密码路由

    GET请求：验证令牌，渲染重置密码表单
    POST请求：处理表单提交，更新密码
    """
    if current_user.is_authenticated:
        return redirect(url_for('exam.home'))
    
    # 验证令牌
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expiry or user.reset_token_expiry < datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None):
        flash('重置链接无效或已过期', 'danger')
        return redirect(url_for('auth.reset_password_request'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('两次输入的密码不一致', 'danger')
        elif len(password) < 8:
            flash('密码长度至少为8个字符', 'danger')
        elif not re.search(r'[A-Z]', password):
            flash('密码必须包含至少一个大写字母', 'danger')
        elif not re.search(r'[a-z]', password):
            flash('密码必须包含至少一个小写字母', 'danger')
        elif not re.search(r'[0-9]', password):
            flash('密码必须包含至少一个数字', 'danger')
        else:
            # 更新密码
            user.password = pbkdf2_sha256.hash(password)
            user.reset_token = None
            user.reset_token_expiry = None
            db.session.commit()
            flash('密码已成功重置，请登录', 'success')
            return redirect(url_for('auth.login'))
    
    return render_template('reset_password.html', title='重置密码', token=token)
