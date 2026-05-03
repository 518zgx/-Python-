"""
考试路由模块
处理考试的核心业务逻辑，包括开始考试、答题、保存答案、查看结果等

作者：zgx
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, make_response
from flask_login import current_user, login_required
from app import db
from app.models import Exam, Question, ExamQuestion
from app.forms import QuestionForm
from datetime import datetime, timezone
import io
import xlsxwriter

bp = Blueprint('exam', __name__)


def calculate_exam_score(exam, exam_questions, skip_essay=False):
    """
    计算考试分数
    skip_essay: 是否跳过简答题评分（当为True时，简答题如果未作答直接0分，如果已作答则需要人工评分）
    """
    score = 0
    has_ungraded_essay = False

    # 批量查询题目，避免N+1
    question_ids = [eq.question_id for eq in exam_questions]
    questions_map = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}

    for eq in exam_questions:
        question = questions_map[eq.question_id]
        if question.question_type == 'choice':
            if eq.user_answer == question.correct_answer:
                eq.is_correct = True
                score += 10
            else:
                eq.is_correct = False
        elif question.question_type == 'fill_blank':
            if eq.user_answer and eq.user_answer.strip().lower() == question.correct_answer.strip().lower():
                eq.is_correct = True
                score += 15
            else:
                eq.is_correct = False
        elif question.question_type == 'essay':
            if not eq.user_answer or len(eq.user_answer.strip()) == 0:
                eq.is_correct = False
            elif skip_essay:
                has_ungraded_essay = True
                eq.is_correct = None
            else:
                if len(eq.user_answer.strip()) > 0:
                    eq.is_correct = True
                    score += 20
                else:
                    eq.is_correct = False

    exam.score = score if not has_ungraded_essay else None
    exam.needs_grading = has_ungraded_essay
    return score


@bp.route('/')
@login_required
def home():
    """
    首页路由

    显示当前用户的考试统计信息和最近考试记录

    传递给模板的数据：
    - total_exams: 总考试次数
    - avg_score: 平均分
    - max_score: 最高分
    - pass_rate: 及格率
    - recent_exams: 最近5次考试记录
    """
    # 获取当前用户的考试统计数据
    user_exams = Exam.query.filter_by(user_id=current_user.id).all()
    total_exams = len(user_exams)
    # 筛选已完成的考试用于统计
    completed_exams = [e for e in user_exams if e.status == 'completed']
    scores = [e.score for e in completed_exams if e.score is not None]

    # 计算统计数据
    avg_score = sum(scores) / len(scores) if scores else 0
    max_score = max(scores) if scores else 0
    # 及格线设置为60分
    pass_rate = len([s for s in scores if s >= 60]) / len(scores) * 100 if scores else 0

    # 获取最近5次考试（按时间倒序）
    recent_exams = Exam.query.filter_by(user_id=current_user.id)\
        .order_by(Exam.start_time.desc()).limit(5).all()

    return render_template('home.html', title='首页',
                           total_exams=total_exams,
                           avg_score=round(avg_score, 1),
                           max_score=max_score,
                           pass_rate=round(pass_rate, 1),
                           recent_exams=recent_exams)


@bp.route('/start_exam')
@login_required
def start_exam():
    """
    开始考试路由

    创建新的考试记录，并随机抽取10道题目组成试卷

    业务逻辑：
    1. 创建新的Exam记录，状态为'ongoing'（进行中）
    2. 从题库中随机抽取10道题目：5道选择 + 3道填空 + 2道简答
    3. 为每道题创建ExamQuestion关联记录
    4. 重定向到第一道题的答题页面

    注意：每次考试的题目是随机抽取的，实现抽题组卷功能
    """
    # 检查是否已有进行中的考试，避免重复创建
    ongoing_exam = Exam.query.filter_by(user_id=current_user.id, status='ongoing').first()
    if ongoing_exam:
        # 检查该考试是否已超时，超时则自动结束
        elapsed = (datetime.now(timezone.utc).replace(tzinfo=None) - ongoing_exam.start_time).total_seconds()
        if elapsed > ongoing_exam.duration * 60:
            ongoing_exam.status = 'completed'
            ongoing_exam.end_time = datetime.now(timezone.utc).replace(tzinfo=None)
            exam_questions = ExamQuestion.query.filter_by(exam_id=ongoing_exam.id).all()
            calculate_exam_score(ongoing_exam, exam_questions, skip_essay=True)
            db.session.commit()
            flash('您之前的考试已超时，已自动提交。', 'warning')
        else:
            flash('您有一个进行中的考试，请先完成它。', 'warning')
            return redirect(url_for('exam.take_exam', exam_id=ongoing_exam.id, question_index=0))

    # 先抽取题目并检查数量，再创建考试记录（避免产生无题目的孤儿考试）
    choice_questions = Question.query.filter_by(question_type='choice').order_by(db.func.random()).limit(5).all()
    fill_blank_questions = Question.query.filter_by(question_type='fill_blank').order_by(db.func.random()).limit(3).all()
    essay_questions = Question.query.filter_by(question_type='essay').order_by(db.func.random()).limit(2).all()
    questions = choice_questions + fill_blank_questions + essay_questions

    if len(questions) < 10:
        flash(f'题库题目不足！当前仅有 {len(questions)} 道题，无法组成完整试卷。', 'danger')
        return redirect(url_for('exam.home'))

    # 创建新考试记录（设置默认时长为30分钟）
    exam = Exam(user_id=current_user.id, duration=30)
    db.session.add(exam)
    db.session.flush()  # 获取exam.id但不提交

    for question in questions:
        exam_question = ExamQuestion(exam_id=exam.id, question_id=question.id)
        db.session.add(exam_question)
    db.session.commit()

    # 重定向到第一道题（question_index=0）
    return redirect(url_for('exam.take_exam', exam_id=exam.id, question_index=0))


@bp.route('/take_exam/<int:exam_id>/<int:question_index>', methods=['GET', 'POST'])
@login_required
def take_exam(exam_id, question_index):
    """
    答题路由（核心功能）

    这是考试系统的核心路由，处理以下功能：
    1. 显示当前题目和答题选项
    2. 保存用户的答案
    3. 预填充已保存的答案（支持答案回显）
    4. 处理题目导航（上一题、下一题、题号跳转）

    参数：
    - exam_id: 考试记录ID
    - question_index: 当前题目索引（从0开始）

    表单处理：
    - 使用request.form直接获取表单数据，避免WTForms字段验证问题
    - 支持三种题型的答案保存：选择题、填空题、简答题
    """
    # 获取考试记录，若不存在或已完成则跳转到结果页
    exam = Exam.query.get_or_404(exam_id)

    # 权限检查：只能参加自己的考试
    if exam.user_id != current_user.id:
        flash('您没有权限访问此考试', 'danger')
        return redirect(url_for('exam.home'))

    # 服务端超时检查：已超时则自动结束考试
    elapsed = (datetime.now(timezone.utc).replace(tzinfo=None) - exam.start_time).total_seconds()
    if exam.status == 'ongoing' and elapsed > exam.duration * 60:
        exam.status = 'completed'
        exam.end_time = datetime.now(timezone.utc).replace(tzinfo=None)
        exam_questions_for_scoring = ExamQuestion.query.filter_by(exam_id=exam_id).all()
        calculate_exam_score(exam, exam_questions_for_scoring, skip_essay=True)
        db.session.commit()
        flash('考试时间已到，已自动提交。', 'warning')
        return redirect(url_for('exam.view_result', exam_id=exam.id))

    if exam.status == 'completed':
        return redirect(url_for('exam.view_result', exam_id=exam.id))

    # 获取本次考试的所有题目
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam_id).all()

    # 题目索引超出范围时，结束考试并计算分数
    if question_index >= len(exam_questions):
        exam.end_time = datetime.now(timezone.utc).replace(tzinfo=None)
        exam.status = 'completed'
        calculate_exam_score(exam, exam_questions, skip_essay=True)
        db.session.commit()
        return redirect(url_for('exam.view_result', exam_id=exam.id))

    # 获取当前题目和对应的考试题目记录
    exam_question = exam_questions[question_index]
    question = Question.query.get(exam_question.question_id)
    form = QuestionForm()
    total_questions = len(exam_questions)

    # 处理表单提交（保存答案）
    # 使用request.method直接判断，避免WTForms验证问题
    if request.method == 'POST':

        if question.question_type == 'choice':
            # 选择题：从表单获取选中的选项值（A/B/C/D）
            user_answer = request.form.get('answer')
            if user_answer:
                exam_question.user_answer = user_answer
        elif question.question_type == 'fill_blank':
            # 填空题：获取用户输入的文本答案
            user_answer = request.form.get('fill_answer')
            if user_answer and user_answer.strip():
                exam_question.user_answer = user_answer
        elif question.question_type == 'essay':
            # 简答题：获取用户输入的长文本答案
            user_answer = request.form.get('essay_answer')
            if user_answer and user_answer.strip():
                exam_question.user_answer = user_answer

        db.session.commit()

        # 跳转到下一题或提交试卷
        if question_index < total_questions - 1:
            return redirect(url_for('exam.take_exam', exam_id=exam_id, question_index=question_index + 1))
        else:
            # 最后一题，跳转到结果页
            return redirect(url_for('exam.view_result', exam_id=exam_id))

    # 预填充表单数据（回显已保存的答案）
    # 这样用户返回之前的题目时可以看到之前选择的答案
    if exam_question.user_answer:
        if question.question_type == 'choice':
            form.answer.data = exam_question.user_answer
        elif question.question_type == 'fill_blank':
            form.fill_answer.data = exam_question.user_answer
        elif question.question_type == 'essay':
            form.essay_answer.data = exam_question.user_answer

    # 准备已回答问题的状态（用于显示题目导航的完成状态）
    answered_questions = [bool(eq.user_answer) for eq in exam_questions]

    # 计算剩余时间
    start_time = exam.start_time
    elapsed_seconds = int((datetime.now(timezone.utc).replace(tzinfo=None) - start_time).total_seconds())
    total_seconds = exam.duration * 60
    remaining_seconds = max(0, total_seconds - elapsed_seconds)

    # 渲染答题页面模板
    return render_template('take_exam.html',
                           title='答题',
                           form=form,
                           question=question,
                           question_index=question_index,
                           total_questions=len(exam_questions),
                           exam_id=exam_id,
                           exam=exam,
                           answered_questions=answered_questions,
                           exam_question=exam_question,
                           remaining_seconds=remaining_seconds)


@bp.route('/view_result/<int:exam_id>')
@login_required
def view_result(exam_id):
    """
    查看考试结果路由

    显示考试的最终成绩和每道题的作答情况

    安全措施：
    - 检查当前用户是否为考试的所有者或管理员，防止普通用户查看他人考试结果
    """
    exam = Exam.query.get_or_404(exam_id)

    # 权限检查：只能查看自己的考试结果，或管理员、老师可以查看所有
    if exam.user_id != current_user.id and current_user.role not in ['admin', 'teacher']:
        flash('您没有权限查看此考试结果', 'danger')
        return redirect(url_for('exam.home'))

    # 只有考试所有者查看时才处理未完成的考试（管理员查看不影响考试状态）
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam_id).all()
    if exam.status != 'completed' and exam.user_id == current_user.id:
        exam.end_time = datetime.now(timezone.utc).replace(tzinfo=None)
        exam.status = 'completed'
        calculate_exam_score(exam, exam_questions, skip_essay=True)
        db.session.commit()

    # 批量查询题目，避免N+1
    question_ids = [eq.question_id for eq in exam_questions]
    questions_map = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}
    questions = [(questions_map[eq.question_id], eq.user_answer, eq.is_correct) for eq in exam_questions]

    return render_template('result.html', title='考试结果', exam=exam, questions=questions)


@bp.route('/auto_save', methods=['POST'])
@login_required
def auto_save():
    """
    自动保存答题进度路由

    接收前端发送的答题数据并保存到数据库
    """
    data = request.get_json()

    if not data:
        return jsonify({'success': False, 'message': '未接收到数据'})

    exam_id = data.get('exam_id')
    question_id = data.get('question_id')
    user_answer = data.get('user_answer')

    if not exam_id or not question_id or user_answer is None:
        return jsonify({'success': False, 'message': '缺少必要参数'})

    exam_question = ExamQuestion.query.filter_by(
        exam_id=exam_id,
        question_id=question_id
    ).first()

    if not exam_question:
        return jsonify({'success': False, 'message': '考试题目不存在'})

    exam = Exam.query.get(exam_id)
    if exam.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权限操作'})
    if exam.status != 'ongoing':
        return jsonify({'success': False, 'message': '考试已结束'})

    exam_question.user_answer = user_answer
    db.session.commit()

    return jsonify({'success': True, 'message': '答案已保存'})


@bp.route('/update_switch_count', methods=['POST'])
@login_required
def update_switch_count():
    """
    更新切屏违规次数路由

    接收前端发送的违规次数并保存到数据库
    """
    data = request.get_json()

    if not data:
        return jsonify({'success': False, 'message': '未接收到数据'})

    exam_id = data.get('exam_id')

    if not exam_id:
        return jsonify({'success': False, 'message': '缺少考试ID'})

    exam = Exam.query.get(exam_id)

    if not exam:
        return jsonify({'success': False, 'message': '考试不存在'})

    if exam.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权限操作'})

    if exam.status == 'completed':
        return jsonify({'success': False, 'message': '考试已结束'})

    exam.switch_count = (exam.switch_count or 0) + 1
    db.session.commit()

    return jsonify({'success': True, 'message': '违规次数已更新', 'switch_count': exam.switch_count, 'exam_id': exam_id})


@bp.route('/get_switch_count/<int:exam_id>')
@login_required
def get_switch_count(exam_id):
    """
    获取切屏违规次数路由

    返回指定考试的违规次数
    """
    exam = Exam.query.get(exam_id)

    if not exam:
        return jsonify({'success': False, 'message': '考试不存在'})

    if exam.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权限操作'})

    return jsonify({'success': True, 'switch_count': exam.switch_count})


@bp.route('/export_result/<int:exam_id>')
@login_required
def export_result(exam_id):
    """
    导出考试结果路由

    导出为Excel格式

    参数:
        exam_id: 考试记录ID
    """
    exam = Exam.query.get_or_404(exam_id)
    
    # 权限检查
    if exam.user_id != current_user.id and current_user.role not in ['admin', 'teacher']:
        flash('您没有权限导出此考试结果', 'danger')
        return redirect(url_for('exam.home'))
    
    # 获取考试题目和作答情况（批量查询避免N+1）
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam_id).all()
    question_ids = [eq.question_id for eq in exam_questions]
    questions_map = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}
    questions = [(questions_map[eq.question_id], eq.user_answer, eq.is_correct) for eq in exam_questions]
    
    # 导出为Excel
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet('考试结果')
    
    # 设置格式
    bold = workbook.add_format({'bold': True})
    correct = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100'})
    incorrect = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006'})
    
    # 写入基本信息
    worksheet.write('A1', '考试结果报告', bold)
    worksheet.write('A3', '考生', bold)
    worksheet.write('B3', exam.student.username)
    worksheet.write('A4', '考试时间', bold)
    worksheet.write('B4', exam.start_time.strftime('%Y-%m-%d %H:%M:%S'))
    worksheet.write('A5', '结束时间', bold)
    worksheet.write('B5', exam.end_time.strftime('%Y-%m-%d %H:%M:%S') if exam.end_time else '未完成')
    worksheet.write('A6', '得分', bold)
    worksheet.write('B6', exam.score)
    
    # 写入题目详情
    worksheet.write('A8', '问题', bold)
    worksheet.write('B8', '题目内容', bold)
    worksheet.write('C8', '正确答案', bold)
    worksheet.write('D8', '您的答案', bold)
    worksheet.write('E8', '结果', bold)
    
    pending = workbook.add_format({'bg_color': '#FFF3CD', 'font_color': '#856404'})
    for i, (question, user_answer, is_correct) in enumerate(questions, 9):
        worksheet.write(f'A{i}', i-8)
        worksheet.write(f'B{i}', question.question_text)
        worksheet.write(f'C{i}', question.correct_answer)
        worksheet.write(f'D{i}', user_answer or '未作答')
        if is_correct is None:
            worksheet.write(f'E{i}', '待评分', pending)
        elif is_correct:
            worksheet.write(f'E{i}', '正确', correct)
        else:
            worksheet.write(f'E{i}', '错误', incorrect)
    
    workbook.close()
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = f'attachment; filename=exam_result_{exam_id}.xlsx'
    return response

@bp.route('/history')
@login_required
def history():
    """
    考试历史记录路由

    显示当前用户的所有考试记录列表
    """
    exams = Exam.query.filter_by(user_id=current_user.id)\
        .order_by(Exam.start_time.desc()).all()
    return render_template('history.html', title='考试历史', exams=exams)
