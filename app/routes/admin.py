"""
管理员路由模块
处理管理员后台管理功能，包括题目管理、用户管理、考试管理等
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from functools import wraps
from app import db
from app.models import User, Question, Exam, ExamQuestion
from app.forms import SimpleForm

bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """管理员教师权限装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role not in ['admin', 'teacher']:
            flash('您没有权限访问此页面', 'danger')
            return redirect(url_for('exam.home'))
        return f(*args, **kwargs)
    return decorated_function


@bp.route('/')
@login_required
@admin_required
def admin_dashboard():
    """
    管理后台首页路由

    需要管理员或老师权限才能访问
    显示系统统计数据：用户数、题目数、考试次数、平均分
    """

    # 获取统计数据（使用SQL聚合避免加载全部数据到内存）
    total_users = User.query.count()
    total_questions = Question.query.count()
    total_exams = Exam.query.count()
    avg_result = db.session.query(db.func.avg(Exam.score)).filter(
        Exam.status == 'completed', Exam.score.isnot(None)).scalar()
    avg_score = round(float(avg_result), 1) if avg_result else 0

    return render_template('admin/dashboard.html',
                          title='管理后台',
                          total_users=total_users,
                          total_questions=total_questions,
                          total_exams=total_exams,
                          avg_score=round(avg_score, 1))


@bp.route('/questions')
@login_required
@admin_required
def manage_questions():
    """
    题目管理页面路由

    显示所有题目列表，支持题型、难度、分类的筛选和搜索
    """
    query = Question.query

    # 搜索题目内容
    search = request.args.get('search', '').strip()
    if search:
        query = query.filter(Question.question_text.contains(search))

    # 按题型筛选
    q_type = request.args.get('type', '')
    if q_type in ['choice', 'fill_blank', 'essay']:
        query = query.filter_by(question_type=q_type)

    # 按难度筛选
    difficulty = request.args.get('difficulty', '')
    if difficulty in ['easy', 'medium', 'hard']:
        query = query.filter_by(difficulty=difficulty)

    # 按分类筛选
    category = request.args.get('category', '')
    if category:
        query = query.filter_by(category=category)

    questions = query.all()

    # 获取所有分类用于下拉框
    categories = db.session.query(Question.category).distinct().all()
    categories = [c[0] for c in categories]

    return render_template('admin/questions.html', title='题目管理', questions=questions,
                           categories=categories, search=search, q_type=q_type,
                           difficulty=difficulty, category=category)


@bp.route('/add_question', methods=['GET', 'POST'])
@login_required
@admin_required
def add_question():
    """
    添加题目路由

    GET请求：渲染添加题目表单页面
    POST请求：处理表单提交，创建新题目记录
    """

    form = SimpleForm()

    # 处理表单提交
    if request.method == 'POST':
        question_text = request.form['question_text']
        question_type = request.form.get('question_type', 'choice')
        option_a = request.form.get('option_a', '')
        option_b = request.form.get('option_b', '')
        option_c = request.form.get('option_c', '')
        option_d = request.form.get('option_d', '')
        correct_answer = request.form['correct_answer']
        difficulty = request.form['difficulty']
        category = request.form['category']

        question = Question(
            question_text=question_text,
            question_type=question_type,
            option_a=option_a if question_type == 'choice' else None,
            option_b=option_b if question_type == 'choice' else None,
            option_c=option_c if question_type == 'choice' else None,
            option_d=option_d if question_type == 'choice' else None,
            correct_answer=correct_answer,
            difficulty=difficulty,
            category=category
        )
        db.session.add(question)
        db.session.commit()
        flash('题目添加成功！', 'success')
        return redirect(url_for('admin.manage_questions'))

    return render_template('admin/add_question.html', title='添加题目', form=form)


@bp.route('/users')
@login_required
@admin_required
def manage_users():
    """
    用户管理页面路由

    显示所有用户列表，包括用户名、邮箱、角色等信息
    """

    users = User.query.all()
    return render_template('admin/users.html', title='用户管理', users=users)


