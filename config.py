"""
数据库配置模块
支持 SQLite 和 MySQL 双数据库，通过 DATABASE_TYPE 切换

使用方式：
    1. SQLite（默认，零配置）：DATABASE_TYPE = 'sqlite'
    2. MySQL：DATABASE_TYPE = 'mysql'，并填写 MySQL 连接信息
"""

import os


class Config:
    """基础配置"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ========== 数据库切换 ==========
    # 修改此变量即可切换数据库：'sqlite' 或 'mysql'
    DATABASE_TYPE = os.environ.get('DATABASE_TYPE', 'sqlite')
    # =================================

    # SQLite 配置
    SQLALCHEMY_DATABASE_URI_SQLITE = 'sqlite:///exam.db'

    # MySQL 配置（根据实际环境修改）
    MYSQL_HOST = os.environ.get('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'exam_system')
    MYSQL_CHARSET = 'utf8mb4'

    @classmethod
    def get_database_uri(cls):
        """根据 DATABASE_TYPE 返回对应的数据库连接 URI"""
        if cls.DATABASE_TYPE == 'mysql':
            return (
                f'mysql+pymysql://{cls.MYSQL_USER}:{cls.MYSQL_PASSWORD}'
                f'@{cls.MYSQL_HOST}:{cls.MYSQL_PORT}/{cls.MYSQL_DB}'
                f'?charset={cls.MYSQL_CHARSET}'
            )
        return cls.SQLALCHEMY_DATABASE_URI_SQLITE


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    DATABASE_TYPE = 'sqlite'


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    DATABASE_TYPE = os.environ.get('DATABASE_TYPE', 'mysql')


# 配置映射
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
