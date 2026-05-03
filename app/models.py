"""
数据库模型模块
包含用户、题目、考试等核心数据模型

作者：zgx
"""

from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime, timezone

# 用户加载器：Flask-Login通过此函数根据用户ID加载用户对象
@login_manager.user_loader
def load_user(user_id):
    """
    Flask-Login用户加载回调函数

    参数:
        user_id: 用户ID（字符串格式）

    返回:
        User对象或None
    """
    return User.query.get(int(user_id))


class User(db.Model, UserMixin):
    """
    用户模型

    属性:
        id: 用户唯一标识符（主键）
        username: 用户名（唯一，不为空，最长20字符）
        email: 邮箱地址（唯一，不为空）
        password: 密码哈希值（pbkdf2_sha256加密）
        role: 用户角色（admin管理员/student学生，默认student）
        exams: 与考试的关联关系（反向引用）
        reset_token: 密码重置令牌
        reset_token_expiry: 重置令牌过期时间
    """
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(60), nullable=False)
    # role字段用于区分用户权限：admin管理员/teacher老师/student学生
    role = db.Column(db.String(10), nullable=False, default='student')
    # 密码重置相关字段
    reset_token = db.Column(db.String(100), nullable=True, index=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)
    # relationship用于反向引用用户的考试记录
    exams = db.relationship('Exam', backref='student', lazy=True, cascade='all, delete-orphan')


class Question(db.Model):
    """
    题目模型

    支持三种题型：
    - choice: 选择题（有ABCD四个选项）
    - fill_blank: 填空题（用户输入文本答案）
    - essay: 简答题（用户输入较长的文本答案）

    属性:
        id: 题目唯一标识符（主键）
        question_type: 题目类型（choice/fill_blank/essay）
        question_text: 题目内容文本
        option_a~d: 选择题选项（填空题和简答题可为NULL）
        correct_answer: 正确答案（选择题为A/B/C/D，填空题为具体文本）
        difficulty: 难度等级（easy/medium/hard）
        category: 题目分类（如：地理、编程、数学等）
    """
    id = db.Column(db.Integer, primary_key=True)
    # 题型设计支持多种考试形式，适应不同考核需求
    question_type = db.Column(db.String(20), nullable=False, default='choice', index=True)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=True)
    option_b = db.Column(db.String(255), nullable=True)
    option_c = db.Column(db.String(255), nullable=True)
    option_d = db.Column(db.String(255), nullable=True)
    correct_answer = db.Column(db.String(255), nullable=False)
    difficulty = db.Column(db.String(10), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)


class Exam(db.Model):
    """
    考试记录模型

    记录每次考试的基本信息，包括考试时间、得分、考试状态等

    属性:
        id: 考试记录唯一标识符（主键）
        user_id: 考生ID（外键关联User表）
        start_time: 考试开始时间（默认当前UTC时间）
        end_time: 考试结束时间（可为空，考试完成后填写）
        score: 考试成绩（可为NULL，评分后填写，满分100）
        status: 考试状态（ongoing进行中/completed已完成）
        duration: 考试时长（分钟，默认30分钟）
        switch_count: 切屏违规次数（检测用户离开考试页面的次数）
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    start_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    end_time = db.Column(db.DateTime, nullable=True)
    score = db.Column(db.Integer, nullable=True, index=True)
    # 状态字段用于区分考试是否结束，进行中的考试可继续答题
    status = db.Column(db.String(10), nullable=False, default='ongoing', index=True)
    # 考试时长（分钟）
    duration = db.Column(db.Integer, nullable=False, default=30)
    # 切屏违规次数
    switch_count = db.Column(db.Integer, nullable=False, default=0)
    # 是否需要人工评分（当考试包含简答题时为True）
    needs_grading = db.Column(db.Boolean, nullable=False, default=False, index=True)
    # 考试-题目关联关系
    exam_questions = db.relationship('ExamQuestion', backref='exam', lazy=True, cascade='all, delete-orphan')


class ExamQuestion(db.Model):
    """
    考试题目关联模型（关联表）

    建立考试与题目的多对多关系，记录考生在每次考试中对每道题的作答情况

    属性:
        id: 记录唯一标识符（主键）
        exam_id: 考试ID（外键关联Exam表）
        question_id: 题目ID（外键关联Question表）
        user_answer: 考生答案（文本格式，选择题为A/B/C/D）
        is_correct: 答案是否正确（布尔值，NULL为未作答或未评分）
    """
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False, index=True)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False, index=True)
    user_answer = db.Column(db.Text, nullable=True)
    is_correct = db.Column(db.Boolean, nullable=True, index=True)