@bp.route('/exams')
@login_required
@admin_required
def manage_exams():
    """
    考试管理页面路由

    显示所有考试记录，包括考试状态、考生信息、成绩等
    """

    exams = Exam.query.all()
    return render_template('admin/exams.html', title='考试管理', exams=exams)


@bp.route('/edit_question/<int:question_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_question(question_id):
    """
    编辑题目路由

    GET请求：渲染编辑题目表单页面
    POST请求：处理表单提交，更新题目记录
    """

    question = Question.query.get_or_404(question_id)

    form = SimpleForm()

    # 处理表单提交
    if request.method == 'POST':
        question.question_text = request.form['question_text']
        question.question_type = request.form.get('question_type', 'choice')
        question.option_a = request.form.get('option_a', '') if question.question_type == 'choice' else None
        question.option_b = request.form.get('option_b', '') if question.question_type == 'choice' else None
        question.option_c = request.form.get('option_c', '') if question.question_type == 'choice' else None
        question.option_d = request.form.get('option_d', '') if question.question_type == 'choice' else None
        question.correct_answer = request.form['correct_answer']
        question.difficulty = request.form['difficulty']
        question.category = request.form['category']

        db.session.commit()
        flash('题目编辑成功！', 'success')
        return redirect(url_for('admin.manage_questions'))

    return render_template('admin/add_question.html', title='编辑题目', question=question, form=form)


@bp.route('/delete_question/<int:question_id>')
@login_required
@admin_required
def delete_question(question_id):
    """
    删除题目路由

    通过URL参数接收题目ID，删除对应的题目记录
    """

    question = Question.query.get_or_404(question_id)
    # 检查题目是否被考试引用
    ref_count = ExamQuestion.query.filter_by(question_id=question_id).count()
    if ref_count > 0:
        flash(f'该题目已被 {ref_count} 次考试引用，无法删除', 'danger')
        return redirect(url_for('admin.manage_questions'))
    db.session.delete(question)
    db.session.commit()
    flash('题目删除成功！', 'success')
    return redirect(url_for('admin.manage_questions'))


@bp.route('/export_questions')
@login_required
@admin_required
def export_questions():
    """
    导出题目路由

    导出所有题目为Excel格式
    """
    
    import io
    import xlsxwriter
    
    # 获取所有题目
    questions = Question.query.all()
    
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet('题目列表')
    
    # 设置格式
    bold = workbook.add_format({'bold': True})
    
    # 写入表头
    worksheet.write('A1', '题目ID', bold)
    worksheet.write('B1', '题目类型', bold)
    worksheet.write('C1', '题目内容', bold)
    worksheet.write('D1', '选项A', bold)
    worksheet.write('E1', '选项B', bold)
    worksheet.write('F1', '选项C', bold)
    worksheet.write('G1', '选项D', bold)
    worksheet.write('H1', '正确答案', bold)
    worksheet.write('I1', '难度', bold)
    worksheet.write('J1', '分类', bold)
    
    # 写入题目数据
    for i, question in enumerate(questions, 2):
        worksheet.write(f'A{i}', question.id)
        worksheet.write(f'B{i}', question.question_type)
        worksheet.write(f'C{i}', question.question_text)
        worksheet.write(f'D{i}', question.option_a or '')
        worksheet.write(f'E{i}', question.option_b or '')
        worksheet.write(f'F{i}', question.option_c or '')
        worksheet.write(f'G{i}', question.option_d or '')
        worksheet.write(f'H{i}', question.correct_answer)
        worksheet.write(f'I{i}', question.difficulty)
        worksheet.write(f'J{i}', question.category)
    
    workbook.close()
    output.seek(0)
    
    from flask import make_response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = 'attachment; filename=questions.xlsx'
    return response


@bp.route('/import_questions', methods=['GET', 'POST'])
@login_required
@admin_required
def import_questions():
    """
    导入题目路由

    从Excel文件导入题目
    """
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('请选择要导入的文件', 'danger')
            return redirect(url_for('admin.import_questions'))
        
        file = request.files['file']
        if file.filename == '':
            flash('请选择要导入的文件', 'danger')
            return redirect(url_for('admin.import_questions'))
        
        if not file.filename.endswith('.xlsx'):
            flash('只能导入Excel文件（.xlsx）', 'danger')
            return redirect(url_for('admin.import_questions'))
        
        try:
            import openpyxl
            workbook = openpyxl.load_workbook(file)
            worksheet = workbook.active
            
            # 读取数据并导入题目
            imported_count = 0
            for row in range(2, worksheet.max_row + 1):
                question_type = worksheet.cell(row=row, column=2).value
                question_text = worksheet.cell(row=row, column=3).value
                option_a = worksheet.cell(row=row, column=4).value
                option_b = worksheet.cell(row=row, column=5).value
                option_c = worksheet.cell(row=row, column=6).value
                option_d = worksheet.cell(row=row, column=7).value
                correct_answer = worksheet.cell(row=row, column=8).value
                difficulty = worksheet.cell(row=row, column=9).value
                category = worksheet.cell(row=row, column=10).value
                
                if question_text and correct_answer and difficulty and category:
                    question = Question(
                        question_text=question_text,
                        question_type=question_type or 'choice',
                        option_a=option_a if question_type == 'choice' else None,
                        option_b=option_b if question_type == 'choice' else None,
                        option_c=option_c if question_type == 'choice' else None,
                        option_d=option_d if question_type == 'choice' else None,
                        correct_answer=correct_answer,
                        difficulty=difficulty,
                        category=category
                    )
                    db.session.add(question)
                    imported_count += 1
            
            db.session.commit()
            flash(f'成功导入 {imported_count} 道题目', 'success')
            return redirect(url_for('admin.manage_questions'))
        
        except Exception as e:
            flash(f'导入失败：{str(e)}', 'danger')
            return redirect(url_for('admin.import_questions'))
    
    return render_template('admin/import_questions.html', title='导入题目')


@bp.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """
    编辑用户路由

    GET请求：渲染编辑用户表单页面
    POST请求：处理表单提交，更新用户记录
    """

    user = User.query.get_or_404(user_id)

    # 教师只能编辑学生账户，不能编辑管理员和其他教师
    if current_user.role == 'teacher' and user.role != 'student':
        flash('教师只能编辑学生账户', 'danger')
        return redirect(url_for('admin.manage_users'))

    form = SimpleForm()

    # 处理表单提交
    if request.method == 'POST':
        new_username = request.form['username']
        new_email = request.form['email']

        # 检查用户名/邮箱是否被他人占用
        if new_username != user.username:
            existing = User.query.filter_by(username=new_username).first()
            if existing:
                flash('用户名已被其他用户使用', 'danger')
                return redirect(url_for('admin.edit_user', user_id=user_id))
        if new_email != user.email:
            existing = User.query.filter_by(email=new_email).first()
            if existing:
                flash('邮箱已被其他用户注册', 'danger')
                return redirect(url_for('admin.edit_user', user_id=user_id))

        user.username = new_username
        user.email = new_email
        # 只有管理员可以修改用户角色
        if current_user.role == 'admin':
            user.role = request.form['role']

        db.session.commit()
        flash('用户编辑成功！', 'success')
        return redirect(url_for('admin.manage_users'))

    return render_template('admin/edit_user.html', title='编辑用户', user=user, form=form)


@bp.route('/delete_user/<int:user_id>')
@login_required
def delete_user(user_id):
    """
    删除用户路由

    通过URL参数接收用户ID，删除对应的用户记录
    """
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('exam.home'))

    user = User.query.get_or_404(user_id)
    # 不能删除自己
    if user.id == current_user.id:
        flash('不能删除当前登录的管理员账户', 'danger')
        return redirect(url_for('admin.manage_users'))
    # 检查用户是否有考试记录
    exam_count = Exam.query.filter_by(user_id=user_id).count()
    if exam_count > 0:
        flash(f'该用户有 {exam_count} 条考试记录，无法删除', 'danger')
        return redirect(url_for('admin.manage_users'))
    db.session.delete(user)
    db.session.commit()
    flash('用户删除成功！', 'success')
    return redirect(url_for('admin.manage_users'))


