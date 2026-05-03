from flask import Flask, render_template, g, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
import os
import logging
from logging.handlers import RotatingFileHandler

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///exam.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 日志配置
if not app.debug and not app.testing:
    os.makedirs('logs', exist_ok=True)
    file_handler = RotatingFileHandler('logs/exam_system.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('Exam system startup')

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth.login'

csrf = CSRFProtect(app)


@app.before_request
def inject_pending_grading_count():
    from app.models import Exam
    g.pending_grading_count = 0
    # 跳过静态资源请求，减少不必要的数据库查询
    if request.path.startswith('/static'):
        return
    try:
        from flask_login import current_user
        if current_user.is_authenticated and current_user.role in ['admin', 'teacher']:
            g.pending_grading_count = Exam.query.filter_by(needs_grading=True, status='completed').count()
    except Exception:
        pass


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

@app.errorhandler(403)
def forbidden_error(error):
    return render_template('403.html'), 403

from app.routes import auth, exam, admin
app.register_blueprint(auth.bp)
app.register_blueprint(exam.bp)
app.register_blueprint(admin.bp)
