import sqlite3
import logging
import threading
from typing import Any, Dict, List, Optional, Tuple, Union
from contextlib import contextmanager
from datetime import datetime
import json
import os


class SQLiteDB:
    """
    SQLite数据库操作工具类
    提供线程安全的数据库操作，包括增删改查等功能
    """

    def __init__(self, db_path: str = "database.db", auto_create: bool = True):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
            auto_create: 是否自动创建数据库文件和目录
        """
        self.db_path = db_path
        self.lock = threading.Lock()
        self.logger = logging.getLogger(__name__)

        # 检查并创建数据库
        self._ensure_database_exists(auto_create)

        # 初始化数据库表结构
        self._init_database()

    def _ensure_database_exists(self, auto_create: bool = True):
        """
        确保数据库文件和目录存在

        Args:
            auto_create: 是否自动创建数据库文件和目录
        """
        if not auto_create:
            return

        # 创建数据库目录
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir, exist_ok=True)
                self.logger.info(f"创建数据库目录: {db_dir}")
            except OSError as e:
                self.logger.error(f"创建数据库目录失败: {db_dir}, 错误: {str(e)}")
                raise

        # 检查数据库文件是否存在
        db_exists = os.path.exists(self.db_path)

        if not db_exists:
            try:
                # SQLite会在连接时自动创建数据库文件
                # 这里先创建一个空的连接来确保文件被创建
                conn = sqlite3.connect(self.db_path)
                conn.close()
                self.logger.info(f"创建数据库文件: {self.db_path}")
            except Exception as e:
                self.logger.error(f"创建数据库文件失败: {self.db_path}, 错误: {str(e)}")
                raise
        else:
            self.logger.info(f"使用现有数据库文件: {self.db_path}")

    def _init_database(self):
        """初始化数据库，创建必要的表"""
        try:
            with self.get_connection() as conn:
                # 创建示例表结构（可根据需要修改）
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        level TEXT NOT NULL,
                        message TEXT NOT NULL,
                        module TEXT,
                        user_id TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        data JSON
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS user_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL UNIQUE,
                        session_data JSON,
                        last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS message_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        message_type TEXT NOT NULL,
                        content TEXT,
                        media_id TEXT,
                        agent_id INTEGER,
                        status TEXT DEFAULT 'sent',
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.commit()
                self.logger.info(f"数据库初始化成功: {self.db_path}")
        except Exception as e:
            self.logger.error(f"数据库初始化失败: {str(e)}")
            raise

    @contextmanager
    def get_connection(self):
        """
        获取数据库连接的上下文管理器
        确保连接的正确关闭和线程安全
        """
        with self.lock:
            conn = None
            try:
                conn = sqlite3.connect(self.db_path, timeout=30.0)
                conn.row_factory = sqlite3.Row  # 返回字典形式的结果
                yield conn
            except Exception as e:
                if conn:
                    conn.rollback()
                self.logger.error(f"数据库连接错误: {str(e)}")
                raise
            finally:
                if conn:
                    conn.close()

    def execute_query(self, query: str, params: Optional[Tuple] = None) -> List[Dict]:
        """
        执行查询语句

        Args:
            query: SQL查询语句
            params: 查询参数

        Returns:
            查询结果列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params or ())
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            self.logger.error(f"查询执行失败: {query}, 错误: {str(e)}")
            raise

    def execute_update(self, query: str, params: Optional[Tuple] = None) -> int:
        """
        执行更新语句（INSERT, UPDATE, DELETE）

        Args:
            query: SQL更新语句
            params: 更新参数

        Returns:
            受影响的行数
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params or ())
                conn.commit()
                return cursor.rowcount
        except Exception as e:
            self.logger.error(f"更新执行失败: {query}, 错误: {str(e)}")
            raise

    def insert(self, table: str, data: Dict[str, Any]) -> Optional[int]:
        """
        插入数据

        Args:
            table: 表名
            data: 要插入的数据字典

        Returns:
            插入记录的ID
        """
        if not data:
            raise ValueError("插入数据不能为空")

        # 处理JSON字段
        processed_data = self._process_json_fields(data)

        columns = list(processed_data.keys())
        placeholders = ["?" for _ in columns]
        values = list(processed_data.values())

        query = f"""
            INSERT INTO {table} ({', '.join(columns)}) 
            VALUES ({', '.join(placeholders)})
        """

        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, values)
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            self.logger.error(f"插入数据失败: {table}, 数据: {data}, 错误: {str(e)}")
            raise

    def update(self, table: str, data: Dict[str, Any], where: str, params: Optional[Tuple] = None) -> int:
        """
        更新数据

        Args:
            table: 表名
            data: 要更新的数据字典
            where: WHERE条件
            params: WHERE条件的参数

        Returns:
            更新的行数
        """
        if not data:
            raise ValueError("更新数据不能为空")

        # 处理JSON字段
        processed_data = self._process_json_fields(data)

        set_clauses = [f"{col} = ?" for col in processed_data.keys()]
        values = list(processed_data.values())

        if params:
            values.extend(params)

        query = f"""
            UPDATE {table} 
            SET {', '.join(set_clauses)} 
            WHERE {where}
        """

        return self.execute_update(query, tuple(values))

    def delete(self, table: str, where: str, params: Optional[Tuple] = None) -> int:
        """
        删除数据

        Args:
            table: 表名
            where: WHERE条件
            params: WHERE条件的参数

        Returns:
            删除的行数
        """
        query = f"DELETE FROM {table} WHERE {where}"
        return self.execute_update(query, params)

    def select(self, table: str, columns: str = "*", where: Optional[str] = None,
               params: Optional[Tuple] = None, order_by: Optional[str] = None,
               limit: Optional[int] = None) -> List[Dict]:
        """
        查询数据

        Args:
            table: 表名
            columns: 要查询的列，默认为所有列
            where: WHERE条件
            params: WHERE条件的参数
            order_by: 排序条件
            limit: 限制返回行数

        Returns:
            查询结果列表
        """
        query = f"SELECT {columns} FROM {table}"

        if where:
            query += f" WHERE {where}"

        if order_by:
            query += f" ORDER BY {order_by}"

        if limit:
            query += f" LIMIT {limit}"

        results = self.execute_query(query, params)

        # 处理JSON字段
        return [self._process_json_results(row) for row in results]

    def select_one(self, table: str, columns: str = "*", where: Optional[str] = None,
                   params: Optional[Tuple] = None) -> Optional[Dict]:
        """
        查询单条数据

        Args:
            table: 表名
            columns: 要查询的列
            where: WHERE条件
            params: WHERE条件的参数

        Returns:
            单条记录或None
        """
        results = self.select(table, columns, where, params, limit=1)
        return results[0] if results else None

    def count(self, table: str, where: Optional[str] = None, params: Optional[Tuple] = None) -> int:
        """
        统计记录数

        Args:
            table: 表名
            where: WHERE条件
            params: WHERE条件的参数

        Returns:
            记录数
        """
        query = f"SELECT COUNT(*) as count FROM {table}"

        if where:
            query += f" WHERE {where}"

        result = self.execute_query(query, params)
        return result[0]['count'] if result else 0

    def exists(self, table: str, where: str, params: Optional[Tuple] = None) -> bool:
        """
        检查记录是否存在

        Args:
            table: 表名
            where: WHERE条件
            params: WHERE条件的参数

        Returns:
            是否存在
        """
        return self.count(table, where, params) > 0

    def batch_insert(self, table: str, data_list: List[Dict[str, Any]]) -> List[Optional[int]]:
        """
        批量插入数据

        Args:
            table: 表名
            data_list: 要插入的数据列表

        Returns:
            插入记录的ID列表
        """
        if not data_list:
            return []

        ids = []
        try:
            with self.get_connection() as conn:
                for data in data_list:
                    processed_data = self._process_json_fields(data)
                    columns = list(processed_data.keys())
                    placeholders = ["?" for _ in columns]
                    values = list(processed_data.values())

                    query = f"""
                        INSERT INTO {table} ({', '.join(columns)}) 
                        VALUES ({', '.join(placeholders)})
                    """

                    cursor = conn.execute(query, values)
                    ids.append(cursor.lastrowid)

                conn.commit()
                return ids
        except Exception as e:
            self.logger.error(f"批量插入失败: {table}, 错误: {str(e)}")
            raise

    def _process_json_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理JSON字段，将字典和列表转换为JSON字符串"""
        processed = {}
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                processed[key] = json.dumps(value, ensure_ascii=False)
            else:
                processed[key] = value
        return processed

    def _process_json_results(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """处理查询结果中的JSON字段"""
        processed = dict(row)

        # 尝试解析可能的JSON字段
        json_fields = ['data', 'session_data']  # 可根据需要添加更多字段

        for field in json_fields:
            if field in processed and processed[field]:
                try:
                    if isinstance(processed[field], str):
                        processed[field] = json.loads(processed[field])
                except (json.JSONDecodeError, TypeError):
                    # 如果不是有效的JSON，保持原值
                    pass

        return processed

    def create_table(self, table_name: str, columns: Dict[str, str]) -> bool:
        """
        创建表

        Args:
            table_name: 表名
            columns: 列定义字典，如 {'id': 'INTEGER PRIMARY KEY', 'name': 'TEXT NOT NULL'}

        Returns:
            是否创建成功
        """
        if not columns:
            raise ValueError("列定义不能为空")

        column_defs = [f"{col_name} {col_type}" for col_name,
                       col_type in columns.items()]
        query = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(column_defs)})"

        try:
            self.execute_update(query)
            self.logger.info(f"表 {table_name} 创建成功")
            return True
        except Exception as e:
            self.logger.error(f"创建表失败: {table_name}, 错误: {str(e)}")
            return False

    def drop_table(self, table_name: str) -> bool:
        """
        删除表

        Args:
            table_name: 表名

        Returns:
            是否删除成功
        """
        query = f"DROP TABLE IF EXISTS {table_name}"

        try:
            self.execute_update(query)
            self.logger.info(f"表 {table_name} 删除成功")
            return True
        except Exception as e:
            self.logger.error(f"删除表失败: {table_name}, 错误: {str(e)}")
            return False

    def get_table_info(self, table_name: str) -> List[Dict]:
        """
        获取表结构信息

        Args:
            table_name: 表名

        Returns:
            表结构信息列表
        """
        query = f"PRAGMA table_info({table_name})"
        return self.execute_query(query)

    def get_tables(self) -> List[str]:
        """
        获取所有表名

        Returns:
            表名列表
        """
        query = "SELECT name FROM sqlite_master WHERE type='table'"
        results = self.execute_query(query)
        return [row['name'] for row in results]

    def backup_database(self, backup_path: str) -> bool:
        """
        备份数据库

        Args:
            backup_path: 备份文件路径

        Returns:
            是否备份成功
        """
        try:
            with self.get_connection() as conn:
                backup = sqlite3.connect(backup_path)
                conn.backup(backup)
                backup.close()

            self.logger.info(f"数据库备份成功: {backup_path}")
            return True
        except Exception as e:
            self.logger.error(f"数据库备份失败: {str(e)}")
            return False

    def close(self):
        """关闭数据库连接（实际上SQLite会自动管理连接）"""
        self.logger.info("数据库连接已关闭")


# 便利函数，用于快速操作
def get_db_instance(db_path: str = "database.db") -> SQLiteDB:
    """获取数据库实例"""
    return SQLiteDB(db_path)