@bp.route('/add_user', methods=['GET', 'POST'])
@login_required
def add_user():
    """
    添加用户路由

    GET请求：渲染添加用户表单页面
    POST请求：处理表单提交，创建新用户记录
    """
    if current_user.role != 'admin':
        flash('您没有权限访问此页面', 'danger')
        return redirect(url_for('exam.home'))

    form = SimpleForm()

    # 处理表单提交
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        # 检查用户名是否已存在
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('用户名已存在，请选择其他用户名', 'danger')
            return redirect(url_for('admin.add_user'))

        # 检查邮箱是否已存在
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            flash('邮箱已被注册，请使用其他邮箱', 'danger')
            return redirect(url_for('admin.add_user'))

        # 密码加密
        from passlib.hash import pbkdf2_sha256
        hashed_password = pbkdf2_sha256.hash(password)

        # 创建新用户
        user = User(
            username=username,
            email=email,
            password=hashed_password,
            role=role
        )
        db.session.add(user)
        db.session.commit()
        flash('用户添加成功！', 'success')
        return redirect(url_for('admin.manage_users'))

    return render_template('admin/add_user.html', title='添加用户', form=form)


@bp.route('/grading')
@login_required
@admin_required
def grading():
    """待评分考试列表"""

    exams = Exam.query.filter_by(needs_grading=True, status='completed')\
        .order_by(Exam.end_time.desc()).all()

    return render_template('admin/grading.html', title='待评分考试', exams=exams)


