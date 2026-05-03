from app import app, db
from app.models import User, Question
from passlib.hash import pbkdf2_sha256

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        if User.query.count() == 0:
            admin = User(
                username='admin',
                email='admin@example.com',
                password=pbkdf2_sha256.hash('admin123'),
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()

        if Question.query.count() == 0:
            questions = [
                Question(
                    question_text='中国的首都是哪里？',
                    option_a='上海',
                    option_b='北京',
                    option_c='广州',
                    option_d='深圳',
                    correct_answer='B',
                    difficulty='easy',
                    category='地理'
                ),
                Question(
                    question_text='Python中用于定义函数的关键字是？',
                    option_a='function',
                    option_b='def',
                    option_c='func',
                    option_d='define',
                    correct_answer='B',
                    difficulty='easy',
                    category='编程'
                ),
                Question(
                    question_text='2 + 2 的值是多少？',
                    option_a='3',
                    option_b='4',
                    option_c='5',
                    option_d='6',
                    correct_answer='B',
                    difficulty='easy',
                    category='数学'
                ),
                Question(
                    question_text='电话是谁发明的？',
                    option_a='亚历山大·格拉汉姆·贝尔',
                    option_b='托马斯·爱迪生',
                    option_c='尼古拉·特斯拉',
                    option_d='古列尔莫·马可尼',
                    correct_answer='A',
                    difficulty='medium',
                    category='历史'
                ),
                Question(
                    question_text='太阳系中最大的行星是？',
                    option_a='地球',
                    option_b='火星',
                    option_c='木星',
                    option_d='土星',
                    correct_answer='C',
                    difficulty='medium',
                    category='科学'
                )
            ]
            for question in questions:
                db.session.add(question)
            db.session.commit()

    app.run(debug=True)
