# 在线考试系统

基于 Flask 的在线考试系统，支持多角色管理、自动组卷、实时答题、防作弊检测和自动评分。

## 功能特性

### 用户端
- 用户注册/登录（支持邮箱和用户名两种登录方式）
- 随机组卷考试（5道选择题 + 3道填空题 + 2道简答题）
- 实时答题与自动保存（500ms 防抖）
- 考试倒计时与超时自动提交
- 题目导航与答题状态标记
- 考试结果查看与 Excel 导出
- 考试历史记录
- 个人资料管理与密码重置

### 管理端
- 仪表盘统计（用户数、题目数、考试次数、平均分）
- 题目管理（增删改查、搜索筛选、Excel 导入导出）
- 用户管理（角色分配、账户编辑）
- 考试管理（查看所有考试记录）
- 简答题人工评分

### 安全机制
- 密码 pbkdf2_sha256 哈希存储
- CSRF 防护（Flask-WTF）
- 切屏检测（visibilitychange + blur 事件）
- 开发者工具检测
- 禁用复制/粘贴/右键菜单
- 服务端考试超时强制提交
- 基于角色的访问控制（RBAC）

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 2.3 |
| 数据库 | SQLite / MySQL（双数据库支持） |
| ORM | Flask-SQLAlchemy 3.0 |
| 用户认证 | Flask-Login 0.6 |
| 表单验证 | Flask-WTF + WTForms |
| 密码加密 | passlib (pbkdf2_sha256) |
| 前端 | Bootstrap 5 + Jinja2 模板 |
| Excel 处理 | xlsxwriter / openpyxl |

## 项目结构

```
Py/
├── app/
│   ├── __init__.py          # 应用工厂、扩展初始化、错误处理
│   ├── models.py            # 数据库模型（User, Question, Exam, ExamQuestion）
│   ├── forms.py             # WTForms 表单定义
│   ├── routes/
│   │   ├── auth.py          # 认证路由（注册、登录、登出、密码重置）
│   │   ├── exam.py          # 考试路由（组卷、答题、评分、导出）
│   │   └── admin.py         # 管理路由（题目、用户、考试管理）
│   └── templates/
│       ├── base.html         # 基础布局模板
│       ├── home.html         # 首页仪表盘
│       ├── login.html        # 登录页
│       ├── register.html     # 注册页
│       ├── take_exam.html    # 答题页（含防作弊逻辑）
│       ├── result.html       # 考试结果页
│       ├── history.html      # 考试历史页
│       ├── profile.html      # 个人资料页
│       └── admin/
│           ├── dashboard.html    # 管理后台首页
│           ├── questions.html    # 题目管理
│           ├── add_question.html # 添加/编辑题目
│           ├── users.html        # 用户管理
│           ├── exams.html        # 考试管理
│           ├── grading.html      # 待评分列表
│           └── grade_exam.html   # 评分页面
├── config.py               # 数据库配置（支持 SQLite/MySQL 切换）
├── run.py                  # 启动入口（含初始数据初始化）
├── requirements.txt        # Python 依赖
├── start.bat / start.sh    # 启动脚本
└── stop.bat / stop.sh      # 停止脚本
```

## 快速开始

### 环境要求

- Python 3.9+

### 安装与运行

```bash
# 克隆项目
git clone https://github.com/your-username/online-exam-system.git
cd online-exam-system

# 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
```

首次启动会自动：
- 创建 SQLite 数据库（`instance/exam.db`）
- 创建默认管理员账号：`admin` / `admin123`
- 初始化示例题目数据

访问 http://127.0.0.1:5000 即可使用。

### 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |

> 首次登录后请立即修改默认密码。

## 数据库配置

系统支持 SQLite 和 MySQL 双数据库，通过 `config.py` 中的 `DATABASE_TYPE` 切换：

```python
# SQLite（默认，零配置）
DATABASE_TYPE = 'sqlite'

# MySQL
DATABASE_TYPE = 'mysql'
MYSQL_HOST = '127.0.0.1'
MYSQL_PORT = 3306
MYSQL_USER = 'root'
MYSQL_PASSWORD = ''
MYSQL_DB = 'exam_system'
```

使用 MySQL 需额外安装驱动：

```bash
pip install pymysql
```

## 数据库设计

```
User (用户)
    │
    ├── Exam (考试) ────┐
    │                    │
    │                    └── ExamQuestion (考试题目关联)
    │                                    │
    │                                    └── Question (题目)
    │
    └── role: admin / teacher / student
```

| 表名 | 说明 |
|------|------|
| User | 用户表（id, username, email, password, role） |
| Question | 题目表（id, question_type, question_text, options, correct_answer, difficulty, category） |
| Exam | 考试表（id, user_id, start_time, end_time, score, status, duration, switch_count, needs_grading） |
| ExamQuestion | 关联表（id, exam_id, question_id, user_answer, is_correct） |

## 许可证

本项目仅供学习交流使用。