@bp.route('/grade_exam/<int:exam_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def grade_exam(exam_id):
    """评分某次考试"""

    exam = Exam.query.get_or_404(exam_id)

    if not exam.needs_grading:
        flash('此考试不需要评分', 'info')
        return redirect(url_for('admin.grading'))

    exam_questions = ExamQuestion.query.filter_by(exam_id=exam_id).all()

    # 批量查询题目，避免N+1
    question_ids = [eq.question_id for eq in exam_questions]
    questions_map = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}

    if request.method == 'POST':
        essay_score = 0
        has_invalid = False

        for eq in exam_questions:
            question = questions_map[eq.question_id]
            if question.question_type == 'essay':
                score_key = f'score_{eq.id}'
                is_correct_key = f'is_correct_{eq.id}'

                score_val = request.form.get(score_key)
                is_correct_val = request.form.get(is_correct_key)

                if score_val is not None:
                    try:
                        eq_score = int(score_val)
                        if 0 <= eq_score <= 20:
                            essay_score += eq_score
                            eq.is_correct = (is_correct_val == 'correct')
                        else:
                            has_invalid = True
                    except ValueError:
                        has_invalid = True
                else:
                    has_invalid = True

        if has_invalid:
            db.session.rollback()
            flash('评分数据无效，请检查输入', 'danger')
        else:
            non_essay_score = 0
            for eq in exam_questions:
                q = questions_map[eq.question_id]
                if eq.is_correct and q.question_type == 'choice':
                    non_essay_score += 10
                elif eq.is_correct and q.question_type == 'fill_blank':
                    non_essay_score += 15
            exam.score = non_essay_score + essay_score
            exam.needs_grading = False
            db.session.commit()
            flash('评分完成！', 'success')
            return redirect(url_for('admin.grading'))

    questions_with_answers = [
        {'exam_question': eq, 'question': questions_map[eq.question_id]}
        for eq in exam_questions
    ]

    return render_template('admin/grade_exam.html', title='评分考试',
                           exam=exam, questions=questions_with_answers)
